"""Testes offline do protocolo SysEx. Não acessa hardware MIDI."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cubebaby import protocol as P


def test_seven_bit_so_gera_bytes_validos_e_volta():
    random.seed(1)
    for n in range(1, 80):
        for _ in range(100):
            data = bytes(random.randrange(256) for _ in range(n))
            encoded = P.encode_seven_bit(data)
            assert all(byte < 0x80 for byte in encoded)
            assert P.decode_seven_bit(encoded).rstrip(bytes([0])) == data.rstrip(bytes([0]))


def test_round_trip_de_mensagens():
    random.seed(2)
    for _ in range(5000):
        memory = random.randrange(6)
        address = random.choice([0, 0x80000000 + random.randrange(48), 0x69000])
        data = bytes(random.randrange(256) for _ in range(random.choice([1, 16, 48, 128])))
        message = P.decode_message(P.encode_memory_write_request(memory, address, data))
        assert (
            message.kind,
            message.memory,
            message.address,
            message.data,
            message.envelope.checksum_valid,
        ) == ("memory-write-request", memory, address, data, True)


def test_endereco_dos_parametros():
    assert P.live_param_address("type", "A") == 0x80000000
    assert P.live_param_address("toneSection", "C") == 0x8000002C


def test_ack_nonzero_significa_sucesso():
    rejected = P.decode_message(P.encode_envelope(P.MSG_ACK, bytes([0])))
    accepted = P.decode_message(P.encode_envelope(P.MSG_ACK, bytes([1])))
    assert rejected.kind == "ack" and rejected.accepted is False
    assert accepted.kind == "ack" and accepted.accepted is True


if __name__ == "__main__":
    test_seven_bit_so_gera_bytes_validos_e_volta()
    test_round_trip_de_mensagens()
    test_endereco_dos_parametros()
    test_ack_nonzero_significa_sucesso()
    print("OK: codificação SysEx, round-trip, endereços A/B/C e ACK conforme captura física.")
