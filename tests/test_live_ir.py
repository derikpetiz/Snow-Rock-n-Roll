"""Offline tests for volatile Cube Baby DSP IR loading."""
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cubebaby.client import CubeBabyClient, PedalError


class FakeLiveIRClient(CubeBabyClient):
    def __init__(self, valid_marker=True):
        super().__init__()
        self.device_name = "SINCO-CubeBaby"
        self.rom = bytearray(8 * 4096)
        self.live_flag = bytearray(4)
        self.live_data = bytearray(2052)
        self.write_calls = 0
        self.rom[:4] = bytes((1, 0, 0, 0)) if valid_marker else bytes(4)
        struct.pack_into("<f", self.rom, 4, 0.5)
        for i in range(512):
            struct.pack_into("<f", self.rom, 8 + i * 4, (i % 17) / 20.0)

    def read_memory(self, memory, address, length, timeout=1.0):
        if memory == 0 and 0x69000 <= address < 0x71000:
            offset = address - 0x69000
            return bytes(self.rom[offset:offset + length])
        if memory == 4 and address == 0x764:
            return bytes(self.live_flag[:length])
        if memory == 4 and address >= 0x768:
            offset = address - 0x768
            return bytes(self.live_data[offset:offset + length])
        raise PedalError("Unexpected fake read")

    def write_memory(self, memory, address, data, timeout=1.0):
        self.write_calls += 1
        if memory == 4 and address == 0x764:
            self.live_flag[:len(data)] = data
            return False
        if memory == 4 and address >= 0x768:
            offset = address - 0x768
            self.live_data[offset:offset + len(data)] = data
            return False
        raise PedalError("Unexpected fake write")

    def _request(self, sysex, match, timeout):
        return SimpleNamespace(accepted=False)


def test_live_ir_payload_is_loaded_and_verified():
    client = FakeLiveIRClient()
    expected = bytes(client.rom[4:2056])
    rom_before = bytes(client.rom)
    client.apply_live_ir_from_cabinet(1)
    assert bytes(client.live_data) == expected
    assert bytes(client.live_flag) == bytes((1, 0, 0, 0))
    assert bytes(client.rom) == rom_before
    assert client.write_calls > 0


def test_invalid_rom_marker_blocks_dsp_load():
    client = FakeLiveIRClient(valid_marker=False)
    try:
        client.apply_live_ir_from_cabinet(1)
    except PedalError as exc:
        assert "cabeçalho válido" in str(exc)
    else:
        raise AssertionError("Invalid ROM marker must block live DSP loading")
    assert not any(client.live_data)
    assert client.write_calls == 0


if __name__ == "__main__":
    test_live_ir_payload_is_loaded_and_verified()
    test_invalid_rom_marker_blocks_dsp_load()
    print("OK: IR ROM é carregada na RAM do DSP e conferida; cabeçalho inválido bloqueia.")