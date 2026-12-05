"""
5G-AKA and EAP-AKA' key derivation (3GPP TS 33.501 Annex A, RFC 5448)

Implements the KDF chain that derives 5G key material from the UMTS AKA
outputs (CK, IK, RES, SQN^AK):

- CK' || IK' = KDF(CK||IK, 0x69 || SN-id || L || SQN^AK || L)   (TS 33.501 A.2)
- XRES*/RES* = KDF(CK||IK, 0x6B || SN-id || L || RAND || L || RES || L) (A.2)
- K_AUSF     = KDF(CK||IK, 0x6A || SN-id || L || SQN^AK || L)   (A.2)
- K_SEAF     = KDF(K_AUSF, 0x6C || SN-id || L)                  (A.4)
- K_AMF      = KDF(K_SEAF, 0x6D || ABBA || L)                   (A.6)

For the card-side 5G AUTHENTICATE (TS 31.102 7.1.2.1) the response is
RES* || CK' || IK' wrapped in the 'DB' tag, where the Serving Network
name arrives in a 'DD' data object in the command data.

Also provides the EAP-AKA' key derivation KDF' (RFC 5448 §7):
CK' || IK' = KDF'(K, "EAP-AKA'" || Identity || NONCE_MT || MAC-input).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import hmac
from hashlib import sha256
from typing import Tuple

# Function Codes (TS 33.501 Annex A)
FC_CK_IK_PRIME = 0x69
FC_K_AUSF = 0x6A
FC_RES_STAR = 0x6B
FC_K_SEAF = 0x6C
FC_K_AMF = 0x6D


def _kdf_s(fc: int, *params: bytes) -> bytes:
    """Build the S input string: FC || P0 || L0 || P1 || L1 || ..."""
    s = bytes([fc])
    for p in params:
        s += p + len(p).to_bytes(2, "big")
    return s


def kdf(key: bytes, fc: int, *params: bytes) -> bytes:
    """
    Generic 3GPP KDF: HMAC-SHA-256(key, S).

    Args:
        key: input key (e.g. CK||IK, K_AUSF, K_SEAF)
        fc: function code (TS 33.501 Annex A)
        params: parameters P0..Pn (lengths are prepended automatically)

    Returns:
        32-byte derived key material
    """
    return hmac.new(key, _kdf_s(fc, *params), sha256).digest()


def derive_ck_ik_prime(
    ck: bytes, ik: bytes, sn_name: bytes, sqn_xor_ak: bytes
) -> Tuple[bytes, bytes]:
    """
    Derive CK' and IK' for 5G-AKA / EAP-AKA' (TS 33.501 Annex A.2).

    S = FC=0x69 || SN-id || L0 || SQN^AK || L1

    Args:
        ck: cipher key from UMTS AKA
        ik: integrity key from UMTS AKA
        sn_name: serving network name (e.g. b"5G:mnc070.mcc311.3gppnetwork.org")
        sqn_xor_ak: the concealed SQN field from AUTN

    Returns:
        (ck_prime, ik_prime) — 16 bytes each
    """
    ck_ik_prime = kdf(ck + ik, FC_CK_IK_PRIME, sn_name, sqn_xor_ak)
    return ck_ik_prime[:16], ck_ik_prime[16:]


def derive_res_star(ck: bytes, ik: bytes, sn_name: bytes, rand: bytes, res: bytes) -> bytes:
    """
    Derive XRES*/RES* (TS 33.501 Annex A.3).

    S = FC=0x6B || SN-id || L0 || RAND || L1 || RES || L2
    XRES* = most significant 16 bytes (128-bit output).
    """
    return kdf(ck + ik, FC_RES_STAR, sn_name, rand, res)[:16]


def derive_k_ausf(ck: bytes, ik: bytes, sn_name: bytes, sqn_xor_ak: bytes) -> bytes:
    """
    Derive K_AUSF (TS 33.501 Annex A.2).

    S = FC=0x6A || SN-id || L0 || SQN^AK || L1
    """
    return kdf(ck + ik, FC_K_AUSF, sn_name, sqn_xor_ak)


def derive_k_seaf(k_ausf: bytes, sn_name: bytes) -> bytes:
    """
    Derive K_SEAF (TS 33.501 Annex A.4).

    S = FC=0x6C || SN-id || L0
    """
    return kdf(k_ausf, FC_K_SEAF, sn_name)


def derive_k_amf(k_seaf: bytes, abba: bytes = b"\x00\x00") -> bytes:
    """
    Derive K_AMF (TS 33.501 Annex A.6).

    S = FC=0x6D || ABBA || L0
    """
    return kdf(k_seaf, FC_K_AMF, abba)


def eap_aka_prime_kdf(
    k: bytes, identity: bytes, k_aut: bytes, nonce_mt: bytes, mac_input: bytes
) -> Tuple[bytes, bytes]:
    """
    EAP-AKA' key derivation KDF' (RFC 5448 §7).

    MK = PRF'(IK'||CK', "EAP-AKA'" || Identity)
    The derivation of IK'||CK' itself (from K and the AT inputs):

    IK'||CK' = KDF(K, "EAP-AKA'" || Identity || K_Aut || NONCE_MT || MAC_input)

    Args:
        k: authentication key K (16 bytes)
        identity: peer identity NAI
        k_aut: K_Aut input from AT_KDF_INPUT (or empty for default)
        nonce_mt: NONCE_MT attribute value
        mac_input: MAC-input data (AT_MAC input)

    Returns:
        (ik_prime, ck_prime) — 16 bytes each
    """
    kdf_input = b"EAP-AKA'" + identity + k_aut + nonce_mt + mac_input
    ik_ck = hmac.new(k, kdf_input, sha256).digest()
    return ik_ck[:16], ik_ck[16:]


def eap_aka_prime_mk(ik_prime: bytes, ck_prime: bytes, identity: bytes) -> bytes:
    """
    Derive the EAP-AKA' Master Key (RFC 5448 §7).

    MK = SHA-256(IK' || CK' || "EAP-AKA'" || Identity)
    (PRF' instantiated with HMAC-SHA-256 uses the combined key)
    """
    mk = hmac.new(ik_prime + ck_prime, b"EAP-AKA'" + identity, sha256).digest()
    return mk
