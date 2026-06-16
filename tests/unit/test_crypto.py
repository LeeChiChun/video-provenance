import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from services.crypto import AESGCMCryptoService


class TestAESGCMCryptoService:
    def setup_method(self):
        self.svc = AESGCMCryptoService()

    # --- compute_short_id ---
    def test_short_id_length(self):
        result = self.svc.compute_short_id(b"hello")
        assert len(result) == 16

    def test_short_id_deterministic(self):
        assert self.svc.compute_short_id(b"abc") == self.svc.compute_short_id(b"abc")

    def test_short_id_different_input(self):
        assert self.svc.compute_short_id(b"abc") != self.svc.compute_short_id(b"xyz")

    def test_short_id_empty_input(self):
        result = self.svc.compute_short_id(b"")
        assert len(result) == 16

    # --- encrypt/decrypt roundtrip ---
    def test_encrypt_returns_tuple(self):
        ct, key = self.svc.encrypt(b"test data")
        assert isinstance(ct, bytes) and isinstance(key, bytes)

    def test_key_length_32_bytes(self):
        _, key = self.svc.encrypt(b"test")
        assert len(key) == 32

    def test_decrypt_roundtrip_small(self):
        data = b"hello world"
        ct, key = self.svc.encrypt(data)
        assert self.svc.decrypt(ct, key) == data

    def test_decrypt_roundtrip_large(self):
        data = b"x" * 10 * 1024 * 1024  # 10MB
        ct, key = self.svc.encrypt(data)
        assert self.svc.decrypt(ct, key) == data

    def test_different_encryptions_different_ciphertext(self):
        data = b"same data"
        ct1, _ = self.svc.encrypt(data)
        ct2, _ = self.svc.encrypt(data)
        assert ct1 != ct2  # different nonce each time

    def test_wrong_key_raises(self):
        ct, key = self.svc.encrypt(b"secret")
        bad_key = bytes([k ^ 0xFF for k in key])
        with pytest.raises(Exception):
            self.svc.decrypt(ct, bad_key)
