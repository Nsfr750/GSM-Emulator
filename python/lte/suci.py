"""
SUCI concealment / de-concealment (3GPP TS 33.501, clause 6.12.2 & Annex C)

ECIES-based protection of the subscriber identity (SUPI -> SUCI):
- Profile A: Curve25519 / X25519
- Profile B: NIST secp256r1 (P-256)
with ANSI-X9.63-KDF (SHA-256), AES-128-CTR encryption and HMAC-SHA-256.

The USIM computes the SUCI for the ME (EF_SUCI_Calc_Info holds the home
network public key). The matching de-concealment routine is provided for
testing and for a mock home-network endpoint.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import hashlib
import hmac as hmac_mod
import os
from typing import Optional, Tuple

from Crypto.Cipher import AES
from cryptography.hazmat.primitives.asymmetric import ec, x25519
from cryptography.hazmat.primitives import serialization

# Protection scheme identifiers (TS 33.501, Table C.3.2-1)
SCHEME_NULL = 0x0
SCHEME_PROFILE_A = 0x1
SCHEME_PROFILE_B = 0x2

# SUPI types (TS 33.501, Table C.3.2-1 / TS 23.003)
SUPI_TYPE_IMSI = 0
SUPI_TYPE_NAI = 1
SUPI_TYPE_GLI = 2
SUPI_TYPE_GCI = 3

_SCHEMES = (SCHEME_NULL, SCHEME_PROFILE_A, SCHEME_PROFILE_B)


def _x963_kdf(shared_key: bytes, shared_info: bytes, length: int = 64) -> bytes:
    """
    ANSI-X9.63 Key Derivation Function with SHA-256.

    KDF(Z) = SHA256(Z || 0x00000001 || SharedInfo) ||
             SHA256(Z || 0x00000002 || SharedInfo) || ...

    Args:
        shared_key: ECDH shared secret
        shared_info: context data (the ephemeral public key encoding)
        length: required output length in bytes
    """
    out = bytearray()
    counter = 1
    while len(out) < length:
        h = hashlib.sha256()
        h.update(shared_key)
        h.update(counter.to_bytes(4, "big"))
        h.update(shared_info)
        out += h.digest()
        counter += 1
    return bytes(out[:length])


def _ecies_encrypt(plain: bytes, hn_pub_bytes: bytes, profile: int) -> Tuple[bytes, bytes, bytes]:
    """
    ECIES encryption for a SUCI scheme output.

    Args:
        plain: MSIN to conceal
        hn_pub_bytes: home network public key (32B X25519 or compressed P-256)
        profile: SCHEME_PROFILE_A or SCHEME_PROFILE_B

    Returns:
        (ephemeral_pubkey, ciphertext, mac64) — the ECIES scheme output
    """
    if profile == SCHEME_PROFILE_A:
        eph_priv = x25519.X25519PrivateKey.generate()
        eph_pub_bytes = eph_priv.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw
        )
        hn_pub = x25519.X25519PublicKey.from_public_bytes(hn_pub_bytes)
        z = eph_priv.exchange(hn_pub)
    elif profile == SCHEME_PROFILE_B:
        eph_priv = ec.generate_private_key(ec.SECP256R1())
        eph_pub_bytes = eph_priv.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
        )
        hn_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), hn_pub_bytes)
        z = eph_priv.exchange(ec.ECDH(), hn_pub)
    else:
        raise ValueError(f"unsupported protection scheme {profile}")

    sk = _x963_kdf(z, eph_pub_bytes)
    aes_key, aes_nonce, aes_cnt, mac_key = (
        sk[:16],
        sk[16:24],
        int.from_bytes(sk[24:32], "big"),
        sk[32:64],
    )
    cipher = AES.new(aes_key, AES.MODE_CTR, nonce=aes_nonce, initial_value=aes_cnt)
    ciphertext = cipher.encrypt(plain)
    mac = hmac_mod.new(mac_key, ciphertext, hashlib.sha256).digest()[:8]
    return eph_pub_bytes, ciphertext, mac


def _ecies_decrypt(
    eph_pub_bytes: bytes, ciphertext: bytes, mac: bytes, hn_priv_bytes: bytes, profile: int
) -> Optional[bytes]:
    """
    ECIES decryption for a SUCI scheme output.

    Returns:
        The de-concealed MSIN, or None if the MAC verification failed.
    """
    if profile == SCHEME_PROFILE_A:
        hn_priv = x25519.X25519PrivateKey.from_private_bytes(hn_priv_bytes)
        eph_pub = x25519.X25519PublicKey.from_public_bytes(eph_pub_bytes)
        z = hn_priv.exchange(eph_pub)
    elif profile == SCHEME_PROFILE_B:
        hn_priv = ec.derive_private_key(int.from_bytes(hn_priv_bytes, "big"), ec.SECP256R1())
        eph_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), eph_pub_bytes)
        z = hn_priv.exchange(ec.ECDH(), eph_pub)
    else:
        raise ValueError(f"unsupported protection scheme {profile}")

    sk = _x963_kdf(z, eph_pub_bytes)
    aes_key, aes_nonce, aes_cnt, mac_key = (
        sk[:16],
        sk[16:24],
        int.from_bytes(sk[24:32], "big"),
        sk[32:64],
    )
    mac_check = hmac_mod.new(mac_key, ciphertext, hashlib.sha256).digest()[:8]
    if not hmac_mod.compare_digest(mac_check, mac):
        return None
    cipher = AES.new(aes_key, AES.MODE_CTR, nonce=aes_nonce, initial_value=aes_cnt)
    return cipher.decrypt(ciphertext)


def generate_hn_keypair(profile: int = SCHEME_PROFILE_A) -> Tuple[bytes, bytes]:
    """
    Generate a home-network keypair for a protection profile.

    Returns:
        (private_key_bytes, public_key_bytes)
    """
    if profile == SCHEME_PROFILE_A:
        priv = x25519.X25519PrivateKey.generate()
        return (
            priv.private_bytes(
                serialization.Encoding.Raw,
                serialization.PrivateFormat.Raw,
                serialization.NoEncryption(),
            ),
            priv.public_key().public_bytes(
                serialization.Encoding.Raw, serialization.PublicFormat.Raw
            ),
        )
    if profile == SCHEME_PROFILE_B:
        priv = ec.generate_private_key(ec.SECP256R1())
        return (
            priv.private_numbers().private_value.to_bytes(32, "big"),
            priv.public_key().public_bytes(
                serialization.Encoding.X962, serialization.PublicFormat.CompressedPoint
            ),
        )
    raise ValueError(f"unsupported protection scheme {profile}")


def suci_conceal(
    msin: bytes,
    mcc: str,
    mnc: str,
    routing_indicator: bytes,
    hn_pub_key: bytes,
    hn_key_id: int,
    profile: int = SCHEME_PROFILE_A,
) -> bytes:
    """
    Build a SUCI for an IMSI-type SUPI (TS 33.501 Table C.3.2-1).

    Layout: SUPI type | HN identifier (MCC||MNC BCD) | Routing indicator |
            Protection scheme ID | HN public key ID | Scheme output

    For the null scheme the MSIN is transmitted in clear.
    """
    hn_id = _plmn_to_bcd(mcc, mnc)
    header = bytes([SUPI_TYPE_IMSI]) + hn_id + routing_indicator + bytes([profile, hn_key_id])
    if profile == SCHEME_NULL:
        return header + msin
    eph_pub, ciphertext, mac = _ecies_encrypt(msin, hn_pub_key, profile)
    return header + eph_pub + ciphertext + mac


def suci_deconceal(suci: bytes, hn_priv_key: bytes) -> Optional[Tuple[bytes, bytes]]:
    """
    De-conceal a SUCI using the home network private key.

    Args:
        suci: full SUCI byte string
        hn_priv_key: HN private key matching the embedded key ID

    Returns:
        (hn_identifier_bcd, msin) or None on MAC failure / unsupported scheme
    """
    if len(suci) < 6:
        return None
    supi_type = suci[0]
    if supi_type != SUPI_TYPE_IMSI:
        return None
    hn_id = suci[1:4]
    routing_len = suci[4]
    pos = 5 + routing_len
    profile, _key_id = suci[pos], suci[pos + 1]
    scheme_out = suci[pos + 2 :]

    if profile == SCHEME_NULL:
        return hn_id, scheme_out
    if profile == SCHEME_PROFILE_A:
        eph_len = 32
    elif profile == SCHEME_PROFILE_B:
        eph_len = 33
    else:
        return None
    eph_pub = scheme_out[:eph_len]
    ciphertext = scheme_out[eph_len:-8]
    mac = scheme_out[-8:]
    msin = _ecies_decrypt(eph_pub, ciphertext, mac, hn_priv_key, profile)
    if msin is None:
        return None
    return hn_id, msin


def _plmn_to_bcd(mcc: str, mnc: str) -> bytes:
    """Encode MCC+MNC as a 3-byte home network identifier (TS 24.501)."""
    if len(mnc) == 2:
        mnc3 = "F" + mnc
    else:
        mnc3 = mnc
    digits = mcc + mnc3
    return bytes((int(digits[i + 1], 16) << 4) | int(digits[i], 16) for i in (0, 2, 4))


def new_ephemeral_keypair(profile: int) -> Tuple[bytes, bytes]:
    """Generate an ephemeral keypair — helper for tests."""
    return generate_hn_keypair(profile)


def random_msin(length: int = 10) -> bytes:
    """Generate a random MSIN — helper for tests."""
    return os.urandom(length)
