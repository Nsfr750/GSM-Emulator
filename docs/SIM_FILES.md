# GSM SIM File Layout

© Copyright 2024-2026 Nsfr750 - All rights reserved.

Files emulated by `python/gsm/gsm_emulator.py` (GSM 11.11).

## Directory structure

```text
MF 3F00
├── EF_ICCID  2FE2  (transparent, 10 B)
├── DF_TELECOM 7F10
│   ├── EF_ADN    6F3A  (linear fixed, 10 × 28 B)   Abbreviated dialling numbers
│   ├── EF_FDN    6F3B  (linear fixed,  5 × 28 B)   Fixed dialling numbers
│   ├── EF_SMS    6F3C  (linear fixed, 10 × 176 B)  Short messages
│   ├── EF_CCP    6F3D  (linear fixed,  5 × 14 B)   Capability config params
│   ├── EF_MSISDN 6F40  (linear fixed,  2 × 28 B)   Own phone number
│   ├── EF_SMSP   6F42  (linear fixed,  2 × 28 B)   SMS parameters
│   ├── EF_SMSS   6F43  (linear fixed,  1 × 12 B)   SMS status
│   └── EF_EXT1   6F4A  (linear fixed,  5 × 13 B)   Extension 1
└── DF_GSM 7F20
    ├── EF_LP      6F05  (1 B)   Language preference
    ├── EF_IMSI    6F07  (9 B)   IMSI (len byte + BCD)
    ├── EF_Kc      6F20  (9 B)   Ciphering key + seq nr (updated by RUN GSM ALGORITHM)
    ├── EF_PLMNsel 6F30  (24 B)  PLMN selector
    ├── EF_HPLMN   6F31  (1 B)   HPLMN search period
    ├── EF_ACMmax  6F37  (3 B)   ACM maximum value
    ├── EF_SST     6F38  (4 B)   SIM service table
    ├── EF_ACM     6F39  (3 B)   Accumulated call meter
    ├── EF_GID1    6F3E  (20 B)  Group identifier level 1
    ├── EF_GID2    6F3F  (20 B)  Group identifier level 2
    ├── EF_PUCT    6F41  (5 B)   Price per unit and currency table
    ├── EF_CBMI    6F45  (4 B)   Cell broadcast message IDs
    ├── EF_SPN     6F46  (17 B)  Service provider name
    ├── EF_BCCH    6F74  (16 B)  Broadcast control channels
    ├── EF_ACC     6F78  (2 B)   Access control class
    ├── EF_FPLMN   6F7B  (12 B)  Forbidden PLMNs
    ├── EF_LOCI    6F7E  (11 B)  Location information
    ├── EF_AD      6FAD  (3 B)   Administrative data
    └── EF_PHASE   6FAE  (1 B)   Phase identification
```

## Supported APDUs

| INS | Command | Notes |
| --- | --- | --- |
| `A4` | SELECT | MF, DF_GSM and any EF by FID |
| `B0` | READ BINARY | transparent EFs |
| `B2` | READ RECORD | record EFs, mode 04 (absolute) |
| `D6` | UPDATE BINARY | transparent EFs |
| `DC` | UPDATE RECORD | record EFs, mode 04 (absolute) |
| `88` | INTERNAL AUTHENTICATE | COMP128 A3/A8, returns `9F0C` |
| `C0` | GET RESPONSE | returns `SRES \|\| Kc` (12 bytes) |

## Authentication flow

1. `INTERNAL AUTHENTICATE` with a 16-byte RAND → `9F0C` (response available)
2. `GET RESPONSE` → `SRES(4) || Kc(8)`; Kc is also stored in `EF_Kc`
   together with ciphering-key sequence number `01`.

## Status words

`9000` OK · `6700` wrong length · `6982` security status · `6A81` function
not supported · `6A82` file not found · `6A83` record not found ·
`6D00` unknown INS · `6E00` unknown CLA · `9804` authentication failed ·
`9F0C` 12 bytes of response data available
