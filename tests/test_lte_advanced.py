"""
Advanced LTE emulator feature tests:
- SQN sliding window (TS 33.102 Annex C)
- ISIM application (TS 31.103)
- SUCI concealment/de-concealment (TS 33.501 Annex C)
- 5G-AKA derivations (TS 33.501 Annex A)
- OTA/CAT commands (ENVELOPE, FETCH, TERMINAL RESPONSE, TERMINAL PROFILE)
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python", "lte"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python", "common"))

from sqn_window import SqnWindow
from lte_emulator import LTEEmulator
from milenage import milenage, generate_opc
from usim_filesystem import AID_ISIM_PREFIX, AID_USIM_PREFIX, ISIMFileID
from suci import (
    SCHEME_NULL,
    SCHEME_PROFILE_A,
    SCHEME_PROFILE_B,
    generate_hn_keypair,
    suci_conceal,
    suci_deconceal,
)
from tuak import TUAK
from fiveg_aka import (
    derive_ck_ik_prime,
    derive_res_star,
    derive_k_ausf,
    derive_k_seaf,
    derive_k_amf,
    eap_aka_prime_kdf,
    eap_aka_prime_mk,
)

K = bytes.fromhex("465B5CE8B199B49FAA5F0A2EE238A6BC")
OP = bytes.fromhex("CDC202D5123E20F62B6D676AC72CB318")
OPC = generate_opc(OP, K)
RAND = bytes.fromhex("23553CBE9687A89D5EAE4285660AC2A3")
SQN = bytes.fromhex("FF9BB4D0B607")
AMF = bytes.fromhex("B9B9")


def make_emu():
    return LTEEmulator("310260123456789", K, OP)


def build_autn(sqn=SQN, amf=AMF, rand=RAND):
    """Build a valid AUTN and return (autn, sqn_x_ak, res, ck, ik)."""
    mac_a, res, ck, ik, ak = milenage(OPC, K, rand, sqn, amf)
    sqn_x_ak = bytes(a ^ b for a, b in zip(sqn, ak))
    autn = sqn_x_ak + amf + mac_a
    return autn, sqn_x_ak, res, ck, ik


def auth_apdu(autn, rand=RAND, sn_name=None):
    data = rand + bytes([16]) + bytes([16]) + autn
    if sn_name is not None:
        data += bytes([0xDD, len(sn_name)]) + sn_name
    return bytes([0x00, 0x88, 0x00, 0x81, len(data)]) + data


class TestSqnWindow:
    def test_fresh_sequence_accepted(self):
        w = SqnWindow()
        assert w.check(bytes.fromhex("0000000000A0"))  # SEQ=5, IND=0
        assert w.seq_ms[0] == 5

    def test_replay_rejected(self):
        w = SqnWindow()
        sqn = bytes.fromhex("0000000000A0")
        assert w.check(sqn)
        assert not w.check(sqn)

    def test_lower_seq_same_index_rejected(self):
        w = SqnWindow()
        assert w.check(bytes.fromhex("0000000000E0"))  # SEQ=7, IND=0
        assert not w.check(bytes.fromhex("0000000000A0"))  # SEQ=5, IND=0

    def test_out_of_order_index_accepted(self):
        """A lower SEQ in a *different* index slot with SEQ > stored is fresh."""
        w = SqnWindow()
        assert w.check(bytes.fromhex("0000000000E3"))  # SEQ=7, IND=3
        # SEQ=6 in IND=5 slot (stored 0) -> fresh
        assert w.check(bytes.fromhex("0000000000C5"))

    def test_delta_wraparound_protection(self):
        w = SqnWindow(delta=1 << 10)
        assert w.check(bytes.fromhex("0000000000E0"))  # SEQ=7
        huge = ((7 + (1 << 11)) << 5).to_bytes(6, "big")
        assert not w.check(huge)  # jump of 2048 > delta 1024

    def test_sqn_ms_tracks_highest(self):
        w = SqnWindow()
        w.check(bytes.fromhex("0000000000E3"))  # SEQ=7, IND=3
        w.check(bytes.fromhex("0000000000A1"))  # SEQ=5, IND=1
        assert w.sqn_ms == bytes.fromhex("0000000000E3")

    def test_reset(self):
        w = SqnWindow()
        w.check(bytes.fromhex("0000000000E0"))
        w.reset()
        assert w.sqn_ms == bytes(6)
        assert w.check(bytes.fromhex("000000000020"))  # SEQ=1 accepted again


class TestISIM:
    ISIM_AID = AID_ISIM_PREFIX + bytes([0xFF, 0x00, 0x01])

    def test_select_isim_aid(self):
        emu = make_emu()
        apdu = bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID
        resp, sw = emu._process_apdu(apdu)
        assert sw == 0x9000
        assert resp[0] == 0x6F
        assert emu._fs.in_isim

    def test_impi_derived_from_imsi(self):
        emu = make_emu()
        emu._process_apdu(bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID)
        emu._process_apdu(bytes.fromhex("00A4000002") + b"\x6f\x02")  # EF_IMPI
        resp, sw = emu._process_apdu(bytes([0x00, 0xB0, 0x00, 0x00, 0x40]))
        assert sw == 0x9000
        assert resp.startswith(b"310260123456789@ims.mnc260.mcc310.3gppnetwork.org")

    def test_impu_sip_record(self):
        emu = make_emu()
        emu._process_apdu(bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID)
        emu._process_apdu(bytes.fromhex("00A4000002") + b"\x6f\x04")  # EF_IMPU
        resp, sw = emu._process_apdu(bytes.fromhex("00B20104") + bytes([80]))
        assert sw == 0x9000
        assert resp.startswith(b"sip:310260123456789@")

    def test_isim_domain_file(self):
        emu = make_emu()
        emu._process_apdu(bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID)
        emu._process_apdu(bytes.fromhex("00A4000002") + b"\x6f\x03")  # EF_DOMAIN
        resp, sw = emu._process_apdu(bytes([0x00, 0xB0, 0x00, 0x00, 0x30]))
        assert sw == 0x9000
        assert resp.startswith(b"ims.mnc260.mcc310.3gppnetwork.org")

    def test_usim_ef_not_selectable_in_isim(self):
        """USIM EFs must not be reachable while the ISIM app is selected."""
        emu = make_emu()
        emu._process_apdu(bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID)
        _, sw = emu._process_apdu(bytes.fromhex("00A4000002") + b"\x6f\x31")
        assert sw == 0x6A82  # EF_HPLMN not in ISIM

    def test_back_to_usim(self):
        emu = make_emu()
        emu._process_apdu(bytes([0x00, 0xA4, 0x04, 0x00, len(self.ISIM_AID)]) + self.ISIM_AID)
        _, sw = emu._process_apdu(bytes.fromhex("00A4000002") + b"\x3f\x00")
        assert sw == 0x9000
        _, sw = emu._process_apdu(bytes.fromhex("00A4000002") + b"\x6f\x07")
        assert sw == 0x9000  # EF_IMSI reachable again


class TestSuci:
    def test_profile_a_roundtrip(self):
        priv, pub = generate_hn_keypair(SCHEME_PROFILE_A)
        msin = bytes.fromhex("0123456789")
        suci = suci_conceal(msin, "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_A)
        out = suci_deconceal(suci, priv)
        assert out is not None
        assert out[1] == msin
        # SUPI type + HN id present
        assert suci[0] == 0
        assert suci[1:4] == bytes.fromhex("132006")

    def test_profile_b_roundtrip(self):
        priv, pub = generate_hn_keypair(SCHEME_PROFILE_B)
        msin = bytes.fromhex("0123456789")
        suci = suci_conceal(msin, "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_B)
        out = suci_deconceal(suci, priv)
        assert out is not None and out[1] == msin

    def test_null_scheme(self):
        msin = bytes.fromhex("0123456789")
        suci = suci_conceal(msin, "310", "260", b"\x00", b"", 0, SCHEME_NULL)
        out = suci_deconceal(suci, b"")
        assert out is not None and out[1] == msin

    def test_tampered_mac_rejected(self):
        priv, pub = generate_hn_keypair(SCHEME_PROFILE_A)
        suci = bytearray(suci_conceal(bytes(10), "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_A))
        suci[-1] ^= 0xFF
        assert suci_deconceal(bytes(suci), priv) is None

    def test_wrong_key_rejected(self):
        _, pub = generate_hn_keypair(SCHEME_PROFILE_A)
        wrong_priv, _ = generate_hn_keypair(SCHEME_PROFILE_A)
        suci = suci_conceal(bytes(10), "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_A)
        assert suci_deconceal(suci, wrong_priv) is None

    def test_ephemeral_keys_differ(self):
        priv, pub = generate_hn_keypair(SCHEME_PROFILE_A)
        msin = bytes(10)
        s1 = suci_conceal(msin, "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_A)
        s2 = suci_conceal(msin, "310", "260", b"\x00", pub, 1, SCHEME_PROFILE_A)
        assert s1 != s2  # fresh ephemeral key per concealment


class TestFiveGAka:
    SN_NAME = b"5G:mnc260.mcc310.3gppnetwork.org"

    def test_5g_authenticate_returns_star_values(self):
        """With a 'DD' SN-name object the response is RES*||CK'||IK'."""
        emu = make_emu()
        autn, sqn_x_ak, res, ck, ik = build_autn()
        resp, sw = emu._process_apdu(auth_apdu(autn, sn_name=self.SN_NAME))
        assert sw == 0x9000
        assert resp[0] == 0xDB

        # Independently derive expected values
        exp_ck_p, exp_ik_p = derive_ck_ik_prime(ck, ik, self.SN_NAME, sqn_x_ak)
        exp_res_star = derive_res_star(ck, ik, self.SN_NAME, RAND, res)
        assert exp_res_star in resp
        assert exp_ck_p in resp
        assert exp_ik_p in resp
        # RES* differs from plain RES
        assert exp_res_star != res
        # CK' differs from CK
        assert exp_ck_p != ck

    def test_without_sn_name_returns_plain_aka(self):
        emu = make_emu()
        autn, _, res, ck, ik = build_autn()
        resp, sw = emu._process_apdu(auth_apdu(autn))
        assert sw == 0x9000
        assert res in resp and ck in resp and ik in resp

    def test_kdf_chain(self):
        """K_AUSF -> K_SEAF -> K_AMF chain produces deterministic outputs."""
        _, _, res, ck, ik = build_autn()
        sqn_x_ak = bytes.fromhex("5D9A82C96A39")
        k_ausf = derive_k_ausf(ck, ik, self.SN_NAME, sqn_x_ak)
        k_seaf = derive_k_seaf(k_ausf, self.SN_NAME)
        k_amf = derive_k_amf(k_seaf)
        assert len(k_ausf) == len(k_seaf) == len(k_amf) == 32
        # Deterministic
        assert derive_k_ausf(ck, ik, self.SN_NAME, sqn_x_ak) == k_ausf
        # Different SN name -> different keys
        other = derive_k_ausf(ck, ik, b"5G:mnc999.mcc999.3gppnetwork.org", sqn_x_ak)
        assert other != k_ausf

    def test_eap_aka_prime(self):
        ik_p, ck_p = eap_aka_prime_kdf(
            K, b"0@wlan.mnc260.mcc310.3gppnetwork.org", b"", b"\x00" * 16, b""
        )
        assert len(ik_p) == len(ck_p) == 16
        mk = eap_aka_prime_mk(ik_p, ck_p, b"0@wlan.mnc260.mcc310.3gppnetwork.org")
        assert len(mk) == 32


class TestTuakIntegration:
    """TUAK selected via the 'top' parameter drives the APDU AKA flow."""

    TOP = bytes.fromhex("0952BE13556C32EBC58195D9DD930493E12A9003669988FFDE5FA1F0FE35CC01")

    def test_tuak_auth_flow(self):
        emu = LTEEmulator("310260123456789", K, OP, top=self.TOP)
        t = TUAK(self.TOP)
        sqn = bytes.fromhex("0000000000A0")
        amf = bytes.fromhex("B9B9")
        mac_a = t.f1(K, RAND, sqn, amf)
        res, ck, ik, ak = t.f2345(K, RAND)
        sqn_x_ak = bytes(a ^ b for a, b in zip(sqn, ak))
        autn = sqn_x_ak + amf + mac_a
        resp, sw = emu._process_apdu(auth_apdu(autn))
        assert sw == 0x9000
        assert resp[0] == 0xDB
        assert res in resp and ck in resp and ik in resp

    def test_tuak_wrong_mac_rejected(self):
        emu = LTEEmulator("310260123456789", K, OP, top=self.TOP)
        autn, _, _, _, _ = build_autn()  # MILENAGE AUTN won't match TUAK MAC
        _, sw = emu._process_apdu(auth_apdu(autn))
        assert sw == 0x9862


class TestOta:
    def test_terminal_profile(self):
        emu = make_emu()
        apdu = bytes([0x80, 0x10, 0x00, 0x00, 0x04]) + bytes.fromhex("FFFFFFFF")
        _, sw = emu._process_apdu(apdu)
        assert sw == 0x9000
        assert emu._terminal_profile == bytes.fromhex("FFFFFFFF")

    def test_envelope_sms_pp_no_proactive(self):
        emu = make_emu()
        # 'D1' SMS-PP download envelope
        env = bytes([0xD1, 0x0A]) + bytes(10)
        _, sw = emu._process_apdu(bytes([0x00, 0xC2, 0x00, 0x00, len(env)]) + env)
        assert sw == 0x9000
        assert emu._last_envelope == env

    def test_fetch_terminal_response_cycle(self):
        emu = make_emu()
        # Queue a proactive command (e.g. DISPLAY TEXT)
        proactive = bytes.fromhex("D0158103012100820281028D0A0448656C6C6F")
        emu.queue_proactive_command(proactive)
        # Envelope reports 91xx
        env = bytes([0xD1, 0x02]) + bytes(2)
        _, sw = emu._process_apdu(bytes([0x00, 0xC2, 0x00, 0x00, len(env)]) + env)
        assert sw == 0x9100 | len(proactive)
        # FETCH returns the command
        resp, sw = emu._process_apdu(bytes([0x80, 0x12, 0x00, 0x00, len(proactive)]))
        assert sw == 0x9000 and resp == proactive
        # TERMINAL RESPONSE clears it
        _, sw = emu._process_apdu(bytes([0x80, 0x14, 0x00, 0x00, 0x04]) + bytes(4))
        assert sw == 0x9000
        # Next envelope -> 9000 (nothing pending)
        _, sw = emu._process_apdu(bytes([0x00, 0xC2, 0x00, 0x00, len(env)]) + env)
        assert sw == 0x9000

    def test_fetch_without_pending(self):
        emu = make_emu()
        _, sw = emu._process_apdu(bytes([0x80, 0x12, 0x00, 0x00, 0x10]))
        assert sw == 0x6985

    def test_get_challenge(self):
        emu = make_emu()
        resp, sw = emu._process_apdu(bytes([0x00, 0x84, 0x00, 0x00, 0x08]))
        assert sw == 0x9000 and len(resp) == 8
