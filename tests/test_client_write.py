"""Testes offline da persistência A/B/C; não acessa hardware MIDI."""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cubebaby import protocol as P
from cubebaby.client import SimulatedPedal


def test_enderecos_live_dos_tres_slots():
    assert P.live_param_address("delaySection", "A") == 0x8000000B
    assert P.live_param_address("delaySection", "B") == 0x8000001B
    assert P.live_param_address("delaySection", "C") == 0x8000002B
    assert P.live_param_address("toneSection", "C") == 0x8000002C


def test_gravacao_preserva_os_outros_slots():
    for slot in P.SLOT_IDS:
        pedal = SimulatedPedal()
        before = pedal.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
        params = P.decode_preset_bank(before)[slot]
        params["gain"] = 6
        params["delaySection"] = 1
        result = pedal.write_all_params(slot, params)
        after = pedal.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
        idx = P.SLOT_IDS.index(slot)
        start = idx * P.PRESET_SLOT_BYTES
        assert after[start + 1] == 6
        assert after[start + 11] == 1
        for other in P.SLOT_IDS:
            if other == slot:
                continue
            j = P.SLOT_IDS.index(other)
            assert after[j * P.PRESET_SLOT_BYTES:(j + 1) * P.PRESET_SLOT_BYTES] == before[j * P.PRESET_SLOT_BYTES:(j + 1) * P.PRESET_SLOT_BYTES]
        assert result[slot]["gain"] == 6
        assert result[slot]["delaySection"] == 1


if __name__ == "__main__":
    test_enderecos_live_dos_tres_slots()
    test_gravacao_preserva_os_outros_slots()
    print("OK: endereços A/B/C e gravação simulada preservam os outros slots.")