"""
SQN sliding-window freshness check (3GPP TS 33.102 Annex C)

Implements the full array-based sequence number verification described in
TS 33.102 Annex C.2: the USIM keeps an array of the highest accepted SEQ
component per index IND (5 LSBs of SQN), rejects arbitrary jumps larger
than delta (wrap-around protection) and optionally enforces an age limit.

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import List, Tuple


class SqnWindow:
    """
    Sliding-window sequence number check per TS 33.102 Annex C.2.

    SQN (48 bits) is split as SEQ (43 bits) || IND (5 bits). An array of 32
    entries tracks the highest SEQ accepted for each index. A received SQN
    is fresh iff:
      - SEQ - SEQ_MS <= delta   (wrap-around protection, C.2.1)
      - SEQ_MS - SEQ < L        (optional age limit, C.2.2)
      - SEQ > SEQ_MS[i]         (freshness, i = IND component)
    """

    ARRAY_SIZE = 32
    IND_MASK = 0x1F

    def __init__(self, delta: int = 1 << 28, age_limit: int = 0):
        """
        Args:
            delta: maximum allowed forward jump (TS 33.102 C.3.2 suggests 2^28)
            age_limit: optional max allowed backward distance L (0 = disabled)
        """
        self.delta = delta
        self.age_limit = age_limit
        self.seq_ms: List[int] = [0] * self.ARRAY_SIZE
        self._initialized = False

    def _split(self, sqn: bytes) -> Tuple[int, int]:
        """Split a 6-byte SQN into (SEQ, IND) components."""
        val = int.from_bytes(sqn, "big")
        return val >> 5, val & self.IND_MASK

    @property
    def sqn_ms(self) -> bytes:
        """Highest accepted SQN in the array (SQN_MS = SEQ_MS || IND_MS)."""
        if not self._initialized:
            return bytes(6)
        best_seq, best_ind = 0, 0
        for ind, seq in enumerate(self.seq_ms):
            if seq > best_seq or (seq == best_seq and ind >= best_ind):
                best_seq, best_ind = seq, ind
        return ((best_seq << 5) | best_ind).to_bytes(6, "big")

    def check(self, sqn: bytes) -> bool:
        """
        Verify SQN freshness and update the window on success.

        Args:
            sqn: 6-byte sequence number recovered from AUTN

        Returns:
            True if the sequence number is fresh and was accepted
        """
        seq, ind = self._split(sqn)

        if not self._initialized:
            # First SQN ever accepted (mirrors the original simple behaviour)
            self.seq_ms[ind] = seq
            self._initialized = True
            return True

        seq_ms_max = max(self.seq_ms)

        # Wrap-around protection: reject jumps forward larger than delta
        if seq > seq_ms_max and seq - seq_ms_max > self.delta:
            return False

        # Optional age limit: reject SQNs too far in the past
        if self.age_limit and seq_ms_max - seq >= self.age_limit and seq <= seq_ms_max:
            return False

        # Freshness: SEQ must exceed the stored value for this index
        if seq <= self.seq_ms[ind]:
            return False

        self.seq_ms[ind] = seq
        return True

    def reset(self) -> None:
        """Reset the window to its initial (all-zero) state."""
        self.seq_ms = [0] * self.ARRAY_SIZE
        self._initialized = False
