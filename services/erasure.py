import struct
import time

import zfec

from .interfaces import ErasureServiceInterface


class ZfecErasureService(ErasureServiceInterface):
    def __init__(self, k: int, n: int) -> None:
        self._k = k
        self._n = n

    def encode(self, data: bytes) -> list[bytes]:
        t0 = time.perf_counter()
        # embed original_len as 10-byte header BEFORE erasure so any k shards can recover it
        original_len = len(data)
        pad_len = (self._k - (original_len + 10) % self._k) % self._k
        framed = struct.pack(">QH", original_len, pad_len) + data + b"\x00" * pad_len

        encoder = zfec.Encoder(self._k, self._n)
        chunk_size = len(framed) // self._k
        chunks = [framed[i * chunk_size:(i + 1) * chunk_size] for i in range(self._k)]
        shards = encoder.encode(chunks)

        elapsed = time.perf_counter() - t0
        mbps = len(data) / 1024 / 1024 / max(elapsed, 1e-9)
        print(f"  [zfec] encode {len(data)/1024/1024:.2f}MB → {elapsed:.3f}s ({mbps:.1f} MB/s)")
        return [bytes(s) for s in shards]

    def decode(self, shards: list[bytes | None]) -> bytes:
        t0 = time.perf_counter()
        present = [(i, s) for i, s in enumerate(shards) if s is not None]
        if len(present) < self._k:
            raise ValueError(f"Need at least {self._k} shards, got {len(present)}")

        decoder = zfec.Decoder(self._k, self._n)
        indices = [i for i, _ in present[:self._k]]
        shard_data = [s for _, s in present[:self._k]]
        recovered = decoder.decode(shard_data, indices)
        framed = b"".join(recovered)

        original_len, pad_len = struct.unpack(">QH", framed[:10])
        plaintext = framed[10:10 + original_len]

        elapsed = time.perf_counter() - t0
        mbps = len(plaintext) / 1024 / 1024 / max(elapsed, 1e-9)
        print(f"  [zfec] decode {len(plaintext)/1024/1024:.2f}MB → {elapsed:.3f}s ({mbps:.1f} MB/s)")
        return plaintext
