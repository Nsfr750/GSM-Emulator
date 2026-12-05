"""
Tests for the GSM emulator APDU command processing.

No serial hardware is required: APDUs are fed directly to the
emulator's command processor.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import pytest

from comp128 import comp128v1
from gsm_emulator import GSMEmulator, SIMFiles, parse_imsi, parse_ki

IMSI = "082620103048571130"
KI = bytes.fromhex("00112233445566778899AABBCCDDEEFF")


@pytest.fixture
def emu() -> GSMEmulator:
    return GSMEmulator(IMSI, KI)


def apdu(ins: int, p1: int = 0, p2: int = 0, data: bytes = b"", lc: int = 0) -> bytes:
    """Build a case-2/3 APDU: CLA INS P1 P2 [Lc data] / [Le]."""
    if data:
        return bytes([0xA0, ins, p1, p2, len(data)]) + data
    return bytes([0xA0, ins, p1, p2, lc])


class TestInit:
    def test_bad_ki_rejected(self):
        with pytest.raises(ValueError):
            GSMEmulator(IMSI, b"\x00" * 8)

    def test_imsi_ef_initialized(self, emu):
        ef = emu._files[SIMFiles.EF_IMSI]
        assert ef[0] == 9  # BCD length byte
        assert len(ef) == 10


class TestSelect:
    def test_select_mf(self, emu):
        _, sw = emu._process_apdu(apdu(0xA4, data=bytes([0x3F, 0x00])))
        assert sw == 0x9000
        assert emu._current_df == SIMFiles.MF

    def test_select_df_gsm(self, emu):
        _, sw = emu._process_apdu(apdu(0xA4, data=bytes([0x7F, 0x20])))
        assert sw == 0x9000
        assert emu._current_df == SIMFiles.DF_GSM

    def test_select_known_ef(self, emu):
        _, sw = emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x07])))
        assert sw == 0x9000
        assert emu._current_ef == SIMFiles.EF_IMSI

    def test_select_unknown_ef(self, emu):
        _, sw = emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x99])))
        assert sw == 0x6A82

    def test_select_short_data(self, emu):
        _, sw = emu._process_apdu(apdu(0xA4, data=b"\x6f"))
        assert sw == 0x6700


class TestReadBinary:
    def test_read_without_selection_fails(self, emu):
        _, sw = emu._process_apdu(apdu(0xB0, lc=9))
        assert sw == 0x6982

    def test_read_imsi(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x07])))
        data, sw = emu._process_apdu(apdu(0xB0, lc=10))
        assert sw == 0x9000
        assert data == emu._files[SIMFiles.EF_IMSI]
        assert data[0] == 9

    def test_read_out_of_bounds(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x38])))  # EF_SST, 4 bytes
        _, sw = emu._process_apdu(apdu(0xB0, lc=8))
        assert sw == 0x6700


class TestAuthenticate:
    def test_internal_authenticate_flow(self, emu):
        """INTERNAL AUTHENTICATE -> 9Fxx, then GET RESPONSE -> SRES||Kc."""
        rand = bytes.fromhex("00112233445566778899AABBCCDDEEFF")

        _, sw = emu._process_apdu(apdu(0x88, data=rand))
        assert sw == 0x9F0C

        resp, sw = emu._process_apdu(apdu(0xC0, lc=12))
        assert sw == 0x9000
        assert resp is not None and len(resp) == 12

        exp_sres, exp_kc = comp128v1(KI, rand)
        assert resp[:4] == exp_sres
        assert resp[4:] == exp_kc

    def test_auth_bad_rand_length(self, emu):
        _, sw = emu._process_apdu(apdu(0x88, data=b"\x00" * 8))
        assert sw == 0x6700

    def test_get_response_without_auth(self, emu):
        _, sw = emu._process_apdu(apdu(0xC0, lc=12))
        assert sw == 0x9804

    def test_kc_stored_in_ef_kc(self, emu):
        """After authentication, EF_Kc must contain Kc + sequence byte."""
        rand = bytes.fromhex("00112233445566778899AABBCCDDEEFF")
        emu._process_apdu(apdu(0x88, data=rand))
        _, exp_kc = comp128v1(KI, rand)
        assert emu._files[SIMFiles.EF_KC] == exp_kc + b"\x01"


class TestRecordFiles:
    def test_select_and_read_sms_record(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x3C])))  # EF_SMS
        resp, sw = emu._process_apdu(apdu(0xB2, p1=1, p2=0x04, lc=176))
        assert sw == 0x9000
        assert len(resp) == 176

    def test_record_out_of_range(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x3C])))
        _, sw = emu._process_apdu(apdu(0xB2, p1=99, p2=0x04))
        assert sw == 0x6A83

    def test_update_record(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x3A])))  # EF_ADN (28B)
        data = b"\xaa" * 28
        _, sw = emu._process_apdu(apdu(0xDC, p1=1, p2=0x04, data=data))
        assert sw == 0x9000
        assert emu._record_files[SIMFiles.EF_ADN][0] == data

    def test_read_record_on_transparent_fails(self, emu):
        emu._process_apdu(apdu(0xA4, data=bytes([0x6F, 0x07])))  # EF_IMSI
        _, sw = emu._process_apdu(apdu(0xB2, p1=1, p2=0x04))
        assert sw == 0x6A82


class TestDispatch:
    def test_unknown_ins(self, emu):
        _, sw = emu._process_apdu(apdu(0x99))
        assert sw == 0x6D00

    def test_unknown_cla(self, emu):
        _, sw = emu._process_apdu(bytes([0xFF, 0xA4, 0x00, 0x00, 0x00]))
        assert sw == 0x6E00

    def test_short_apdu_returns_none(self, emu):
        assert emu._process_apdu(b"\xa0\xa4") is None


class TestParsers:
    def test_parse_imsi_strips_prefix(self):
        assert parse_imsi("0x082620103048571130") == IMSI
        assert parse_imsi(IMSI) == IMSI

    def test_parse_ki(self):
        assert parse_ki("0x00112233445566778899AABBCCDDEEFF") == KI
        with pytest.raises(ValueError):
            parse_ki("ZZZZ")
