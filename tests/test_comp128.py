"""
Tests for the COMP128 A3/A8 authentication algorithms (v1, v2, v3).

Test vectors are published reference values
(Ki = RAND = 00112233445566778899AABBCCDDEEFF).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import pytest

from comp128 import (
    comp128,
    comp128v1,
    comp128v2,
    comp128v3,
    hex_to_bytes,
    bytes_to_hex,
)


KI = bytes.fromhex("00112233445566778899AABBCCDDEEFF")
RAND = bytes.fromhex("00112233445566778899AABBCCDDEEFF")


class TestComp128v1:
    """COMP128v1 test vectors and behavior."""

    def test_published_vector(self):
        sres, kc = comp128v1(KI, RAND)
        assert sres == bytes.fromhex("04A66BA8")
        assert kc == bytes.fromhex("F87EB8222CEA3400")

    def test_comp128_alias_is_v1(self):
        assert comp128(KI, RAND) == comp128v1(KI, RAND)

    def test_output_lengths(self):
        sres, kc = comp128v1(KI, RAND)
        assert len(sres) == 4
        assert len(kc) == 8

    def test_kc_last_byte_zero(self):
        """COMP128v1 always returns Kc[7] = 0 (54-bit effective key)."""
        _, kc = comp128v1(bytes(16), bytes(range(16)))
        assert kc[7] == 0

    def test_deterministic(self):
        assert comp128v1(KI, RAND) == comp128v1(KI, RAND)

    def test_different_rand_different_output(self):
        sres1, _ = comp128v1(KI, RAND)
        sres2, _ = comp128v1(KI, bytes(16))
        assert sres1 != sres2

    def test_invalid_ki_length(self):
        with pytest.raises(ValueError):
            comp128v1(b"\x00" * 15, RAND)

    def test_invalid_rand_length(self):
        with pytest.raises(ValueError):
            comp128v1(KI, b"\x00" * 17)


class TestComp128v2:
    """COMP128v2 test vectors and behavior."""

    def test_published_vector(self):
        sres, kc = comp128v2(KI, RAND)
        assert sres == bytes.fromhex("6FB9EB06")
        assert kc == bytes.fromhex("605D954FFDEFE800")

    def test_kc_last_10_bits_zero(self):
        """COMP128v2 zeroes the last 10 bits of Kc (54-bit key)."""
        _, kc = comp128v2(KI, bytes(range(16)))
        assert kc[7] == 0
        assert kc[6] & 0x03 == 0

    def test_invalid_lengths(self):
        with pytest.raises(ValueError):
            comp128v2(b"\x00" * 8, RAND)
        with pytest.raises(ValueError):
            comp128v2(KI, b"\x00" * 8)


class TestComp128v3:
    """COMP128v3 test vectors and behavior."""

    def test_published_vector(self):
        sres, kc = comp128v3(KI, RAND)
        assert sres == bytes.fromhex("6FB9EB06")
        assert kc == bytes.fromhex("605D954FFDEFEA7F")

    def test_v2_v3_same_sres(self):
        """v2 and v3 share the core algorithm: SRES must match."""
        sres2, _ = comp128v2(KI, RAND)
        sres3, _ = comp128v3(KI, RAND)
        assert sres2 == sres3

    def test_v3_kc_stronger_than_v2(self):
        """v3 keeps the last 10 bits of Kc that v2 zeroes."""
        _, kc2 = comp128v2(KI, RAND)
        _, kc3 = comp128v3(KI, RAND)
        assert kc2[:6] == kc3[:6]
        assert kc2[6] == (kc3[6] & 0xFC)
        assert kc2[7] == 0


class TestHexHelpers:
    """Hex conversion utilities."""

    def test_bytes_to_hex_uppercase(self):
        assert bytes_to_hex(b"\x01\xab\xff") == "01ABFF"

    def test_hex_to_bytes_plain(self):
        assert hex_to_bytes("0123456789ABCDEF") == bytes.fromhex("0123456789ABCDEF")

    def test_hex_to_bytes_with_prefix_and_spaces(self):
        assert hex_to_bytes("0x00 0x11 22") == b"\x00\x11\x22"

    def test_roundtrip(self):
        data = bytes(range(256))
        assert hex_to_bytes(bytes_to_hex(data)) == data
