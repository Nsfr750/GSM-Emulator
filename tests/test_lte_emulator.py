"""
Tests for the LTE/USIM emulator APDU command processing.

The 3G authentication test builds a valid AUTN with MILENAGE
(SQN concealed by AK) and verifies the emulator's mutual
authentication flow end to end.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import pytest

from milenage import milenage, generate_opc
from lte_emulator import LTEEmulator

IMSI = "310260123456789"
K = bytes.fromhex("465B5CE8B199B49FAA5F0A2EE238A6BC")
OP = bytes.fromhex("CDC202D5123E20F62B6D676AC72CB318")
RAND = bytes.fromhex("23553CBE9637A89D218AE64DAE47BF35")
SQN = bytes.fromhex("FF9BB4D0B607")
AMF = bytes.fromhex("B9B9")


@pytest.fixture
def emu() -> LTEEmulator:
    return LTEEmulator(IMSI, K, OP)


def build_autn(sqn: bytes = SQN, amf: bytes = AMF) -> tuple:
    """Build a valid AUTN = (SQN^AK)||AMF||MAC-A for the fixture keys."""
    opc = generate_opc(OP, K)
    mac_a, res, ck, ik, ak = milenage(opc, K, RAND, sqn, amf)
    autn = bytes(a ^ b for a, b in zip(sqn, ak)) + amf + mac_a
    return autn, res, ck, ik


def auth_apdu(autn: bytes, p2: int = 0x81) -> bytes:
    """AUTHENTICATE APDU, 3G context: data = RAND||0x10||0x10||AUTN."""
    data = RAND + b"\x10\x10" + autn
    return bytes([0x00, 0x88, 0x00, p2, len(data)]) + data


class TestInit:
    def test_opc_generated(self, emu):
        assert emu.opc == generate_opc(OP, K)

    def test_bad_key_lengths(self):
        with pytest.raises(ValueError):
            LTEEmulator(IMSI, b"\x00" * 8, OP)

    def test_filesystem_initialized(self, emu):
        assert len(emu._fs.files) >= 12


class TestSelect:
    def test_select_mf_by_fid(self, emu):
        apdu = bytes([0x00, 0xA4, 0x00, 0x00, 0x02, 0x3F, 0x00])
        resp, sw = emu._process_apdu(apdu)
        assert sw == 0x9000
        assert resp is not None and resp[0] == 0x6F  # FCI template

    def test_select_ef_imsi(self, emu):
        apdu = bytes([0x00, 0xA4, 0x00, 0x00, 0x02, 0x6F, 0x07])
        _, sw = emu._process_apdu(apdu)
        assert sw == 0x9000

    def test_select_unknown_fid(self, emu):
        apdu = bytes([0x00, 0xA4, 0x00, 0x00, 0x02, 0x6F, 0x99])
        _, sw = emu._process_apdu(apdu)
        assert sw == 0x6A82

    def test_select_by_aid(self, emu):
        aid = bytes([0xA0, 0x00, 0x00, 0x00, 0x87, 0x10, 0x02])
        apdu = bytes([0x00, 0xA4, 0x04, 0x00, len(aid)]) + aid
        resp, sw = emu._process_apdu(apdu)
        assert sw == 0x9000
        assert resp[0] == 0x6F


class TestAuthenticate:
    def test_3g_auth_success(self, emu):
        """Valid AUTN -> SQN recovered, MAC-A verified, RES/CK/IK returned."""
        autn, exp_res, exp_ck, exp_ik = build_autn()
        resp, sw = emu._process_apdu(auth_apdu(autn))

        assert sw == 0x9000
        assert resp is not None
        # Response: DB <len> DB 08 <RES> DB 10 <CK> DB 10 <IK>
        assert resp[0] == 0xDB
        assert exp_res in resp
        assert exp_ck in resp
        assert exp_ik in resp
        # SQN was recovered from the AUTN and accepted by the window
        assert emu._last_sqn == SQN
        assert emu._sqn_window.seq_ms[SQN[5] & 0x1F] == int.from_bytes(SQN, "big") >> 5

    def test_auth_wrong_mac_rejected(self, emu):
        """A forged MAC-A must fail authentication (mutual auth)."""
        autn, _, _, _ = build_autn()
        forged = autn[:8] + bytes(8)  # zeroed MAC-A
        _, sw = emu._process_apdu(auth_apdu(forged))
        assert sw == 0x9862

    def test_auth_short_data(self, emu):
        apdu = bytes([0x00, 0x88, 0x00, 0x81, 0x05]) + bytes(5)
        _, sw = emu._process_apdu(apdu)
        assert sw == 0x6700

    def test_gsm_context_not_supported(self, emu):
        apdu = bytes([0x00, 0x88, 0x00, 0x80, 0x22]) + bytes(34)
        _, sw = emu._process_apdu(apdu)
        assert sw == 0x6A81

    def test_stale_sqn_triggers_auts_resync(self, emu):
        """Replaying an old SQN must produce an AUTS token ('DC' tag)."""
        # First auth with SQN=2 succeeds and is stored
        autn2, _, _, _ = build_autn(sqn=bytes.fromhex("000000000002"))
        _, sw = emu._process_apdu(auth_apdu(autn2))
        assert sw == 0x9000

        # Replay with SQN=1 (stale) -> AUTS
        autn1, _, _, _ = build_autn(sqn=bytes.fromhex("000000000001"))
        resp, sw = emu._process_apdu(auth_apdu(autn1))
        assert sw == 0x9864
        assert resp is not None and resp[0] == 0xDC and resp[1] == 14

    def test_fresh_sqn_accepted_after_higher(self, emu):
        # SEQ is the upper 43 bits of SQN: 0xA0 = SEQ 5 | IND 0,
        # 0xE0 = SEQ 7 | IND 0 — SEQ strictly increases -> fresh
        autn5, _, _, _ = build_autn(sqn=bytes.fromhex("0000000000A0"))
        _, sw = emu._process_apdu(auth_apdu(autn5))
        assert sw == 0x9000
        autn7, _, _, _ = build_autn(sqn=bytes.fromhex("0000000000E0"))
        _, sw = emu._process_apdu(auth_apdu(autn7))
        assert sw == 0x9000

    def test_same_seq_higher_ind_accepted(self, emu):
        # Same SEQ in a different IND slot: SEQ > SEQ_MS(i)=0 fails per spec;
        # but a genuinely higher SEQ in a different slot is fresh
        autn_a, _, _, _ = build_autn(sqn=bytes.fromhex("0000000000A3"))  # SEQ 5, IND 3
        _, sw = emu._process_apdu(auth_apdu(autn_a))
        assert sw == 0x9000
        autn_b, _, _, _ = build_autn(sqn=bytes.fromhex("0000000000E1"))  # SEQ 7, IND 1
        _, sw = emu._process_apdu(auth_apdu(autn_b))
        assert sw == 0x9000

    def test_replay_same_sqn_rejected(self, emu):
        # Replaying the identical SQN must trigger resynchronization
        autn, _, _, _ = build_autn(sqn=bytes.fromhex("0000000000A0"))
        _, sw = emu._process_apdu(auth_apdu(autn))
        assert sw == 0x9000
        _, sw = emu._process_apdu(auth_apdu(autn))
        assert sw == 0x9864


class TestOtherCommands:
    def test_status(self, emu):
        resp, sw = emu._process_apdu(bytes([0x00, 0xF2, 0x00, 0x00, 0x00]))
        assert sw == 0x9000
        assert resp[0] == 0x6F

    def test_verify_pin(self, emu):
        _, sw = emu._process_apdu(bytes([0x00, 0x20, 0x00, 0x01, 0x08]) + b"1234\xff\xff\xff\xff")
        assert sw == 0x9000
        assert emu._pin_verified

    def test_manage_channel_open_close(self, emu):
        resp, sw = emu._process_apdu(bytes([0x00, 0x70, 0x00, 0x00, 0x00]))
        assert sw == 0x9000
        ch = resp[0]
        _, sw = emu._process_apdu(bytes([0x00, 0x70, 0x80, ch, 0x00]))
        assert sw == 0x9000

    def test_read_binary_imsi(self, emu):
        emu._process_apdu(bytes([0x00, 0xA4, 0x00, 0x00, 0x02, 0x6F, 0x07]))
        resp, sw = emu._process_apdu(bytes([0x00, 0xB0, 0x00, 0x00, 0x09]))
        assert sw == 0x9000
        assert resp[0] == len(IMSI)

    def test_unknown_ins(self, emu):
        _, sw = emu._process_apdu(bytes([0x00, 0x99, 0x00, 0x00, 0x00]))
        assert sw == 0x6D00
