"""
MILENAGE Authentication Algorithm for LTE/UMTS/USIM

This module implements the MILENAGE algorithm used for 3G/4G authentication.
MILENAGE is based on AES-128 and is the example algorithm set standardized
by 3GPP for UMTS/LTE networks.

Algorithm structure (3GPP TS 35.206):
- f1:  Network authentication function (produces MAC-A)
- f1*: Re-synchronization message authentication function (produces MAC-S)
- f2:  User authentication function (produces RES)
- f3:  Cipher key derivation function (produces CK)
- f4:  Integrity key derivation function (produces IK)
- f5:  Anonymity key derivation function (produces AK)
- f5*: Re-synchronization anonymity key derivation function (produces AK*)

Construction:
    OPc  = OP XOR E_K(OP)
    TEMP = E_K(RAND XOR OPc)
    IN1  = SQN || AMF || SQN || AMF
    OUT1 = E_K( rot(IN1 XOR OPc, r1) XOR c1 XOR TEMP ) XOR OPc
    OUTi = E_K( rot(TEMP XOR OPc, ri) XOR ci ) XOR OPc        (i = 2..5)

with r = (64, 0, 32, 64, 96) and c = (0, 1, 2, 4, 8) as the last byte
of each 128-bit constant.

    MAC-A = OUT1[0..63]    MAC-S = OUT1[64..127]
    RES   = OUT2[64..127]  AK    = OUT2[0..47]
    CK    = OUT3           IK    = OUT4          AK* = OUT5[0..47]

Reference: 3GPP TS 35.206 (algorithm), TS 35.207 (implementors' test data),
           TS 35.208 (design conformance test data)

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import Tuple

from Crypto.Cipher import AES


# MILENAGE constants (3GPP TS 35.206 section 4)
_C1 = bytes(16)
_C2 = bytes(15) + b"\x01"
_C3 = bytes(15) + b"\x02"
_C4 = bytes(15) + b"\x04"
_C5 = bytes(15) + b"\x08"

_R1 = 0x40
_R2 = 0x00
_R3 = 0x20
_R4 = 0x40
_R5 = 0x60


def milenage(
    opc: bytes, k: bytes, rand: bytes, sqn: bytes, amf: bytes
) -> Tuple[bytes, bytes, bytes, bytes, bytes]:
    """
    MILENAGE authentication algorithm (f1, f2, f3, f4, f5).

    Args:
        opc: 16-byte OPc (operator variant algorithm configuration field)
        k: 16-byte subscriber key
        rand: 16-byte random challenge
        sqn: 6-byte sequence number
        amf: 2-byte authentication management field

    Returns:
        Tuple of (mac_a, res, ck, ik, ak):
        - mac_a: 8-byte network authentication code (f1)
        - res: 8-byte user response (f2)
        - ck: 16-byte cipher key (f3)
        - ik: 16-byte integrity key (f4)
        - ak: 6-byte anonymity key (f5)
    """
    if len(k) != 16:
        raise ValueError("K must be 16 bytes")
    if len(opc) != 16:
        raise ValueError("OPc must be 16 bytes")
    if len(rand) != 16:
        raise ValueError("RAND must be 16 bytes")
    if len(sqn) != 6:
        raise ValueError("SQN must be 6 bytes")
    if len(amf) != 2:
        raise ValueError("AMF must be 2 bytes")

    cipher = AES.new(k, AES.MODE_ECB)

    # TEMP = E_K(RAND XOR OPc)
    temp = cipher.encrypt(_xor_bytes(rand, opc))
    temp_op = _xor_bytes(temp, opc)

    # f1: OUT1 = E_K( rot(IN1 XOR OPc, r1) XOR c1 XOR TEMP ) XOR OPc
    in1 = sqn + amf + sqn + amf
    out1 = _xor_bytes(
        cipher.encrypt(_xor_bytes(_xor_bytes(_rotate(_xor_bytes(in1, opc), _R1), _C1), temp)),
        opc,
    )
    mac_a = out1[:8]

    # f2/f5: OUT2 = E_K( rot(TEMP XOR OPc, r2) XOR c2 ) XOR OPc
    out2 = _xor_bytes(
        cipher.encrypt(_xor_bytes(_rotate(temp_op, _R2), _C2)),
        opc,
    )
    res = out2[8:]
    ak = out2[:6]

    # f3: OUT3 = E_K( rot(TEMP XOR OPc, r3) XOR c3 ) XOR OPc
    ck = _xor_bytes(
        cipher.encrypt(_xor_bytes(_rotate(temp_op, _R3), _C3)),
        opc,
    )

    # f4: OUT4 = E_K( rot(TEMP XOR OPc, r4) XOR c4 ) XOR OPc
    ik = _xor_bytes(
        cipher.encrypt(_xor_bytes(_rotate(temp_op, _R4), _C4)),
        opc,
    )

    return mac_a, res, ck, ik, ak


def milenage_f1_star(opc: bytes, k: bytes, rand: bytes, sqn: bytes, amf: bytes) -> bytes:
    """
    MILENAGE f1* for re-synchronization.

    Args:
        opc: 16-byte OPc
        k: 16-byte subscriber key
        rand: 16-byte random challenge
        sqn: 6-byte sequence number
        amf: 2-byte authentication management field (usually 0x0000 for re-sync)

    Returns:
        mac_s: 8-byte re-synchronization authentication code
    """
    if len(k) != 16 or len(opc) != 16 or len(rand) != 16:
        raise ValueError("K, OPc and RAND must be 16 bytes")
    if len(sqn) != 6:
        raise ValueError("SQN must be 6 bytes")
    if len(amf) != 2:
        raise ValueError("AMF must be 2 bytes")

    cipher = AES.new(k, AES.MODE_ECB)
    temp = cipher.encrypt(_xor_bytes(rand, opc))

    # f1* shares the OUT1 computation; MAC-S is the second half
    in1 = sqn + amf + sqn + amf
    out1 = _xor_bytes(
        cipher.encrypt(_xor_bytes(_xor_bytes(_rotate(_xor_bytes(in1, opc), _R1), _C1), temp)),
        opc,
    )
    return out1[8:16]


def milenage_f5_star(opc: bytes, k: bytes, rand: bytes) -> bytes:
    """
    MILENAGE f5* for re-synchronization anonymity key.

    Args:
        opc: 16-byte OPc
        k: 16-byte subscriber key
        rand: 16-byte random challenge

    Returns:
        ak_star: 6-byte anonymity key for re-synchronization
    """
    if len(k) != 16 or len(opc) != 16 or len(rand) != 16:
        raise ValueError("K, OPc and RAND must be 16 bytes")

    cipher = AES.new(k, AES.MODE_ECB)
    temp_op = _xor_bytes(cipher.encrypt(_xor_bytes(rand, opc)), opc)

    # f5*: OUT5 = E_K( rot(TEMP XOR OPc, r5) XOR c5 ) XOR OPc
    out5 = _xor_bytes(
        cipher.encrypt(_xor_bytes(_rotate(temp_op, _R5), _C5)),
        opc,
    )
    return out5[:6]


def generate_opc(op: bytes, k: bytes) -> bytes:
    """
    Generate OPc from OP and K.
    OPc = OP XOR E_K(OP)

    Args:
        op: 16-byte operator code
        k: 16-byte subscriber key

    Returns:
        16-byte OPc
    """
    if len(op) != 16:
        raise ValueError("OP must be 16 bytes")
    if len(k) != 16:
        raise ValueError("K must be 16 bytes")

    return _xor_bytes(AES.new(k, AES.MODE_ECB).encrypt(op), op)


def _aes_encrypt(key: bytes, data: bytes) -> bytes:
    """AES-128 encryption (single block)."""
    cipher = AES.new(key, AES.MODE_ECB)
    return cipher.encrypt(data)


def _xor_bytes(a: bytes, b: bytes) -> bytes:
    """XOR two byte sequences."""
    return bytes(x ^ y for x, y in zip(a, b))


def _rotate(data: bytes, bits: int) -> bytes:
    """Rotate data left by specified bits (must be byte-aligned)."""
    bytes_to_rotate = (bits // 8) % len(data)
    return data[bytes_to_rotate:] + data[:bytes_to_rotate]


def bytes_to_hex(data: bytes) -> str:
    """Convert bytes to hex string."""
    return data.hex().upper()


def hex_to_bytes(hex_str: str) -> bytes:
    """Convert hex string to bytes."""
    hex_str = hex_str.replace(" ", "").replace("0x", "").replace("0X", "")
    return bytes.fromhex(hex_str)


if __name__ == "__main__":
    # Test vectors from 3GPP TS 35.208, Test Set 1
    k = hex_to_bytes("465B5CE8B199B49FAA5F0A2EE238A6BC")
    op = hex_to_bytes("CDC202D5123E20F62B6D676AC72CB318")
    rand = hex_to_bytes("23553CBE9637A89D218AE64DAE47BF35")
    sqn = hex_to_bytes("FF9BB4D0B607")
    amf = hex_to_bytes("B9B9")

    # Generate OPc
    opc = generate_opc(op, k)
    print(f"OPc:   {bytes_to_hex(opc)}")
    print(f"       (expect CD63CB71954A9F4E48A5994E37A02BAF)")

    # Run MILENAGE f1-f5
    mac_a, res, ck, ik, ak = milenage(opc, k, rand, sqn, amf)

    print(f"\nMILENAGE Results (3GPP TS 35.208, Test Set 1):")
    print(f"MAC-A: {bytes_to_hex(mac_a)}  (expect 4A9FFAC354DFAFB3)")
    print(f"RES:   {bytes_to_hex(res)}  (expect A54211D5E3BA50BF)")
    print(f"CK:    {bytes_to_hex(ck)}  (expect B40BA9A3C58B2A05BBF0D987B21BF8CB)")
    print(f"IK:    {bytes_to_hex(ik)}  (expect F769BCD751044604127672711C6D3441)")
    print(f"AK:    {bytes_to_hex(ak)}    (expect AA689C648370)")

    # Re-synchronization functions (f1* shares the OUT1 computation)
    mac_s = milenage_f1_star(opc, k, rand, sqn, amf)
    ak_star = milenage_f5_star(opc, k, rand)
    print(f"\nMAC-S: {bytes_to_hex(mac_s)}  (expect 01CFAF9EC4E871E9)")
    print(f"AK*:   {bytes_to_hex(ak_star)}    (expect 451E8BECA43B)")
