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


class IRLoadingSimulatedPedal(SimulatedPedal):
    def __init__(self):
        super().__init__()
        self.loaded_cabinets = []

    def apply_live_ir_from_cabinet(self, cabinet):
        self.loaded_cabinets.append(cabinet)


def test_preset_com_ir_ativa_carrega_cabinet_no_dsp():
    pedal = IRLoadingSimulatedPedal()
    before = pedal.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
    params = P.decode_preset_bank(before)["A"]
    params["cabinet"] = 5
    params["irSection"] = 1
    pedal.write_all_params("A", params)
    assert pedal.loaded_cabinets == [5]


class OrderedSimulatedPedal(SimulatedPedal):
    def __init__(self):
        super().__init__()
        self.live_write_order = []

    def write_memory(self, memory, address, data):
        if memory == P.LIVE_PARAM_MEMORY and address >= P.LIVE_PARAM_BASE_ADDRESS:
            offset = address - P.LIVE_PARAM_BASE_ADDRESS
            field_index = offset % P.PRESET_SLOT_BYTES
            if field_index < len(P.PARAM_NAMES):
                self.live_write_order.append(P.PARAM_NAMES[field_index])
        return super().write_memory(memory, address, data)


def test_ir_section_is_enabled_before_cabinet_change():
    pedal = OrderedSimulatedPedal()
    before = pedal.read_memory(P.BANK_MEMORY, P.BANK_ADDRESS, P.PRESET_BANK_BYTES)
    params = P.decode_preset_bank(before)["A"]
    params["irSection"] = 1
    params["cabinet"] = 1
    pedal.write_all_params("A", params)
    assert pedal.live_write_order.index("irSection") < pedal.live_write_order.index("cabinet")


if __name__ == "__main__":
    test_enderecos_live_dos_tres_slots()
    test_gravacao_preserva_os_outros_slots()
    test_preset_com_ir_ativa_carrega_cabinet_no_dsp()
    test_ir_section_is_enabled_before_cabinet_change()
    print("OK: endereços A/B/C, preservação, carga de IR e ordem de ativação.")