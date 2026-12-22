"""Leitura e preparação de WAV PCM/IEEE-float para IR da CUBE Baby."""
from __future__ import annotations
import math
import struct
from pathlib import Path

TARGET_RATE = 48000
SAMPLE_COUNT = 512
SECTOR_SIZE = 4096

def decode_wav(path: str | Path) -> tuple[list[float], int, int]:
    raw = Path(path).read_bytes()
    if len(raw) < 44 or raw[:4] not in (b"RIFF", b"RF64") or raw[8:12] != b"WAVE":
        raise ValueError("Arquivo inválido: selecione um WAV PCM ou float.")
    offset = 12
    fmt = None
    data = None
    while offset + 8 <= len(raw):
        chunk_id = raw[offset:offset+4]
        chunk_size = struct.unpack_from("<I", raw, offset+4)[0]
        start = offset + 8
        end = min(len(raw), start + chunk_size)
        chunk = raw[start:end]
        if chunk_id == b"fmt ":
            if len(chunk) < 16:
                raise ValueError("Cabeçalho WAV incompleto.")
            code, channels, rate, _byte_rate, block_align, bits = struct.unpack_from("<HHIIHH", chunk, 0)
            if code == 0xFFFE and len(chunk) >= 40:
                code = struct.unpack_from("<H", chunk, 24)[0]
            fmt = (code, channels, rate, block_align, bits)
        elif chunk_id == b"data":
            data = chunk
        offset = start + chunk_size + (chunk_size & 1)
    if fmt is None or data is None:
        raise ValueError("O WAV precisa conter os blocos fmt e data.")
    code, channels, rate, block_align, bits = fmt
    if channels < 1 or rate < 1 or bits not in (16, 24, 32, 64):
        raise ValueError("Formato WAV não suportado. Use PCM 16/24/32 bits ou float 32/64 bits.")
    width = bits // 8
    if code not in (1, 3) or (code == 3 and bits not in (32, 64)) or block_align < channels * width:
        raise ValueError("Formato WAV não suportado. Use PCM ou IEEE float.")
    frames = len(data) // block_align
    samples = []
    for i in range(frames):
        total = 0.0
        for ch in range(channels):
            off = i * block_align + ch * width
            if code == 3:
                v = struct.unpack_from("<f" if width == 4 else "<d", data, off)[0]
            elif width == 2:
                v = int.from_bytes(data[off:off+width], "little", signed=True) / 32768.0
            elif width == 3:
                n = int.from_bytes(data[off:off+width], "little", signed=False)
                if n & 0x800000: n -= 1 << 24
                v = n / 8388608.0
            else:
                v = int.from_bytes(data[off:off+width], "little", signed=True) / 2147483648.0
            total += v if math.isfinite(v) else 0.0
        samples.append(total / channels)
    if not samples:
        raise ValueError("O WAV não contém amostras.")
    if rate != TARGET_RATE:
        new_count = max(1, round(len(samples) * TARGET_RATE / rate))
        converted = []
        ratio = rate / TARGET_RATE
        for i in range(new_count):
            pos = i * ratio
            a = min(int(pos), len(samples)-1)
            b = min(a+1, len(samples)-1)
            frac = pos-a
            converted.append(samples[a] + (samples[b]-samples[a])*frac)
        samples = converted
    samples = samples[:SAMPLE_COUNT]
    samples.extend([0.0] * (SAMPLE_COUNT-len(samples)))
    return samples, rate, channels

def build_ir_sector(
    path: str | Path,
    volume: float = 0.5,
    *,
    slot_index: int = 7,
) -> bytes:
    """Build a 4096-byte ROM sector with the marker expected by its Cube Baby slot.

    Factory slots 1–7 (indices 0–6) use the 0x01 presence marker. The final
    upload slot (index 7) uses the zero marker. The default preserves the
    upload-slot format for callers that do not specify a destination.
    """
    if not isinstance(slot_index, int) or not 0 <= slot_index <= 7:
        raise ValueError("O slot IR deve estar entre 1 e 8.")
    if not math.isfinite(float(volume)):
        raise ValueError("O volume da IR precisa ser um número finito.")

    samples, _, _ = decode_wav(path)
    sector = bytearray(SECTOR_SIZE)
    presence = b"\x00\x00\x00\x00" if slot_index == 7 else b"\x01\x00\x00\x00"
    struct.pack_into("<4s f", sector, 0, presence, float(volume))
    for i, sample in enumerate(samples):
        if not math.isfinite(sample):
            sample = 0.0
        struct.pack_into("<f", sector, 8 + i * 4, max(-1.0, min(1.0, sample)))
    return bytes(sector)