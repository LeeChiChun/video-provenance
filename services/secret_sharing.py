import time

import pyshamir

from .interfaces import SecretSharingServiceInterface


class PyShamirSecretSharingService(SecretSharingServiceInterface):
    def __init__(self, threshold: int, shares: int) -> None:
        self._threshold = threshold
        self._shares = shares

    def split(self, secret: bytes) -> list[bytes]:
        t0 = time.perf_counter()
        parts = pyshamir.split(secret, self._shares, self._threshold)
        elapsed = (time.perf_counter() - t0) * 1000
        print(f"  [shamir] split {len(secret)} bytes → {elapsed:.2f}ms")
        return [bytes(p) for p in parts]

    def combine(self, shares: list[bytes]) -> bytes:
        t0 = time.perf_counter()
        parts = [bytearray(s) for s in shares]
        secret = pyshamir.combine(parts)
        elapsed = (time.perf_counter() - t0) * 1000
        print(f"  [shamir] combine {len(shares)} shares → {elapsed:.2f}ms")
        return bytes(secret)
