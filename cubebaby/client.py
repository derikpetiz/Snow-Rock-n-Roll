"""Conexão USB/MIDI (SysEx) com o CUBE Baby via python-rtmidi, e um pedal simulado."""
from __future__ import annotations

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from . import protocol as P

DEFAULT_TIMEOUT = 2.0

# IR flash map is model-specific. Keep physical writes disabled until the
# connected device exposes a verified model/flash layout.
IR_WRITE_COMPATIBILITY_CONFIRMED = False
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

        A ordem segue o fluxo de restauração validado no projeto CubeControl:
        grava o banco completo primeiro, depois espelha os 13 parâmetros do slot
        na RAM ao vivo e, por fim, relê os 48 bytes para conferir a persistência.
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

        # Primeiro persiste os 48 bytes, mantendo intactos os outros dois slots.
        try:
            accepted = self.write_memory(P.BANK_MEMORY, P.BANK_ADDRESS, bytes(bank))
        except PedalTimeout as exc:
            raise PedalTimeout(
                "Timeout ao enviar o banco permanente A/B/C. Nenhum parâmetro ao vivo foi aplicado; "
                "o resultado da gravação permanente precisa ser conferido antes de tentar novamente."
            ) from exc
        if not accepted:
            raise PedalError("O pedal recusou a gravação permanente do banco A/B/C.")
        if progress:
            progress(25)
        time.sleep(0.25)

        # Depois espelha os parâmetros do slot selecionado na RAM ao vivo.
        for i, name in enumerate(P.PARAM_NAMES):
            value = clean[name]
            addr = P.live_param_address(name, slot)
            try:
                accepted = self.write_memory(P.LIVE_PARAM_MEMORY, addr, bytes((value,)))
            except PedalTimeout as exc:
                # O banco já foi enviado. Não emitir rollback automático após timeout:
                # uma resposta atrasada poderia ser confundida com a próxima gravação.
                raise PedalTimeout(
                    f"O banco permanente já foi enviado, mas houve timeout ao aplicar o slot {slot}, "
                    f"parâmetro '{name}', endereço 0x{addr:08X}. "
                    "Não repita a gravação; reconecte e leia os presets para conferir o estado."
                ) from exc
            if not accepted:
                raise PedalError(
                    f"O banco permanente já foi enviado, mas o pedal recusou {name} "
                    f"(slot {slot}, endereço 0x{addr:08X}). Reconecte e leia os presets antes de tentar novamente."
                )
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


    def write_ir_slot(self, slot_index: int, sector: bytes, progress: Optional[Callable[[int], None]] = None) -> Path:
        """Faz backup, apaga, grava e confere um setor IR de 4096 bytes.

        Deliberately fail closed: the current flash map was verified for Cube Baby
        AC, while this project owner's pedal is the standard Cube Baby. Do not
        erase/write flash until a read-only model probe and matching map exist.
        """
        if not IR_WRITE_COMPATIBILITY_CONFIRMED:
            raise PedalError(
                "Gravação de IR bloqueada por segurança: o modelo conectado é Cube Baby "
                "convencional e o mapa de memória deste gravador ainda não foi validado "
                "para ele. Nenhum endereço foi apagado ou gravado. Os presets A/B/C "
                "continuam disponíveis."
            )
        if not 0 <= int(slot_index) <= 7:
            raise PedalError("O slot IR deve estar entre 1 e 8.")
        if len(sector) != 4096:
            raise PedalError("Imagem IR interna inválida: esperado setor de 4096 bytes.")
        with self._lock:
            memory = 0
            address = 0x00069000 + int(slot_index) * 0x1000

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
            if not ack.accepted:
                raise PedalError(
                    f"O pedal rejeitou o comando de apagar a IR {slot_index+1}. "
                    f"Nenhum bloco foi gravado. Backup preservado: {backup_path}."
                )
            time.sleep(0.25)
            if progress: progress(10)

            # Grava o setor em blocos compatíveis com o tráfego observado do CubeSuite.
            for off in range(0, 4096, 128):
                chunk = sector[off:off+128]
                try:
                    accepted = self.write_memory(memory, address + off, chunk)
                    if not accepted:
                        raise PedalError(
                            f"O pedal rejeitou o bloco {off//128+1} da IR {slot_index+1}. "
                            f"Backup anterior: {backup_path}. Não repita antes de ler o slot."
                        )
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