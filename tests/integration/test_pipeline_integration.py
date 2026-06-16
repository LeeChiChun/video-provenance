"""Integration test: crypto + erasure + secret_sharing roundtrip without IPFS."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import pytest
from services.crypto import AESGCMCryptoService
from services.erasure import ZfecErasureService
from services.secret_sharing import PyShamirSecretSharingService


class TestCryptoErasurePipelineIntegration:
    """Tests the core encrypt → erasure → secret_sharing → reconstruct pipeline."""

    def _make_services(self):
        return (
            AESGCMCryptoService(),
            ZfecErasureService(k=3, n=5),
            PyShamirSecretSharingService(threshold=3, shares=5),
        )

    def test_full_roundtrip_small_data(self):
        crypto, erasure, secret = self._make_services()
        data = b"hello world this is original video bytes simulation"

        ciphertext, key = crypto.encrypt(data)
        data_shards = erasure.encode(ciphertext)
        key_shares = secret.split(key)

        # reconstruct with shards 0,1,2
        recon_ct = erasure.decode([data_shards[0], data_shards[1], data_shards[2], None, None])
        recon_key = secret.combine(key_shares[:3])
        recon_data = crypto.decrypt(recon_ct, recon_key)
        assert recon_data == data

    def test_full_roundtrip_any_3_shards(self):
        crypto, erasure, secret = self._make_services()
        data = b"any three shards should work" * 100

        ciphertext, key = crypto.encrypt(data)
        data_shards = erasure.encode(ciphertext)
        key_shares = secret.split(key)

        # use shards 1,3,4
        sparse = [None, data_shards[1], None, data_shards[3], data_shards[4]]
        recon_ct = erasure.decode(sparse)
        recon_key = secret.combine([key_shares[1], key_shares[3], key_shares[4]])
        assert crypto.decrypt(recon_ct, recon_key) == data

    def test_full_roundtrip_1mb(self):
        crypto, erasure, secret = self._make_services()
        data = bytes(range(256)) * 4096  # 1MB

        ciphertext, key = crypto.encrypt(data)
        data_shards = erasure.encode(ciphertext)
        key_shares = secret.split(key)

        recon_ct = erasure.decode(data_shards)
        recon_key = secret.combine(key_shares)
        assert crypto.decrypt(recon_ct, recon_key) == data

    def test_short_id_is_consistent(self):
        crypto = AESGCMCryptoService()
        data = b"consistent short_id test"
        sid1 = crypto.compute_short_id(data)
        sid2 = crypto.compute_short_id(data)
        assert sid1 == sid2 and len(sid1) == 16
