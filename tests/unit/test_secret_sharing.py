import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from services.secret_sharing import PyShamirSecretSharingService


class TestPyShamirSecretSharingService:
    def setup_method(self):
        self.svc = PyShamirSecretSharingService(threshold=3, shares=5)

    def test_split_returns_n_shares(self):
        key = bytes(range(32))
        shares = self.svc.split(key)
        assert len(shares) == 5

    def test_combine_all_shares(self):
        key = bytes(range(32))
        shares = self.svc.split(key)
        assert self.svc.combine(shares) == key

    def test_combine_threshold_shares(self):
        key = bytes(range(32))
        shares = self.svc.split(key)
        assert self.svc.combine(shares[:3]) == key

    def test_combine_any_3_shares(self):
        key = bytes(range(32))
        shares = self.svc.split(key)
        assert self.svc.combine([shares[0], shares[2], shares[4]]) == key

    def test_combine_insufficient_gives_wrong_result(self):
        # pyshamir does not raise on < threshold; it returns incorrect data
        key = bytes(range(32))
        shares = self.svc.split(key)
        bad_result = self.svc.combine(shares[:2])
        assert bad_result != key

    def test_different_keys_different_shares(self):
        key1 = bytes(32)
        key2 = bytes([1] * 32)
        shares1 = self.svc.split(key1)
        shares2 = self.svc.split(key2)
        assert shares1[0] != shares2[0]
