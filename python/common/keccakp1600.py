"""
Keccak-p[1600] permutation (pure Python)

The 1600-bit Keccak permutation as used by the TUAK authentication algorithm
(3GPP TS 35.231). Operates on the full 200-byte state.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import List

# Round constants for Keccak-f[1600] (24 rounds)
_ROUND_CONSTANTS: List[int] = [
    0x0000000000000001,
    0x0000000000008082,
    0x800000000000808A,
    0x8000000080008000,
    0x000000000000808B,
    0x0000000080000001,
    0x8000000080008081,
    0x8000000000008009,
    0x000000000000008A,
    0x0000000000000088,
    0x0000000080008009,
    0x000000008000000A,
    0x000000008000808B,
    0x800000000000008B,
    0x8000000000008089,
    0x8000000000008003,
    0x8000000000008002,
    0x8000000000000080,
    0x000000000000800A,
    0x800000008000000A,
    0x8000000080008081,
    0x8000000000008080,
    0x0000000080000001,
    0x8000000080008008,
]

# Rotation offsets r[x][y] (lane index = x + 5*y)
_ROTATION_OFFSETS: List[int] = [
    0,
    1,
    62,
    28,
    27,
    36,
    44,
    6,
    55,
    20,
    3,
    10,
    43,
    25,
    39,
    41,
    45,
    15,
    21,
    8,
    18,
    2,
    61,
    56,
    14,
]

_MASK64 = (1 << 64) - 1


def _rotl64(x: int, n: int) -> int:
    """Rotate a 64-bit integer left by n bits."""
    n %= 64
    return ((x << n) | (x >> (64 - n))) & _MASK64 if n else x


def _keccak_f1600(state: List[int]) -> List[int]:
    """
    Apply the Keccak-f[1600] permutation to 25 64-bit lanes.

    Args:
        state: list of 25 64-bit integers (5x5 lane matrix, index = x + 5*y)

    Returns:
        Permuted state, same layout.
    """
    a = list(state)
    for rnd in range(24):
        # Theta
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rotl64(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] ^= d[x]

        # Rho + Pi: b[y][2x+3y] = rotl(a[x][y], r[x][y])
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rotl64(
                    a[x + 5 * y], _ROTATION_OFFSETS[x + 5 * y]
                )

        # Chi
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] = b[x + 5 * y] ^ (
                    (~b[((x + 1) % 5) + 5 * y]) & b[((x + 2) % 5) + 5 * y]
                )

        # Iota
        a[0] ^= _ROUND_CONSTANTS[rnd]
    return a


def keccakp1600(data_in: bytes) -> bytes:
    """
    Keccak-p[1600] permutation on a 200-byte block.

    Args:
        data_in: exactly 200 bytes (the Keccak state)

    Returns:
        200 bytes of permuted state

    Raises:
        ValueError: if input is not 200 bytes
    """
    if len(data_in) != 200:
        raise ValueError("Keccak-p[1600] input must be exactly 200 bytes")
    lanes = [int.from_bytes(data_in[8 * i : 8 * i + 8], "little") for i in range(25)]
    out = _keccak_f1600(lanes)
    return b"".join(lane.to_bytes(8, "little") for lane in out)
