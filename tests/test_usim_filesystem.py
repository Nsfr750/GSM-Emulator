"""
Tests for the USIM file system implementation (3GPP TS 31.102).

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

import pytest

from usim_filesystem import (
    USIMFileSystem,
    USIMFile,
    USIMFileID,
    FileType,
    AccessCondition,
)

IMSI = "310260123456789"
ICCID = "8912345678901234567"


@pytest.fixture
def fs() -> USIMFileSystem:
    return USIMFileSystem(IMSI, ICCID)


class TestFileSystemInit:
    def test_standard_files_created(self, fs):
        for fid in (
            USIMFileID.EF_ICCID,
            USIMFileID.EF_IMSI,
            USIMFileID.EF_UST,
            USIMFileID.EF_EST,
            USIMFileID.EF_KEYS,
            USIMFileID.EF_KEYSPS,
            USIMFileID.EF_PLMNSEL,
            USIMFileID.EF_LOCI,
            USIMFileID.EF_PSLOCI,
            USIMFileID.EF_EPSLOCI,
            USIMFileID.EF_EPSNSC,
            USIMFileID.EF_NASCONFIG,
        ):
            assert fid in fs.files, f"missing file {fid!r}"

    def test_initial_state(self, fs):
        assert fs.current_df == USIMFileID.MF
        assert fs.current_ef is None

    def test_imsi_bcd_encoding(self, fs):
        """EF_IMSI = length byte + BCD-encoded IMSI (nibble-swapped)."""
        data = fs.get_file(USIMFileID.EF_IMSI).data
        assert data[0] == len(IMSI)
        # '31' -> 0x13, '02' -> 0x20, '60' -> 0x06, '12' -> 0x21, ...
        assert data[1] == 0x13
        assert data[2] == 0x20
        # 15 digits -> padded with F, total 1 + 8 = 9 bytes
        assert len(data) == 9

    def test_iccid_bcd_encoding(self, fs):
        data = fs.get_file(USIMFileID.EF_ICCID).data
        assert len(data) == 10  # 19 digits + F pad = 10 bytes


class TestSelect:
    def test_select_df(self, fs):
        assert fs.select_file(USIMFileID.DF_USIM)
        assert fs.current_df == USIMFileID.DF_USIM
        assert fs.current_ef is None

    def test_select_ef(self, fs):
        assert fs.select_file(USIMFileID.EF_IMSI)
        assert fs.current_ef == USIMFileID.EF_IMSI

    def test_select_unknown(self, fs):
        assert not fs.select_file(0xFFFF)
        assert fs.current_ef is None


class TestTransparentFile:
    def test_read_full(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        f.data = b"\xde\xad\xbe\xef"
        assert f.read() == b"\xde\xad\xbe\xef"

    def test_read_offset_length(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        f.data = b"\xde\xad\xbe\xef"
        assert f.read(1, 2) == b"\xad\xbe"

    def test_write(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        f.write(1, b"\xaa\xbb")
        assert f.data == b"\x00\xaa\xbb\x00"

    def test_write_overflow(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        with pytest.raises(ValueError):
            f.write(2, b"\xaa\xbb\xcc")

    def test_invalidate_rehabilitate(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        f.invalidate()
        with pytest.raises(ValueError):
            f.read()
        with pytest.raises(ValueError):
            f.write(0, b"\x00")
        f.rehabilitate()
        f.read()


class TestRecordFiles:
    def test_linear_fixed_records(self):
        f = USIMFile(0x6F3C, FileType.LINEAR_FIXED, 0, record_size=10, num_records=5)
        assert len(f.records) == 5
        f.write_record(2, b"\x01\x02\x03")
        assert f.read_record(2) == b"\x01\x02\x03" + bytes(7)

    def test_record_bounds(self):
        f = USIMFile(0x6F3C, FileType.LINEAR_FIXED, 0, record_size=10, num_records=5)
        with pytest.raises(ValueError):
            f.read_record(0)
        with pytest.raises(ValueError):
            f.read_record(6)

    def test_cyclic_pointer_wraps(self):
        f = USIMFile(0x6F00, FileType.CYCLIC, 0, record_size=4, num_records=2)
        f.write_record(1, b"\xaa")
        f.write_record(1, b"\xbb")
        f.write_record(1, b"\xcc")
        # After wrap-around, record 0 holds the last write
        assert f.records[0] == b"\xcc\x00\x00\x00"
        assert f.records[1] == b"\xbb\x00\x00\x00"

    def test_record_on_transparent_fails(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        with pytest.raises(ValueError):
            f.read_record(1)


class TestAccessConditions:
    def test_defaults(self):
        f = USIMFile(0x6F00, FileType.TRANSPARENT, 4)
        assert f.read_access == AccessCondition.ALWAYS
        assert f.write_access == AccessCondition.PIN
        assert f.invalidate_access == AccessCondition.ADM

    def test_never_readable_keys(self, fs):
        """EF_KEYS/EF_KEYSPS must not be readable."""
        assert fs.get_file(USIMFileID.EF_KEYS).read_access == AccessCondition.NEVER
        assert fs.get_file(USIMFileID.EF_KEYSPS).read_access == AccessCondition.NEVER
