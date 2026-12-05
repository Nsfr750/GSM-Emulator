"""
TUAK algorithm tests (3GPP TS 35.231/35.232)

Test vectors from 3GPP TS 35.232 Rel.15 (via the CryptoMobile test suite).
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python", "lte"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python", "common"))

from keccakp1600 import keccakp1600
from tuak import TUAK, make_topc


class TestKeccakP1600:
    """Keccak-p[1600] permutation — TS 35.232 test sets."""

    def test_zero_suffix_state(self):
        """Input: 0x80 || 199 zero bytes (testset 2)."""
        inp = bytes([0x80]) + bytes(199)
        exp = b'D\xe0\xe5\x8c\xa9h\x97\\L%\x92\xa1W\xf5?!$Q\x9b\x01\x0b\x89\xe1^0\x1e\xf5\x8fvP\x1d\xb5\x9c\xde\x06\x7f\x1f\xde\t\xc0\xa4\xb5\xc2\x10\xa6\xa1\x9f\x06\xbaL\x8f\x0co\xc8h\xf0\xfc\x80\xa6;%Sy\x1eA\xc8"x\xad\x11^\xfcp\xf7\x1dd\x1f\xf0wJ\xa5\xd5G\xb6\xd9\x91I\x14\x02,QLE\xfc\xec\xa6\x1c\xb6k\x0f\x03\x13\xe3I\x88\xae\r6s~,\x05)\x90\x7f\xe6S\xfcN\x18]\x07\xf3\x96\x1f\x82k\xb8\x801\xaf\x84M\x9e}\x98v\x17\x03c\xfd\xe7g\x86\xc5\x8c\xcb\xcf\\:\x01\xbb\x91L\x1b\x02\x08\xa2|{\xe3\xbb\xbb\xbb\x99v\xe0@1z\xfc*\xfb\xfa\xdc{\xa7\xfc#r5\xc6UQ\xaa19d\x1f\xa8\xdb.d\x83\xf2\x87@\xb3\x1ba'
        assert keccakp1600(inp) == exp

    def test_repeated_byte_state(self):
        """Input: 200 x 0xCD (testset 5)."""
        inp = bytes([0xCD] * 200)
        exp = b'\xc1l\xa0m\xef:\xddE\xb2\x0c\xcf\xd6z\xa8\xf9\x12\x15\xc2\xe8u\x1e\xdd\x02\xa5\x10?a\xbao{\xf3\xbb\xb2Y_A\x1b\xafj\xab\x16S\xf1~\x95\x1e-\xc8\x8d\xfb\xf7hg\x94\nc8`\x82\x18\xf8\xdf\xf1A{\xdb<oE"d\x87\xa9\xa6\x07\x8bej7\xff\x86\x1d\xfay0w\xc0\x88\x03\xa8\xb9b\xdag$\xdd\xc8m\x10\x93\xff\xd0\x05\x88\xa2\x8el\x1b\x80\x1fsTc\xbc\x05X\x1e\xd5\x97\xbd\xbf7\xa4Y)\x7fe\x059\x98\x9e\xfcJz\x9c\x8b"3\xc0 \xde\xa3\x004\xc1\xf2\xc6\xcf^\x0c\xcc\xccSU@\x87\x18\x03\xed= \xb0\xc5\x10\x13\xa3\x02J\xc5k3\xafZ&\x11#=S}\x11\x80N\xf0.\xb5Yx\xff\xd4=\x9a~H\x84Bd\xde\xce\x8f\xa8'
        assert keccakp1600(inp) == exp

    def test_bad_length_rejected(self):
        with pytest.raises(ValueError):
            keccakp1600(bytes(100))


class TestTUAK:
    """TUAK f-functions — TS 35.232 test sets 6.x / 7.x."""

    def test_f1_f1star_k16_mac128(self):
        """Testset 6.4: K=16B, LEN_MAC=128."""
        K = bytes.fromhex("B8DA837A50652D6AC7C97DA14F6ACC61")
        RAND = bytes.fromhex("6887E55425A966BD86C9661A5FA72BE8")
        SQN = bytes.fromhex("0DEA2EE2C5AF")
        AMF = bytes.fromhex("DF1E")
        TOP = bytes.fromhex("0952BE13556C32EBC58195D9DD930493E12A9003669988FFDE5FA1F0FE35CC01")
        t = TUAK(TOP)
        t.len_mac = 128
        topc = make_topc(K, TOP)
        t.set_topc(topc)
        assert (
            topc
            == b"+\xc1n\xb6W\xa6\x8e\x1fDo\x08\xf5|\x0e\xfb\x1dI5'\xa2\xe6R\xce(\x1e\xb6\xca\x0eD\x87v\n"
        )
        assert t.f1(K, RAND, SQN, AMF) == bytes.fromhex("749214087958DD8F58BFCDF869D8AE3F")
        assert t.f1_star(K, RAND, SQN, AMF) == bytes.fromhex("619E865AFE80E382AEE13063F9DFB56D")

    def test_f1_k32_mac64(self):
        """Testset 6.5: K=32B, LEN_MAC=64."""
        K = bytes.fromhex("1574CA56881D05C189C82880F789C9CD4244955F4426AA2B69C29F15770E5AA5")
        RAND = bytes.fromhex("C570AAC68CDE651FB1E3088322498BEF")
        SQN = bytes.fromhex("C89BB71F3A41")
        AMF = bytes.fromhex("297D")
        TOP = bytes.fromhex("E59F6EB10EA406813F4991B0B9E02F181EDF4C7E17B480F66D34DA35EE88C95E")
        t = TUAK(TOP)
        assert t.f1(K, RAND, SQN, AMF) == bytes.fromhex("D7340DAD02B4CB01")
        assert t.f1_star(K, RAND, SQN, AMF) == bytes.fromhex("C6021E2E66ACCB15")

    def test_f2345_k32(self):
        """Testset 7.2: K=32B, LEN_RES=64, LEN_CK=LEN_IK=128."""
        K = bytes(range(0xFF, 0xFF - 32, -1))
        RAND = bytes.fromhex("0123456789ABCDEF0123456789ABCDEF")
        TOP = bytes(range(0x80, 0xA0))
        t = TUAK(TOP)
        t.len_res = 64
        res, ck, ik, ak = t.f2345(K, RAND)
        assert res == bytes.fromhex("E9D749DC4EEA0035")
        assert ck == bytes.fromhex("A4CB6F6529AB17F8337F27BAA8234D47")
        assert ik == bytes.fromhex("2274155CCF4199D5E2ABCBF621907F90")
        assert ak == bytes.fromhex("480A9345CC1E")
        assert t.f5_star(K, RAND) == bytes.fromhex("F84EB338848C")

    def test_f2345_res32(self):
        """Testset 7.1: K=16B, LEN_RES=32."""
        K = bytes([0xAB] * 16)
        RAND = b"B" * 16
        TOP = b"U" * 32
        t = TUAK(TOP)
        t.len_res = 32
        res, ck, ik, ak = t.f2345(K, RAND)
        assert res == bytes.fromhex("657ACD64")
        assert ck == bytes.fromhex("D71A1E5C6CAFFE986A26F783E5C78BE1")
        assert ik == bytes.fromhex("BE849FA2564F869AECEE6F62D4337E72")
        assert ak == bytes.fromhex("719F1E9B9054")
        assert t.f5_star(K, RAND) == bytes.fromhex("E7AF6B3D0E38")

    def test_f2345_ik256(self):
        """Testset 7.3: K=32B, LEN_IK=256."""
        K = bytes(range(0xFF, 0xFF - 32, -1))
        RAND = bytes.fromhex("0123456789ABCDEF0123456789ABCDEF")
        TOP = bytes(range(0x80, 0xA0))
        t = TUAK(TOP)
        t.len_ik = 256
        t.len_res = 64
        res, ck, ik, ak = t.f2345(K, RAND)
        assert res == bytes.fromhex("07021C73E7635C7D")
        assert ck == bytes.fromhex("4D59AC796834EB85D11FA148A5058C3C")
        assert ik == bytes.fromhex(
            "126D47500136FDC5DDFD14F19EBF16749CE4B6435323FBB5715A3A796A6082BD"
        )
        assert ak == bytes.fromhex("1D6622C4E59A")

    def test_invalid_lengths(self):
        t = TUAK(bytes(32))
        with pytest.raises(ValueError):
            t.f1(bytes(8), bytes(16), bytes(6), bytes(2))
        with pytest.raises(ValueError):
            t.f2345(bytes(16), bytes(8))
        with pytest.raises(ValueError):
            t.f5_star(bytes(16), bytes(8))

    def test_top_needs_32_bytes(self):
        with pytest.raises(ValueError):
            TUAK(bytes(16))
