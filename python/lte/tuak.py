"""
TUAK authentication algorithm (3GPP TS 35.231)

Alternative to MILENAGE based on the Keccak-p[1600] permutation.
Implements f1, f1*, f2-f5 (f2345) and f5* plus TOPc derivation.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import Optional, Tuple

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common.keccakp1600 import keccakp1600

ALGONAME = b"TUAK1.0"
_PAD = b"\x1f" + bytes(38) + b"\x80"
_ZEROS_64 = bytes(64)


def make_topc(k: bytes, top: bytes, iterations: int = 1) -> bytes:
    """
    Derive TOPc from the subscriber key K and the operator constant TOP.

    Args:
        k: 16 or 32-byte subscriber key
        top: 32-byte operator variant (TUAK equivalent of MILENAGE OP)
        iterations: number of Keccak-p[1600] iterations (TUAK config, default 1)

    Returns:
        32-byte TOPc value
    """
    instance = b"\x00" if len(k) == 16 else b"\x01"
    inout = (
        top[::-1]
        + instance[::-1]
        + ALGONAME[::-1]
        + bytes(24)
        + k[::-1]
        + (bytes(16) if len(k) == 16 else b"")
        + _PAD
        + _ZEROS_64
    )
    for _ in range(iterations):
        inout = keccakp1600(inout)
    return inout[:32][::-1]


class TUAK:
    """
    TUAK authentication functions (3GPP TS 35.231).

    Operator-configurable output lengths:
    - LEN_MAC: 64, 128 or 256 bits
    - LEN_RES: 32, 64, 128 or 256 bits
    - LEN_CK / LEN_IK: 128 or 256 bits
    K may be 16 or 32 bytes; TOP is always 32 bytes.
    """

    def __init__(
        self,
        top: bytes,
        keccak_iterations: int = 1,
        len_mac: int = 64,
        len_res: int = 64,
        len_ck: int = 128,
        len_ik: int = 128,
    ):
        """
        Args:
            top: 32-byte operator variant configuration parameter
            keccak_iterations: Keccak-p iterations per function (TS 35.231 config)
            len_mac: MAC length in bits (64/128/256)
            len_res: RES length in bits (32/64/128/256)
            len_ck: CK length in bits (128/256)
            len_ik: IK length in bits (128/256)
        """
        if len(top) != 32:
            raise ValueError("TOP must be 32 bytes")
        self.top = top
        self.keccak_iterations = keccak_iterations
        self.len_mac = len_mac
        self.len_res = len_res
        self.len_ck = len_ck
        self.len_ik = len_ik
        self._topc: Optional[bytes] = None

    def set_topc(self, topc: bytes) -> None:
        """Cache a precomputed TOPc to skip redundant Keccak iterations."""
        self._topc = topc

    def _get_topc(self, k: bytes, top: Optional[bytes]) -> bytes:
        if self._topc is not None:
            return self._topc
        return make_topc(k, self.top if top is None else top, self.keccak_iterations)

    def _run(self, k: bytes, topc: bytes, instance: int, body: bytes) -> bytes:
        """Build the INOUT block, run the permutation, return the state."""
        inout = (
            topc[::-1]
            + bytes([instance])
            + ALGONAME[::-1]
            + body
            + k[::-1]
            + (bytes(16) if len(k) == 16 else b"")
            + _PAD
            + _ZEROS_64
        )
        for _ in range(self.keccak_iterations):
            inout = keccakp1600(inout)
        return inout

    def f1(
        self, k: bytes, rand: bytes, sqn: bytes, amf: bytes, top: Optional[bytes] = None
    ) -> bytes:
        """
        MAC-A: network authentication value.

        Args:
            k: 16 or 32-byte key
            rand: 16-byte random challenge
            sqn: 6-byte sequence number
            amf: 2-byte authentication management field

        Returns:
            MAC-A (len_mac bits)
        """
        if len(k) not in (16, 32) or len(rand) != 16 or len(sqn) != 6 or len(amf) != 2:
            raise ValueError("TUAK.f1: invalid argument lengths")
        instance = {64: 0x08, 128: 0x10, 256: 0x20}[self.len_mac]
        off = self.len_mac // 8
        if len(k) == 32:
            instance += 1
        topc = self._get_topc(k, top)
        out = self._run(k, topc, instance, rand[::-1] + amf[::-1] + sqn[::-1])
        return out[:off][::-1]

    def f1_star(
        self, k: bytes, rand: bytes, sqn: bytes, amf: bytes, top: Optional[bytes] = None
    ) -> bytes:
        """
        MAC-S: resynchronization message authentication value.

        Same arguments as f1. Returns MAC-S (len_mac bits).
        """
        if len(k) not in (16, 32) or len(rand) != 16 or len(sqn) != 6 or len(amf) != 2:
            raise ValueError("TUAK.f1*: invalid argument lengths")
        instance = {64: 0x88, 128: 0x90, 256: 0xA0}[self.len_mac]
        off = self.len_mac // 8
        if len(k) == 32:
            instance += 1
        topc = self._get_topc(k, top)
        out = self._run(k, topc, instance, rand[::-1] + amf[::-1] + sqn[::-1])
        return out[:off][::-1]

    def f2345(
        self, k: bytes, rand: bytes, top: Optional[bytes] = None
    ) -> Tuple[bytes, bytes, bytes, bytes]:
        """
        Combined f2/f3/f4/f5: computes RES, CK, IK and AK in one permutation.

        Args:
            k: 16 or 32-byte key
            rand: 16-byte random challenge

        Returns:
            (res, ck, ik, ak) — ak is always 6 bytes
        """
        if len(k) not in (16, 32) or len(rand) != 16:
            raise ValueError("TUAK.f2345: invalid argument lengths")
        instance = {32: 0x40, 64: 0x48, 128: 0x50, 256: 0x60}[self.len_res]
        offres = self.len_res // 8
        if self.len_ck == 256:
            instance += 4
        offck = self.len_ck // 8
        if self.len_ik == 256:
            instance += 2
        offik = self.len_ik // 8
        if len(k) == 32:
            instance += 1
        topc = self._get_topc(k, top)
        out = self._run(k, topc, instance, rand[::-1] + bytes(8))
        return (
            out[:offres][::-1],
            out[32 : 32 + offck][::-1],
            out[64 : 64 + offik][::-1],
            out[96:102][::-1],
        )

    def f5_star(self, k: bytes, rand: bytes, top: Optional[bytes] = None) -> bytes:
        """
        f5*: anonymity key AK* for resynchronization (always 6 bytes).

        Args:
            k: 16 or 32-byte key
            rand: 16-byte random challenge

        Returns:
            6-byte AK*
        """
        if len(k) not in (16, 32) or len(rand) != 16:
            raise ValueError("TUAK.f5*: invalid argument lengths")
        instance = 0xC0 + (1 if len(k) == 32 else 0)
        topc = self._get_topc(k, top)
        out = self._run(k, topc, instance, rand[::-1] + bytes(8))
        return out[96:102][::-1]
