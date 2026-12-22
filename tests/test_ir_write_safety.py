from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import cubebaby.client as client_module
from cubebaby.client import CubeBabyClient, PedalError, IR_WRITE_COMPATIBILITY_CONFIRMED


class FakeIRClient(CubeBabyClient):
    def __init__(self, apply_writes=True):
        super().__init__()
        self.apply_writes = apply_writes
        self.write_calls = 0
        self.memory = bytearray(4096)

    def read_memory(self, memory, address, length, timeout=1.0):
        if memory != 0 or not 0x69000 <= address <= 0x69000 + 4096 - length:
            raise PedalError("Unexpected fake read address")
        offset = address - 0x69000
        return bytes(self.memory[offset:offset + length])

    def _request(self, sysex, match, timeout):
        # Captured Cube Baby ACKs can report rawValue=0 / accepted=False.
        return SimpleNamespace(accepted=False)

    def write_memory(self, memory, address, data, timeout=1.0):
        self.write_calls += 1
        if self.apply_writes:
            offset = address - 0x69000
            self.memory[offset:offset + len(data)] = data
        # Simulate the physical capture: rawValue=0 is not an affirmative ACK.
        return False


def run_case(apply_writes):
    with TemporaryDirectory() as tmp:
        with patch.object(Path, "home", return_value=Path(tmp)):
            client = FakeIRClient(apply_writes=apply_writes)
            try:
                # Exercise readback behavior independently from the model guard.
                with patch.object(client_module, "IR_WRITE_COMPATIBILITY_CONFIRMED", True):
                    backup = client.write_ir_slot(0, b"\\x01" * 4096)
                error = None
            except PedalError as exc:
                backup = None
                error = str(exc)
            backups = list((Path(tmp) / "Documents").rglob("*.bin"))
            backup_ok = len(backups) == 1 and backups[0].stat().st_size == 4096
            return error, client.write_calls, backup_ok, backup


def test_ir_write_is_blocked_for_unverified_standard_model():
    client = CubeBabyClient()
    try:
        client.write_ir_slot(0, b"\\x01" * 4096)
    except PedalError as exc:
        assert "bloqueada por segurança" in str(exc)
        assert "Nenhum endereço foi apagado ou gravado" in str(exc)
    else:
        raise AssertionError("IR flash write must fail closed until model compatibility is confirmed")
    assert IR_WRITE_COMPATIBILITY_CONFIRMED is False


def main():
    test_ir_write_is_blocked_for_unverified_standard_model()

    # A negative ACK must not override a byte-for-byte successful readback.
    error, calls, backups, backup = run_case(True)
    assert error is None
    assert calls == 32
    assert backups is True
    assert backup.is_file()

    # If the device did not actually store the bytes, readback must fail closed.
    error, calls, backups, backup = run_case(False)
    assert "não corresponde ao arquivo" in error
    assert calls == 32
    assert backups is True
    assert backup is None

    print("OK: guard bloqueia hardware não validado; readback integral decide sucesso apesar do ACK negativo.")


if __name__ == "__main__":
    main()
