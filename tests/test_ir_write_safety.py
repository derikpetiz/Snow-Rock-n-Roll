from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import cubebaby.client as client_module
from cubebaby.client import CubeBabyClient, PedalError, IR_WRITE_COMPATIBILITY_CONFIRMED


class FakeIRClient(CubeBabyClient):
    def __init__(self, erase_accepted=True, write_accepted=True):
        super().__init__()
        self.erase_accepted = erase_accepted
        self.write_accepted = write_accepted
        self.write_calls = 0

    def read_memory(self, memory, address, length, timeout=1.0):
        return bytes(length)

    def _request(self, sysex, match, timeout):
        return SimpleNamespace(accepted=self.erase_accepted)

    def write_memory(self, memory, address, data, timeout=1.0):
        self.write_calls += 1
        return self.write_accepted


def run_case(erase_accepted, write_accepted):
    with TemporaryDirectory() as tmp:
        with patch.object(Path, "home", return_value=Path(tmp)):
            client = FakeIRClient(erase_accepted, write_accepted)
            try:
                # Exercise legacy ACK handling independently from the model guard.
                with patch.object(client_module, "IR_WRITE_COMPATIBILITY_CONFIRMED", True):
                    client.write_ir_slot(0, b"\x01" * 4096)
            except PedalError as exc:
                backups = list((Path(tmp) / "Documents").rglob("*.bin"))
                backup_ok = len(backups) == 1 and backups[0].stat().st_size == 4096
                return str(exc), client.write_calls, backup_ok
            raise AssertionError("Expected the IR write to be rejected")



def test_ir_write_is_blocked_for_unverified_standard_model():
    client = CubeBabyClient()
    try:
        client.write_ir_slot(0, b"\\x01" * 4096)
    except PedalError as exc:
        assert "bloqueada por segurança" in str(exc)
        assert "Nenhum endereço foi apagado ou gravado" in str(exc)
    else:
        raise AssertionError("IR flash write must fail closed until model compatibility is verified")
    assert IR_WRITE_COMPATIBILITY_CONFIRMED is False

def main():
    test_ir_write_is_blocked_for_unverified_standard_model()
    msg, calls, backups = run_case(False, True)
    assert "rejeitou o comando de apagar" in msg
    assert calls == 0
    assert backups is True

    msg, calls, backups = run_case(True, False)
    assert "rejeitou o bloco 1" in msg
    assert calls == 1
    assert backups is True
    print("OK: ACK negativo de erase/write interrompe a operação e preserva backup.")


if __name__ == "__main__":
    main()