"""Conexão USB/MIDI (SysEx) com o CUBE Baby via python-rtmidi, e um pedal simulado."""
from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from . import protocol as P

DEFAULT_TIMEOUT = 2.0

# Physical IR ROM write path was validated on the standard SINCO-CubeBaby:
# one factory sector was backed up, rewritten header-only, and read back exactly.
IR_WRITE_COMPATIBILITY_CONFIRMED = True
SUPPORTED_IR_DEVICE_IDENTITIES = {"SINCO-CubeBaby"}
NAME_HINTS = ("cube", "mvave", "m-vave", "cuvave")


class PedalError(Exception):
    pass


class PedalTimeout(PedalError):
    def __init__(self, msg="O pedal não respondeu a tempo. Verifique o cabo USB e se o CubeSuite está fechado."):
        super().__init__(msg)


def list_ports() -> tuple[list[str], list[str]]:
    """Retorna (entradas, saídas) MIDI do sistema."""
    try:
        import rtmidi
    except ImportError as exc:  # pragma: no cover
        raise PedalError("Biblioteca python-rtmidi não instalada (pip install python-rtmidi).") from exc
    try:
        mi, mo = rtmidi.MidiIn(), rtmidi.MidiOut()
    except Exception as exc:  # noqa: BLE001 - rtmidi levanta SystemError sem subsistema MIDI
        raise PedalError(f"Sistema MIDI indisponível neste computador ({exc}).") from exc
    try:
        return list(mi.get_ports()), list(mo.get_ports())
    finally:
        mi.delete(); mo.delete()


def guess_port(ports: list[str]) -> int:
    # Primeiro tenta nomes explicitos do fabricante/modelo.
    for i, name in enumerate(ports):
        if any(h in name.lower() for h in NAME_HINTS):
            return i
    # Muitos drivers Windows apresentam a Cube Baby genericamente como USB-Midi.
    for i, name in enumerate(ports):
        low = name.lower().replace("_", "-")
        if "usb-midi" in low or "usb midi" in low or low.startswith("usb"):
            return i
    return 0 if ports else -1


class _Assembler:
    """Remonta SysEx que chegam fatiados."""

    def __init__(self, emit: Callable[[bytes], None]):
        self._emit, self._buf, self._in = emit, bytearray(), False

    def push(self, chunk) -> None:
        for b in chunk:
            if b >= 0xF8:
                continue
            if self._in:
                self._buf.append(b)
                if b == 0xF7:
                    self._emit(bytes(self._buf)); self._buf = bytearray(); self._in = False
            elif b == 0xF0:
                self._buf = bytearray([b]); self._in = True


class BasePedal:
    """Interface comum (pedal real e simulado). Todas as chamadas são bloqueantes:
    rode em thread de trabalho, nunca na thread da interface."""

    connected: bool = False
    device_name: str = ""

    def identify(self) -> str: raise NotImplementedError
    def read_memory(self, memory: int, address: int, length: int) -> bytes: raise NotImplementedError
    def write_memory(self, memory: int, address: int, data: bytes) -> bool: raise NotImplementedError
    def disconnect(self) -> None: self.connected = False

    # ---- operações de alto nível --------------------------------------------
    def read_bank(self) -> dict:
        data = self.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
        return P.decode_preset_bank(data)

    def write_live_param(self, slot: str, name: str, value: int) -> bool:
        addr = P.live_param_address(name, slot)
        return self.write_memory(P.LIVE_PARAM_MEMORY, addr, bytes((P.clamp_param(name, value),)))

    def write_all_params(self, slot: str, params: dict, progress: Optional[Callable[[int], None]] = None) -> dict:
        """Persiste o banco A/B/C e aplica os parâmetros ao vivo do slot selecionado.

        Se IR externa estiver ativa, valida e carrega primeiro o Cabinet na RAM do DSP.
        Depois persiste o banco, espelha os 13 parâmetros do slot na RAM ao vivo e
        relê os 48 bytes para conferir a persistência.
        """
        if slot not in P.SLOT_IDS:
            raise PedalError(f"Slot inválido: {slot}")

        try:
            before = self.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
        except PedalTimeout as exc:
            raise PedalTimeout("Timeout ao reler o banco A/B/C antes da gravação.") from exc
        if len(before) != P.PRESET_BANK_BYTES:
            raise PedalError("Não foi possível obter o backup completo dos bancos A/B/C.")

        bank = bytearray(before)
        slot_index = P.SLOT_IDS.index(slot)
        start = slot_index * P.PRESET_SLOT_BYTES
        clean = P.clamp_params(params)
        for i, name in enumerate(P.PARAM_NAMES):
            bank[start + i] = clean[name]

        # Se a IR externa estiver ativa, carrega o gabinete escolhido na RAM do DSP
        # antes de persistir o preset. Um slot sem cabeçalho válido não deixa um preset
        # permanentemente marcado como IR ativa sem uma IR carregada.
        ir_loader = getattr(self, "apply_live_ir_from_cabinet", None)
        if clean["irSection"] == 1 and callable(ir_loader):
            ir_loader(clean["cabinet"])

        # Primeiro persiste os 48 bytes, mantendo intactos os outros dois slots.
        try:
            self.write_memory(P.BANK_MEMORY, P.BANK_ADDRESS, bytes(bank))
        except PedalTimeout as exc:
            raise PedalTimeout(
                "Timeout ao enviar o banco permanente A/B/C. Nenhum parâmetro ao vivo foi aplicado; "
                "o resultado da gravação permanente precisa ser conferido antes de tentar novamente."
            ) from exc
        # ACK rawValue=0 aparece em capturas físicas mesmo quando o comando foi processado.
        # A leitura de retorno do banco, abaixo, é a confirmação efetiva da persistência.
        if progress:
            progress(25)
        time.sleep(0.25)

        # A seção IR precisa estar ativa antes da troca do Cabinet: o firmware
        # só dispara a recarga automática da ROM quando irSection já está ligado.
        live_order = tuple(
            name for name in P.PARAM_NAMES if name not in ("irSection", "cabinet")
        ) + ("irSection", "cabinet")
        # Depois espelha os parâmetros do slot selecionado na RAM ao vivo.
        for i, name in enumerate(live_order):
            value = clean[name]
            addr = P.live_param_address(name, slot)
            try:
                self.write_memory(P.LIVE_PARAM_MEMORY, addr, bytes((value,)))
            except PedalTimeout as exc:
                # O banco já foi enviado. Não emitir rollback automático após timeout:
                # uma resposta atrasada poderia ser confundida com a próxima gravação.
                raise PedalTimeout(
                    f"O banco permanente já foi enviado, mas houve timeout ao aplicar o slot {slot}, "
                    f"parâmetro '{name}', endereço 0x{addr:08X}. "
                    "Não repita a gravação; reconecte e leia os presets para conferir o estado."
                ) from exc
            # Não aborta por ACK negativo: o Cube Baby pode responder rawValue=0
            # em writes ao vivo. Timeout continua sendo erro; o banco será relido ao final.
            if progress:
                progress(25 + int((i + 1) / len(P.PARAM_NAMES) * 60))
            time.sleep(0.04)

        # Confere a imagem permanente somente depois da aplicação ao vivo.
        time.sleep(0.25)
        try:
            after = self.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
        except PedalTimeout as exc:
            raise PedalTimeout(
                "Os parâmetros ao vivo foram enviados, mas houve timeout na leitura de conferência do banco A/B/C. "
                "Reconecte e leia os presets antes de tentar novamente."
            ) from exc
        if after != bytes(bank):
            raise PedalError(
                "A gravação foi enviada, mas a conferência do banco A/B/C não bateu. "
                "O backup anterior permanece disponível; não repita a operação."
            )
        if progress:
            progress(100)
        return P.decode_preset_bank(after)


class CubeBabyClient(BasePedal):
    def __init__(self) -> None:
        self._in = None
        self._out = None
        self._lock = threading.RLock()         # serializa pedidos: o pedal não lida com concorrência
        self._pending: list[tuple[Callable, threading.Event, list]] = []
        self._plock = threading.Lock()
        self._asm = _Assembler(self._on_sysex)
        self.connected = False
        self.device_name = ""

    # ---- conexão -------------------------------------------------------------
    def connect(self, in_index: int, out_index: int) -> None:
        import rtmidi
        self.disconnect()
        mi, mo = rtmidi.MidiIn(), rtmidi.MidiOut()
        try:
            mi.ignore_types(sysex=False, timing=True, active_sense=True)
            mi.open_port(in_index)
            mo.open_port(out_index)
        except Exception as exc:
            mi.delete(); mo.delete()
            raise PedalError(
                f"Não consegui abrir a porta MIDI ({exc}). Feche o CubeSuite e qualquer outro app que use o pedal."
            ) from exc
        mi.set_callback(lambda event, _data=None: self._asm.push(event[0]))
        self._in, self._out = mi, mo
        self.connected = True
        try:
            self.device_name = self.identify()
        except PedalTimeout:
            self.disconnect()
            raise

    def disconnect(self) -> None:
        for port in (self._in, self._out):
            if port is not None:
                try:
                    port.cancel_callback() if port is self._in else None
                    port.close_port()
                    port.delete()
                except Exception:
                    pass
        self._in = self._out = None
        self.connected = False

    # ---- plumbing ------------------------------------------------------------
    def _on_sysex(self, data: bytes) -> None:
        try:
            msg = P.decode_message(data)
        except P.DecodeError:
            return
        with self._plock:
            for entry in self._pending:
                match, event, box = entry
                if match(msg):
                    box.append(msg); event.set()
                    self._pending.remove(entry)
                    return

    def _send(self, sysex: bytes) -> None:
        if not self._out:
            raise PedalError("Pedal não conectado.")
        self._out.send_message(list(sysex))

    def _request(self, sysex: bytes, match: Callable, timeout: float) -> P.Message:
        event, box = threading.Event(), []
        entry = (match, event, box)
        with self._plock:
            self._pending.append(entry)
        try:
            self._send(sysex)
        except Exception:
            with self._plock:
                if entry in self._pending:
                    self._pending.remove(entry)
            raise
        if not event.wait(timeout):
            with self._plock:
                if entry in self._pending:
                    self._pending.remove(entry)
            raise PedalTimeout()
        return box[0]

    def _handshake(self) -> None:
        self._send(P.encode_identity_request())
        time.sleep(0.08)

    # ---- API -------------------------------------------------------------------
    def identify(self, timeout: float = DEFAULT_TIMEOUT) -> str:
        with self._lock:
            msg = self._request(
                P.encode_identity_request(),
                lambda m: m.kind == "identity-response" and m.envelope.checksum_valid,
                timeout,
            )
            return msg.name

    def write_all_params(self, slot: str, params: dict, progress: Optional[Callable[[int], None]] = None) -> dict:
        # Mantém toda a sequência (banco + 13 parâmetros + readback) exclusiva.
        with self._lock:
            return super().write_all_params(slot, params, progress)

    def read_memory(self, memory: int, address: int, length: int, timeout: float = DEFAULT_TIMEOUT) -> bytes:
        with self._lock:
            # A identidade já foi confirmada na conexão. Não injete um novo
            # SysEx de identidade entre operações de uma mesma sessão MIDI.
            msg = self._request(
                P.encode_memory_read_request(memory, address, length),
                lambda m: m.kind == "memory-read-response" and m.envelope.checksum_valid
                and m.memory == memory and m.address == address and m.length == length,
                timeout,
            )
            return msg.data

    def write_memory(self, memory: int, address: int, data: bytes, timeout: float = DEFAULT_TIMEOUT) -> bool:
        with self._lock:
            # Reutiliza a sessão MIDI aberta; ACK com checksum inválido não confirma escrita.
            msg = self._request(
                P.encode_memory_write_request(memory, address, data),
                lambda m: m.kind == "ack" and m.envelope.checksum_valid,
                timeout,
            )
            return msg.accepted


    # ---- carregamento de IR na RAM volátil do DSP -----------------------------
    def _write_register(self, memory: int, address: int, value: int,
                        timeout: float = DEFAULT_TIMEOUT) -> bool:
        """Envia escrita de registrador 0x24; ACK é informativo, readback decide."""
        msg = self._request(
            P.encode_register_write_request(memory, address, value),
            lambda m: m.kind == "ack" and m.envelope.checksum_valid,
            timeout,
        )
        return msg.accepted

    def _read_memory_chunks(self, memory: int, address: int, length: int,
                            chunk_size: int = 113) -> bytes:
        result = bytearray()
        for offset in range(0, length, chunk_size):
            size = min(chunk_size, length - offset)
            chunk = self.read_memory(memory, address + offset, size)
            if len(chunk) != size:
                raise PedalError(
                    f"Leitura incompleta da memória {memory}, endereço 0x{address + offset:08X}."
                )
            result.extend(chunk)
            time.sleep(0.04)
        return bytes(result)

    def apply_live_ir_payload(self, payload: bytes) -> None:
        """Carrega distance+512 samples (2052 bytes) na RAM de IR do DSP e confere."""
        if len(payload) != 2052:
            raise PedalError("Payload de IR ao vivo inválido: esperado 2052 bytes.")
        with self._lock:
            # Sequência confirmada no Cube Baby: desativa, configura, escreve,
            # informa o tamanho e reativa a IR. ACK rawValue=0 não é falha conclusiva.
            self.write_memory(4, 0x764, b"\x00")
            time.sleep(0.08)
            self._write_register(4, 0x764, 1)
            time.sleep(0.08)
            for offset in range(0, len(payload), 128):
                self.write_memory(4, 0x768 + offset, payload[offset:offset + 128])
                time.sleep(0.04)
            self._write_register(4, 0x768, len(payload))
            time.sleep(0.08)
            self.write_memory(4, 0x764, b"\x01")
            time.sleep(0.08)
            self._write_register(4, 0x764, 1)
            time.sleep(0.08)
            verified = self._read_memory_chunks(4, 0x768, len(payload))
            if verified != payload:
                raise PedalError(
                    "A IR foi enviada à RAM do DSP, mas a leitura de conferência não corresponde. "
                    "Não repita a gravação ROM; reconecte e verifique o pedal."
                )

    def apply_live_ir_from_cabinet(self, cabinet: int) -> None:
        """Lê o Cabinet 1..8 da ROM e carrega seu payload na RAM volátil do DSP."""
        if not isinstance(cabinet, int) or not 1 <= cabinet <= 8:
            raise PedalError("Para ativar IR externa, selecione um Cabinet entre 1 e 8.")
        slot_index = cabinet - 1
        address = 0x00069000 + slot_index * 0x1000
        with self._lock:
            sector = self._read_memory_chunks(0, address, 4096)
            expected_marker = b"\x00\x00\x00\x00" if slot_index == 7 else b"\x01\x00\x00\x00"
            if sector[:4] != expected_marker:
                raise PedalError(
                    f"Cabinet {cabinet} / IR {cabinet} ainda não tem o cabeçalho válido "
                    "para este slot. Regrave essa IR com o Snow Rock 'n' Roll antes de "
                    "ativá-la no preset. O banco A/B/C não foi alterado."
                )
            self.apply_live_ir_payload(sector[4:2056])

    def write_ir_slot(self, slot_index: int, sector: bytes, progress: Optional[Callable[[int], None]] = None) -> Path:
        """Faz backup, apaga, grava e confere um setor IR de 4096 bytes.

        Physical ROM writes are limited to the SINCO-CubeBaby identity validated
        with a controlled factory-slot write, backup, and full readback.
        """
        if (not IR_WRITE_COMPATIBILITY_CONFIRMED
                or self.device_name not in SUPPORTED_IR_DEVICE_IDENTITIES):
            raise PedalError(
                "Gravação de IR bloqueada por segurança: a compatibilidade foi validada "
                "somente para o dispositivo SINCO-CubeBaby. Identidade conectada: "
                f"{self.device_name or 'não identificada'}. Nenhum endereço foi apagado ou gravado."
            )
        if not 0 <= int(slot_index) <= 7:
            raise PedalError("O slot IR deve estar entre 1 e 8.")
        if len(sector) != 4096:
            raise PedalError("Imagem IR interna inválida: esperado setor de 4096 bytes.")
        slot_index = int(slot_index)
        expected_marker = bytes((0, 0, 0, 0)) if slot_index == 7 else bytes((1, 0, 0, 0))
        if bytes(sector[:4]) != expected_marker:
            raise PedalError(
                f"Cabeçalho incompatível com o destino IR {slot_index + 1}; gravação cancelada."
            )
        with self._lock:
            memory = 0
            address = 0x00069000 + slot_index * 0x1000

            # Backup integral antes de qualquer operação destrutiva.
            original = bytearray()
            for off in range(0, 4096, 113):
                size = min(113, 4096 - off)
                original.extend(self.read_memory(memory, address + off, size))
                time.sleep(0.04)
            if len(original) != 4096:
                raise PedalError("Não foi possível ler o IR atual integralmente; gravação cancelada.")

            backup_dir = Path.home() / "Documents" / "Snow Rock 'n' Roll" / "Backups" / "IR"
            backup_dir.mkdir(parents=True, exist_ok=True)
            backup_path = backup_dir / f"IR-slot-{slot_index+1}-before-{datetime.now():%Y%m%d-%H%M%S}.bin"
            backup_path.write_bytes(bytes(original))
            if progress: progress(5)

            # Apaga apenas o setor escolhido.
            try:
                ack = self._request(
                    P.encode_erase_request(memory, address),
                    lambda m: m.kind == "ack" and m.envelope.checksum_valid,
                    DEFAULT_TIMEOUT,
                )
            except PedalTimeout as exc:
                raise PedalTimeout("Timeout ao apagar o slot IR. O backup foi preservado; não repita sem reler o slot.") from exc
            # ACK rawValue=0 é observado em operações Cube Baby; não é prova isolada
            # de falha. O readback integral após a gravação decide se houve sucesso.
            time.sleep(0.25)
            if progress: progress(10)

            # Grava o setor em blocos compatíveis com o tráfego observado do CubeSuite.
            for off in range(0, 4096, 128):
                chunk = sector[off:off+128]
                try:
                    self.write_memory(memory, address + off, chunk)
                except PedalTimeout as exc:
                    raise PedalTimeout(
                        f"Timeout ao gravar IR no slot {slot_index+1}, bloco {off//128+1}. "
                        f"Backup anterior: {backup_path}. Não repita antes de ler o slot."
                    ) from exc
                if progress: progress(10 + int((off + len(chunk)) / 4096 * 65))
                time.sleep(0.04)

            time.sleep(0.25)
            # Readback integral em blocos menores.
            verified = bytearray()
            for off in range(0, 4096, 113):
                size = min(113, 4096 - off)
                verified.extend(self.read_memory(memory, address + off, size))
                if progress: progress(75 + int((off + size) / 4096 * 25))
                time.sleep(0.04)
            if bytes(verified) != bytes(sector):
                raise PedalError(
                    f"A leitura de conferência do IR no slot {slot_index+1} não corresponde ao arquivo. "
                    f"Backup anterior: {backup_path}. Não repita a gravação."
                )
            return backup_path


class SimulatedPedal(BasePedal):
    """Pedal falso em memória: deixa testar a interface sem hardware."""

    def __init__(self) -> None:
        self.connected = True
        self.device_name = "CUBE Baby (simulado)"
        self._lock = threading.Lock()
        presets = [
            dict(type=2, gain=5, tone=8, reverb=4, feedback=10, volume=100, time=12, mix=20, modulation=8, cabinet=3, irSection=1, delaySection=1, toneSection=1),
            dict(type=0, gain=2, tone=6, reverb=8, feedback=30, volume=90, time=20, mix=40, modulation=3, cabinet=1, irSection=1, delaySection=0, toneSection=1),
            dict(type=8, gain=7, tone=10, reverb=2, feedback=0, volume=110, time=0, mix=0, modulation=8, cabinet=5, irSection=1, delaySection=0, toneSection=1),
        ]
        self._bank = bytearray()
        for p in presets:
            self._bank += bytes(p[n] for n in P.PARAM_NAMES) + b"\x00\x00\x00"

    def identify(self) -> str:
        return self.device_name

    def read_memory(self, memory, address, length) -> bytes:
        time.sleep(0.05)
        if memory == P.BANK_MEMORY and address == P.BANK_ADDRESS:
            return bytes(self._bank[:length])
        raise PedalError("Leitura não suportada no pedal simulado.")

    def write_memory(self, memory, address, data) -> bool:
        time.sleep(0.01)
        with self._lock:
            if memory == P.BANK_MEMORY and address == P.BANK_ADDRESS and len(data) == P.PRESET_BANK_BYTES:
                self._bank[:] = data
                return True
            if memory == P.LIVE_PARAM_MEMORY and address >= P.LIVE_PARAM_BASE_ADDRESS:
                off = address - P.LIVE_PARAM_BASE_ADDRESS
                self._bank[off:off + len(data)] = data
                return True
        return False