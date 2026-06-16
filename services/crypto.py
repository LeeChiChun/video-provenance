import hashlib
import os
import time

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .interfaces import CryptoServiceInterface


class AESGCMCryptoService(CryptoServiceInterface):
    _NONCE_SIZE = 12

    def compute_short_id(self, data: bytes) -> bytes:
        return hashlib.sha256(data).digest()  # full 32 bytes; callers slice to needed length

    def encrypt(self, data: bytes) -> tuple[bytes, bytes]:
        t0 = time.perf_counter()
        key = os.urandom(32)
        nonce = os.urandom(self._NONCE_SIZE)
        aesgcm = AESGCM(key)
        ciphertext = nonce + aesgcm.encrypt(nonce, data, None)
        elapsed = time.perf_counter() - t0
        mbps = len(data) / 1024 / 1024 / elapsed
        print(f"  [AES] encrypt {len(data)/1024/1024:.2f}MB → {elapsed:.3f}s ({mbps:.1f} MB/s)")
        return ciphertext, key

    def decrypt(self, ciphertext: bytes, key: bytes) -> bytes:
        t0 = time.perf_counter()
        nonce = ciphertext[:self._NONCE_SIZE]
        body = ciphertext[self._NONCE_SIZE:]
        aesgcm = AESGCM(key)
        plaintext = aesgcm.decrypt(nonce, body, None)
        elapsed = time.perf_counter() - t0
        mbps = len(plaintext) / 1024 / 1024 / elapsed
        print(f"  [AES] decrypt {len(plaintext)/1024/1024:.2f}MB → {elapsed:.3f}s ({mbps:.1f} MB/s)")
        return plaintext
