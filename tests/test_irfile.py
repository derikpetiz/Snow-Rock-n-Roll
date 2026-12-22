"""Offline tests for Cube Baby IR ROM sector markers and WAV packing."""
import struct
import sys
import tempfile
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cubebaby.irfile import SECTOR_SIZE, build_ir_sector

FACTORY_MARKER = b"\x01\x00\x00\x00"
UPLOAD_MARKER = b"\x00\x00\x00\x00"


def make_test_wav(path: Path) -> None:
    frames = b"".join(struct.pack("<h", int(12000 * ((i % 32) - 16) / 16)) for i in range(512))
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(frames)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = Path(tmp) / "test-ir.wav"
        make_test_wav(wav_path)

        for slot_index in range(8):
            sector = build_ir_sector(wav_path, slot_index=slot_index)
            expected = UPLOAD_MARKER if slot_index == 7 else FACTORY_MARKER
            assert len(sector) == SECTOR_SIZE
            assert sector[:4] == expected, f"wrong presence marker for IR {slot_index + 1}"
            assert struct.unpack_from("<f", sector, 4)[0] == 0.5

        # Legacy/default callers target the dedicated final upload slot.
        assert build_ir_sector(wav_path)[:4] == UPLOAD_MARKER

        for invalid in (-1, 8):
            try:
                build_ir_sector(wav_path, slot_index=invalid)
            except ValueError:
                pass
            else:
                raise AssertionError(f"slot_index={invalid} should be rejected")

    print("OK: factory slots use marker 01, upload slot 8 uses marker 00, all sectors are 4096 bytes.")


if __name__ == "__main__":
    main()
