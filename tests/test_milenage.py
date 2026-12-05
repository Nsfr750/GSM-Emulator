"""
Tests for the MILENAGE authentication algorithm.

Test vectors from 3GPP TS 35.208 (Design conformance test data),
Test Set 1 — verified against the binary-format reference table.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import pytest

from milenage import (
    milenage,
    milenage_f1_star,
    milenage_f5_star,
    generate_opc,
    hex_to_bytes,
    bytes_to_hex,
)


# 3GPP TS 35.208 — Test Set 1
K = bytes.fromhex("465B5CE8B199B49FAA5F0A2EE238A6BC")
OP = bytes.fromhex("CDC202D5123E20F62B6D676AC72CB318")
OPC = bytes.fromhex("CD63CB71954A9F4E48A5994E37A02BAF")
RAND = bytes.fromhex("23553CBE9637A89D218AE64DAE47BF35")
SQN = bytes.fromhex("FF9BB4D0B607")
AMF = bytes.fromhex("B9B9")

EXP_MAC_A = bytes.fromhex("4A9FFAC354DFAFB3")
EXP_MAC_S = bytes.fromhex("01CFAF9EC4E871E9")
EXP_RES = bytes.fromhex("A54211D5E3BA50BF")
EXP_CK = bytes.fromhex("B40BA9A3C58B2A05BBF0D987B21BF8CB")
EXP_IK = bytes.fromhex("F769BCD751044604127672711C6D3441")
EXP_AK = bytes.fromhex("AA689C648370")
EXP_AK_STAR = bytes.fromhex("451E8BECA43B")


class TestGenerateOpc:
    """OPc derivation: OPc = OP XOR E_K(OP)."""

    def test_test_set_1(self):
        assert generate_opc(OP, K) == OPC

    def test_invalid_lengths(self):
        with pytest.raises(ValueError):
            generate_opc(b"\x00" * 8, K)
        with pytest.raises(ValueError):
            generate_opc(OP, b"\x00" * 20)


class TestMilenage:
    """f1-f5 against 3GPP TS 35.208 Test Set 1."""

    def test_vector_set_1(self):
        mac_a, res, ck, ik, ak = milenage(OPC, K, RAND, SQN, AMF)
        assert mac_a == EXP_MAC_A
        assert res == EXP_RES
        assert ck == EXP_CK
        assert ik == EXP_IK
        assert ak == EXP_AK

    def test_output_lengths(self):
        mac_a, res, ck, ik, ak = milenage(OPC, K, RAND, SQN, AMF)
        assert len(mac_a) == 8
        assert len(res) == 8
        assert len(ck) == 16
        assert len(ik) == 16
        assert len(ak) == 6

    def test_sqn_affects_mac_a(self):
        """SQN is part of IN1 — a different SQN must change MAC-A."""
        mac_a1, _, _, _, _ = milenage(OPC, K, RAND, SQN, AMF)
        mac_a2, _, _, _, _ = milenage(OPC, K, RAND, bytes(6), AMF)
        assert mac_a1 != mac_a2

    def test_sqn_does_not_affect_ak_res(self):
        """f2-f5 don't take SQN as input."""
        _, res1, ck1, ik1, ak1 = milenage(OPC, K, RAND, SQN, AMF)
        _, res2, ck2, ik2, ak2 = milenage(OPC, K, RAND, bytes(6), AMF)
        assert (res1, ck1, ik1, ak1) == (res2, ck2, ik2, ak2)

    def test_deterministic(self):
        assert milenage(OPC, K, RAND, SQN, AMF) == milenage(OPC, K, RAND, SQN, AMF)

    @pytest.mark.parametrize("field", ["k", "opc", "rand"])
    def test_invalid_16_byte_fields(self, field):
        kwargs = dict(opc=OPC, k=K, rand=RAND, sqn=SQN, amf=AMF)
        kwargs[field] = b"\x00" * 8
        with pytest.raises(ValueError):
            milenage(**kwargs)

    def test_invalid_sqn_amf(self):
        with pytest.raises(ValueError):
            milenage(OPC, K, RAND, b"\x00" * 5, AMF)
        with pytest.raises(ValueError):
            milenage(OPC, K, RAND, SQN, b"\x00")


class TestResyncFunctions:
    """f1* (MAC-S) and f5* (AK*) re-synchronization functions."""

    def test_f1_star_vector(self):
        assert milenage_f1_star(OPC, K, RAND, SQN, AMF) == EXP_MAC_S

    def test_f5_star_vector(self):
        assert milenage_f5_star(OPC, K, RAND) == EXP_AK_STAR

    def test_f1_star_invalid_lengths(self):
        with pytest.raises(ValueError):
            milenage_f1_star(OPC, b"\x00" * 8, RAND, SQN, AMF)

    def test_f5_star_invalid_lengths(self):
        with pytest.raises(ValueError):
            milenage_f5_star(OPC, K, b"\x00" * 8)


class TestHexHelpers:
    def test_roundtrip(self):
        data = bytes(range(256))
        assert hex_to_bytes(bytes_to_hex(data)) == data

    def test_prefix_and_spaces(self):
        assert hex_to_bytes("0xAB CD") == b"\xab\xcd"
