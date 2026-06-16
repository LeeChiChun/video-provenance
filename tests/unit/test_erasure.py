import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from services.erasure import ZfecErasureService


class TestZfecErasureService:
    def setup_method(self):
        self.svc = ZfecErasureService(k=3, n=5)

    def test_encode_returns_n_shards(self):
        shards = self.svc.encode(b"hello world this is test data for erasure coding")
        assert len(shards) == 5

    def test_decode_all_shards(self):
        data = b"test data payload here"
        shards = self.svc.encode(data)
        assert self.svc.decode(shards) == data

    def test_decode_with_k_shards_only(self):
        data = b"minimum shards reconstruction test"
        shards = self.svc.encode(data)
        sparse = [shards[0], shards[1], shards[2], None, None]
        assert self.svc.decode(sparse) == data

    def test_decode_missing_first_shard(self):
        data = b"missing first shard test here"
        shards = self.svc.encode(data)
        sparse = [None, shards[1], shards[2], shards[3], None]
        assert self.svc.decode(sparse) == data

    def test_decode_insufficient_shards_raises(self):
        shards = self.svc.encode(b"not enough shards")
        sparse = [shards[0], None, None, None, shards[4]]
        with pytest.raises((ValueError, Exception)):
            self.svc.decode(sparse)

    def test_large_data_roundtrip(self):
        data = bytes(range(256)) * 4096  # 1MB
        shards = self.svc.encode(data)
        assert self.svc.decode(shards) == data

    def test_single_byte_data(self):
        data = b"x"
        shards = self.svc.encode(data)
        assert self.svc.decode(shards) == data
