"""
LTE/UMTS USIM File System Implementation

This module implements the USIM (Universal Subscriber Identity Module) file system
as defined in 3GPP TS 31.102 for LTE/4G networks.

USIM extends the GSM SIM with additional features:
- Enhanced security with MILENAGE authentication
- Larger file system with more services
- Support for USIM applications
- Enhanced phonebook and messaging
- Support for multiple PDP contexts
- IPv4/IPv6 configuration

© Copyright 2024-2026 Nsfr750 - All rights reserved.
"""

from typing import Dict, Optional, List, Tuple
from enum import IntEnum


class USIMFileID(IntEnum):
    """USIM file identifiers (3GPP TS 31.102)."""

    # Master File
    MF = 0x3F00

    # Dedicated Files (DF)
    DF_TELECOM = 0x7F10
    DF_USIM = 0x7F50
    DF_GSM_ACCESS = 0x7F40
    DF_WLAN = 0x7F43
    DF_HNB = 0x7F44
    DF_SoLSA = 0x7F45
    DF_ProSe = 0x7F46
    DF_ACDC = 0x7F47
    DF_5GS = 0x7F48
    DF_SNPN = 0x7F49

    # EF under DF_USIM
    EF_LI = 0x6F05
    EF_AD = 0x6FAD
    EF_IMSI = 0x6F07
    EF_KEYS = 0x6F08
    EF_KEYSPS = 0x6F09
    EF_PLMNSEL = 0x6F30
    EF_HPLMN = 0x6F31
    EF_ACMMAX = 0x6F37
    EF_UST = 0x6F38
    EF_EST = 0x6F56
    EF_ACC = 0x6F78
    EF_LOCI = 0x6F7E
    EF_PSLOCI = 0x6F73
    EF_ICI = 0x6F80
    EF_OCI = 0x6F81
    EF_ICT = 0x6F82
    EF_OCT = 0x6F83
    EF_ADN = 0x6F3A
    EF_FDN = 0x6F3B
    EF_SMS = 0x6F3C
    EF_SMSP = 0x6F42
    EF_SMSS = 0x6F43
    EF_CBMI = 0x6F45
    EF_CBMID = 0x6F48
    EF_SMSR = 0x6F47
    EF_EXT1 = 0x6F4A
    EF_EXT2 = 0x6F4B
    EF_ECCP = 0x6F4C
    EF_EXT3 = 0x6F4D
    EF_EXT5 = 0x6F4E
    EF_CBMIR = 0x6F50
    EF_BDNO = 0x6F52
    EF_CCP2 = 0x6F4F
    EF_APPLABL = 0x6F51
    EF_HIDDENKEY = 0x6FC3
    EF_PLMNWACT = 0x6F60
    EF_OPLMNWACT = 0x6F61
    EF_HPLMNWACT = 0x6F62
    EF_CPBCCH = 0x6F63
    EF_INVSCAN = 0x6F64
    EF_RPLMNACT = 0x6F65
    EF_PNN = 0x6FC5
    EF_OPL = 0x6FC6
    EF_MBDN = 0x6FC7
    EF_EXT6 = 0x6FC8
    EF_MBI = 0x6FC9
    EF_MWIS = 0x6FCA
    EF_CFIS = 0x6FCB
    EF_EXT7 = 0x6FCC
    EF_SPDI = 0x6FCD
    EF_MMSN = 0x6FCE
    EF_EXT8 = 0x6FCF
    EF_MMSICP = 0x6FD0
    EF_MMSUP = 0x6FD1
    EF_MMSUCP = 0x6FD2
    EF_NIA = 0x6FD3
    EF_GBABP = 0x6FD4
    EF_MSK = 0x6FD5
    EF_MUK = 0x6FD6
    EF_GBANL = 0x6FD7
    EF_EHPLMN = 0x6FD9
    EF_EHPLMNPI = 0x6FDA
    EF_LRPLMNSI = 0x6FDB
    EF_NAFKCA = 0x6FDC
    EF_SPNI = 0x6FDD
    EF_PNNI = 0x6FDE
    EF_NCP_IP = 0x6FE2
    EF_EPSLOCI = 0x6FE3
    EF_EPSNSC = 0x6FE4
    EF_UFC = 0x6FE6
    EF_UICCIARI = 0x6FE7
    EF_NASCONFIG = 0x6FE8
    EF_PWC = 0x6FEC
    EF_OMA_BCAST = 0x6FED
    EF_OMA_BA = 0x6FEE
    EF_OMA_BPA = 0x6FEF
    EF_OMA_DF = 0x6FF0
    EF_OMA_DF_SEC = 0x6FF1
    EF_OMA_BCACT = 0x6FF2
    EF_OMA_PF = 0x6FF3
    EF_SPS = 0x6FF4
    EF_PCSCF = 0x6FF5
    EF_HPLMNDA = 0x6FF8
    EF_ECRL = 0x6FF9
    EF_EARPDN = 0x6FFB
    EF_IFOM = 0x6FFC
    EF_IMS_CONFIG_DATA = 0x6FFD
    EF_TV_CONFIG = 0x6FFE
    EF_3GPP2_CDMA = 0x6FF7
    EF_TIA_CDMA = 0x6FF6

    # EF under DF_TELECOM
    EF_ICCID = 0x2FE2
    EF_ELP = 0x2F05


class ISIMFileID(IntEnum):
    """ISIM file identifiers (3GPP TS 31.103)."""

    ADF_ISIM = 0x7FFF

    # EF under ADF_ISIM
    EF_IMPI = 0x6F02  # IMS private user identity
    EF_DOMAIN = 0x6F03  # Home network domain name
    EF_IMPU = 0x6F04  # IMS public user identities
    EF_AD = 0x6FAD  # Administrative data
    EF_ARR = 0x6F06  # Access rule reference
    EF_IST = 0x6F07  # ISIM service table
    EF_PCSCF = 0x6F09  # P-CSCF address
    EF_GBAP = 0x6FD5  # GBA parameters
    EF_GBANL = 0x6FD7  # GBA NAF list
    EF_NAFKCA = 0x6FDD  # NAF key centre address
    EF_SMS = 0x6F3C  # Short messages
    EF_SMSP = 0x6F42  # SMS parameters
    EF_SMSS = 0x6F43  # SMS status
    EF_SMSR = 0x6F47  # SMS status reports
    EF_UICCIARI = 0x6FE7  # UICC IARI
    EF_PSISMSC = 0x6FE5  # Public service identity of the SM-SC
    EF_ISIM_OMA = 0x6FF0  # OMA provisioning


# Well-known application identifiers (3GPP TS 31.101 / TS 31.103)
AID_USIM_PREFIX = bytes([0xA0, 0x00, 0x00, 0x00, 0x87, 0x10, 0x02])
AID_ISIM_PREFIX = bytes([0xA0, 0x00, 0x00, 0x00, 0x87, 0x10, 0x04])


class FileType(IntEnum):
    """File types in USIM."""

    TRANSPARENT = 0  # Binary file
    LINEAR_FIXED = 1  # Linear fixed record file
    CYCLIC = 2  # Cyclic record file
    BER_TLV = 4  # BER-TLV structure file


class AccessCondition(IntEnum):
    """Access conditions for USIM files."""

    ALWAYS = 0
    PIN = 1
    PIN2 = 2
    ADM = 4
    NEVER = 15


class USIMFile:
    """Represents a USIM file."""

    def __init__(
        self,
        fid: int,
        file_type: FileType,
        size: int,
        read_access: AccessCondition = AccessCondition.ALWAYS,
        write_access: AccessCondition = AccessCondition.PIN,
        update_access: AccessCondition = AccessCondition.PIN,
        invalidate_access: AccessCondition = AccessCondition.ADM,
        rehabiliate_access: AccessCondition = AccessCondition.ADM,
        record_size: int = 0,
        num_records: int = 0,
    ):
        self.fid = fid
        self.file_type = file_type
        self.size = size
        self.read_access = read_access
        self.write_access = write_access
        self.update_access = update_access
        self.invalidate_access = invalidate_access
        self.rehabiliate_access = rehabiliate_access
        self.record_size = record_size
        self.num_records = num_records
        self.data: bytes = bytes(size)
        self.invalidated = False
        self.records: List[bytes] = []

        if file_type == FileType.LINEAR_FIXED:
            self.records = [bytes(record_size) for _ in range(num_records)]
        elif file_type == FileType.CYCLIC:
            self.records = [bytes(record_size) for _ in range(num_records)]
            self.cyclic_pointer = 0

    def read(self, offset: int = 0, length: Optional[int] = None) -> bytes:
        """Read data from file."""
        if self.invalidated:
            raise ValueError("File is invalidated")

        if self.file_type == FileType.TRANSPARENT:
            if length is None:
                length = self.size - offset
            return self.data[offset : offset + length]

        elif self.file_type == FileType.BER_TLV:
            return self.data[offset:] if length is None else self.data[offset : offset + length]

        return b""

    def read_record(self, record_num: int) -> bytes:
        """Read a specific record."""
        if self.invalidated:
            raise ValueError("File is invalidated")

        if self.file_type not in (FileType.LINEAR_FIXED, FileType.CYCLIC):
            raise ValueError("Not a record-based file")

        if record_num < 1 or record_num > len(self.records):
            raise ValueError("Invalid record number")

        return self.records[record_num - 1]

    def write(self, offset: int, data: bytes) -> None:
        """Write data to file."""
        if self.invalidated:
            raise ValueError("File is invalidated")

        if self.file_type == FileType.TRANSPARENT:
            if offset + len(data) > self.size:
                raise ValueError("Data exceeds file size")
            self.data = self.data[:offset] + data + self.data[offset + len(data) :]

    def write_record(self, record_num: int, data: bytes) -> None:
        """Write to a specific record."""
        if self.invalidated:
            raise ValueError("File is invalidated")

        if self.file_type == FileType.LINEAR_FIXED:
            if record_num < 1 or record_num > len(self.records):
                raise ValueError("Invalid record number")
            if len(data) > self.record_size:
                raise ValueError("Data exceeds record size")
            self.records[record_num - 1] = data.ljust(self.record_size, b"\x00")

        elif self.file_type == FileType.CYCLIC:
            if len(data) > self.record_size:
                raise ValueError("Data exceeds record size")
            self.records[self.cyclic_pointer] = data.ljust(self.record_size, b"\x00")
            self.cyclic_pointer = (self.cyclic_pointer + 1) % len(self.records)

    def invalidate(self) -> None:
        """Invalidate the file."""
        self.invalidated = True

    def rehabilitate(self) -> None:
        """Rehabilitate the file."""
        self.invalidated = False


class USIMFileSystem:
    """USIM file system manager."""

    def __init__(self, imsi: str, iccid: str):
        """
        Initialize USIM file system.

        Args:
            imsi: International Mobile Subscriber Identity
            iccid: Integrated Circuit Card Identifier
        """
        self.files: Dict[int, USIMFile] = {}
        self.isim_files: Dict[int, USIMFile] = {}
        self.current_df = USIMFileID.MF
        self.current_ef: Optional[int] = None
        self.selected_aid: Optional[bytes] = None
        self.in_isim = False

        # Initialize standard files
        self._init_files(imsi, iccid)
        self._init_isim_files(imsi)

    def _init_files(self, imsi: str, iccid: str) -> None:
        """Initialize standard USIM files."""
        # EF_ICCID
        iccid_file = USIMFile(
            USIMFileID.EF_ICCID,
            FileType.TRANSPARENT,
            10,
            read_access=AccessCondition.ALWAYS,
            write_access=AccessCondition.ADM,
        )
        iccid_file.data = self._iccid_to_bcd(iccid)
        self.files[USIMFileID.EF_ICCID] = iccid_file

        # EF_IMSI
        imsi_file = USIMFile(
            USIMFileID.EF_IMSI,
            FileType.TRANSPARENT,
            9,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        imsi_file.data = self._imsi_to_bcd(imsi)
        self.files[USIMFileID.EF_IMSI] = imsi_file

        # EF_UST (USIM Service Table) - minimal
        ust_file = USIMFile(
            USIMFileID.EF_UST,
            FileType.TRANSPARENT,
            11,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        # Enable basic services
        ust_file.data = bytes(
            [
                0xFF,
                0xFF,
                0xFF,
                0xFF,  # Services 1-32
                0xFF,
                0xFF,
                0xFF,
                0xFF,  # Services 33-64
                0xFF,
                0xFF,
                0xFF,  # Services 65-88
            ]
        )
        self.files[USIMFileID.EF_UST] = ust_file

        # EF_EST (Enabled Services Table)
        est_file = USIMFile(
            USIMFileID.EF_EST,
            FileType.TRANSPARENT,
            2,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN2,
        )
        est_file.data = bytes([0x00, 0x00])
        self.files[USIMFileID.EF_EST] = est_file

        # EF_KEYS (Ciphering and Integrity Keys)
        keys_file = USIMFile(
            USIMFileID.EF_KEYS,
            FileType.TRANSPARENT,
            33,
            read_access=AccessCondition.NEVER,
            write_access=AccessCondition.NEVER,
        )
        keys_file.data = bytes(33)
        self.files[USIMFileID.EF_KEYS] = keys_file

        # EF_KEYSPS (Ciphering and Integrity Keys for Packet Switched)
        keysps_file = USIMFile(
            USIMFileID.EF_KEYSPS,
            FileType.TRANSPARENT,
            33,
            read_access=AccessCondition.NEVER,
            write_access=AccessCondition.NEVER,
        )
        keysps_file.data = bytes(33)
        self.files[USIMFileID.EF_KEYSPS] = keysps_file

        # EF_PLMNSEL (PLMN Selector)
        plmnsel_file = USIMFile(
            USIMFileID.EF_PLMNSEL,
            FileType.TRANSPARENT,
            80,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        plmnsel_file.data = bytes(80)
        self.files[USIMFileID.EF_PLMNSEL] = plmnsel_file

        # EF_LOCI (Location Information)
        loci_file = USIMFile(
            USIMFileID.EF_LOCI,
            FileType.TRANSPARENT,
            11,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        loci_file.data = bytes([0xFF] * 11)
        self.files[USIMFileID.EF_LOCI] = loci_file

        # EF_PSLOCI (PS Location Information)
        psloci_file = USIMFile(
            USIMFileID.EF_PSLOCI,
            FileType.TRANSPARENT,
            14,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        psloci_file.data = bytes([0xFF] * 14)
        self.files[USIMFileID.EF_PSLOCI] = psloci_file

        # EF_EPSLOCI (EPS Location Information)
        epsloci_file = USIMFile(
            USIMFileID.EF_EPSLOCI,
            FileType.TRANSPARENT,
            18,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        epsloci_file.data = bytes([0xFF] * 18)
        self.files[USIMFileID.EF_EPSLOCI] = epsloci_file

        # EF_EPSNSC (EPS NAS Security Context)
        epsnsc_file = USIMFile(
            USIMFileID.EF_EPSNSC,
            FileType.TRANSPARENT,
            54,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        epsnsc_file.data = bytes([0xFF] * 54)
        self.files[USIMFileID.EF_EPSNSC] = epsnsc_file

        # EF_NASCONFIG (NAS Configuration)
        nasconfig_file = USIMFile(
            USIMFileID.EF_NASCONFIG,
            FileType.TRANSPARENT,
            16,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        nasconfig_file.data = bytes([0x00] * 16)
        self.files[USIMFileID.EF_NASCONFIG] = nasconfig_file

    def _init_isim_files(self, imsi: str) -> None:
        """Initialize ISIM application files (3GPP TS 31.103)."""
        # Derive IMS identities from the IMSI:
        # IMPI = imsi@ims.mnc<MNC>.mcc<MCC>.3gppnetwork.org
        mcc, mnc = imsi[:3], imsi[3:6].lstrip("0")
        domain = f"ims.mnc{mnc}.mcc{mcc}.3gppnetwork.org".encode()
        impi = f"{imsi}@".encode() + domain
        impu = b"sip:" + impi

        impi_f = USIMFile(
            ISIMFileID.EF_IMPI,
            FileType.TRANSPARENT,
            max(64, len(impi)),
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        impi_f.data = impi + bytes(impi_f.size - len(impi))
        self.isim_files[ISIMFileID.EF_IMPI] = impi_f

        domain_f = USIMFile(
            ISIMFileID.EF_DOMAIN,
            FileType.TRANSPARENT,
            max(48, len(domain)),
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        domain_f.data = domain + bytes(domain_f.size - len(domain))
        self.isim_files[ISIMFileID.EF_DOMAIN] = domain_f

        impu_f = USIMFile(
            ISIMFileID.EF_IMPU,
            FileType.LINEAR_FIXED,
            size=max(80, len(impu)) * 2,
            record_size=max(80, len(impu)),
            num_records=2,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        impu_f.records[0] = impu.ljust(impu_f.record_size, b"\x00")
        self.isim_files[ISIMFileID.EF_IMPU] = impu_f

        ist_f = USIMFile(
            ISIMFileID.EF_IST,
            FileType.TRANSPARENT,
            4,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        ist_f.data = bytes([0xFF, 0xFF, 0xFF, 0xFF])  # all ISIM services available
        self.isim_files[ISIMFileID.EF_IST] = ist_f

        pcscf_f = USIMFile(
            ISIMFileID.EF_PCSCF,
            FileType.TRANSPARENT,
            48,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        self.isim_files[ISIMFileID.EF_PCSCF] = pcscf_f

        ad_f = USIMFile(
            ISIMFileID.EF_AD,
            FileType.TRANSPARENT,
            4,
            read_access=AccessCondition.ADM,
            write_access=AccessCondition.ADM,
        )
        self.isim_files[ISIMFileID.EF_AD] = ad_f

        gbap_f = USIMFile(
            ISIMFileID.EF_GBAP,
            FileType.TRANSPARENT,
            8,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN,
        )
        gbap_f.data = bytes.fromhex("036FB031") + bytes(4)  # tag 03 (u-TM), 1 B-TID slot
        self.isim_files[ISIMFileID.EF_GBAP] = gbap_f

        gbanl_f = USIMFile(
            ISIMFileID.EF_GBANL,
            FileType.LINEAR_FIXED,
            size=64 * 4,
            record_size=64,
            num_records=4,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        self.isim_files[ISIMFileID.EF_GBANL] = gbanl_f

        nafkca_f = USIMFile(
            ISIMFileID.EF_NAFKCA,
            FileType.TRANSPARENT,
            64,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        self.isim_files[ISIMFileID.EF_NAFKCA] = nafkca_f

        smsc_f = USIMFile(
            ISIMFileID.EF_PSISMSC,
            FileType.TRANSPARENT,
            48,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.PIN2,
        )
        self.isim_files[ISIMFileID.EF_PSISMSC] = smsc_f

        iari_f = USIMFile(
            ISIMFileID.EF_UICCIARI,
            FileType.LINEAR_FIXED,
            size=64 * 2,
            record_size=64,
            num_records=2,
            read_access=AccessCondition.PIN,
            write_access=AccessCondition.ADM,
        )
        self.isim_files[ISIMFileID.EF_UICCIARI] = iari_f

    def select_aid(self, aid: bytes) -> bool:
        """
        Select an application by AID.

        Switches the file context between the USIM ADF and the ISIM ADF.
        Returns True if the AID is a known USIM or ISIM application.
        """
        if aid[: len(AID_USIM_PREFIX)] == AID_USIM_PREFIX:
            self.selected_aid = aid
            self.in_isim = False
            self.current_df = USIMFileID.DF_USIM
            self.current_ef = None
            return True
        if aid[: len(AID_ISIM_PREFIX)] == AID_ISIM_PREFIX:
            self.selected_aid = aid
            self.in_isim = True
            self.current_df = ISIMFileID.ADF_ISIM
            self.current_ef = None
            return True
        return False

    def _iccid_to_bcd(self, iccid: str) -> bytes:
        """Convert ICCID to BCD format."""
        iccid = iccid.replace(" ", "").replace("0x", "").strip()
        if len(iccid) % 2:
            iccid += "F"
        bcd = bytearray()
        for i in range(0, len(iccid), 2):
            high = int(iccid[i], 16)
            low = int(iccid[i + 1], 16)
            bcd.append((low << 4) | high)
        return bytes(bcd)

    def _imsi_to_bcd(self, imsi: str) -> bytes:
        """Convert IMSI to BCD format with length byte."""
        imsi = imsi.replace(" ", "").replace("0x", "").strip()
        length = len(imsi)
        if length % 2:
            imsi += "F"
        bcd = bytearray([length])
        for i in range(0, len(imsi), 2):
            high = int(imsi[i], 16)
            low = int(imsi[i + 1], 16)
            bcd.append((low << 4) | high)
        return bytes(bcd)

    def select_file(self, fid: int) -> bool:
        """Select a file by FID."""
        # ISIM ADF context: only ISIM files are addressable
        if self.in_isim:
            if fid == ISIMFileID.ADF_ISIM or fid == USIMFileID.MF:
                self.in_isim = fid != USIMFileID.MF
                self.current_df = fid
                self.current_ef = None
                return True
            if fid in self.isim_files:
                self.current_ef = fid
                return True
            return False

        if fid in (
            USIMFileID.MF,
            USIMFileID.DF_USIM,
            USIMFileID.DF_TELECOM,
            USIMFileID.DF_GSM_ACCESS,
        ):
            self.current_df = fid
            self.current_ef = None
            return True

        if fid in self.files:
            self.current_ef = fid
            return True

        return False

    def get_file(self, fid: int) -> Optional[USIMFile]:
        """Get a file by FID (from the currently selected application)."""
        if self.in_isim:
            return self.isim_files.get(fid)
        return self.files.get(fid)

    def get_current_ef(self) -> Optional[USIMFile]:
        """Get currently selected EF."""
        if self.current_ef is None:
            return None
        if self.in_isim:
            return self.isim_files.get(self.current_ef)
        return self.files.get(self.current_ef)


if __name__ == "__main__":
    # Test USIM file system
    fs = USIMFileSystem(imsi="310260123456789", iccid="8912345678901234567")

    print("USIM File System initialized")
    print(f"IMSI: 310260123456789")
    print(f"ICCID: 8912345678901234567")
    print(f"\nFiles created: {len(fs.files)}")

    # Test file access
    imsi_file = fs.get_file(USIMFileID.EF_IMSI)
    if imsi_file:
        print(f"\nEF_IMSI size: {imsi_file.size} bytes")
        print(f"EF_IMSI data: {imsi_file.data.hex().upper()}")

    iccid_file = fs.get_file(USIMFileID.EF_ICCID)
    if iccid_file:
        print(f"\nEF_ICCID size: {iccid_file.size} bytes")
        print(f"EF_ICCID data: {iccid_file.data.hex().upper()}")
