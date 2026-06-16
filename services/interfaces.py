from abc import ABC, abstractmethod
from pathlib import Path


class WatermarkServiceInterface(ABC):
    @abstractmethod
    def embed(self, video_path: Path, payload: bytes) -> Path:
        ...

    @abstractmethod
    def decode(self, video_path: Path) -> bytes:
        ...


class CryptoServiceInterface(ABC):
    @abstractmethod
    def compute_short_id(self, data: bytes) -> bytes:
        ...

    @abstractmethod
    def encrypt(self, data: bytes) -> tuple[bytes, bytes]:
        ...

    @abstractmethod
    def decrypt(self, ciphertext: bytes, key: bytes) -> bytes:
        ...


class ErasureServiceInterface(ABC):
    @abstractmethod
    def encode(self, data: bytes) -> list[bytes]:
        ...

    @abstractmethod
    def decode(self, shards: list[bytes | None]) -> bytes:
        ...


class SecretSharingServiceInterface(ABC):
    @abstractmethod
    def split(self, secret: bytes) -> list[bytes]:
        ...

    @abstractmethod
    def combine(self, shares: list[bytes]) -> bytes:
        ...


class ComparisonServiceInterface(ABC):
    @abstractmethod
    def phash_compare(self, original: Path, target: Path, threshold: int) -> dict:
        ...

    @abstractmethod
    def ssim_compare(self, original: Path, target: Path, tampered_indices: list[int] | None = None) -> float:
        ...
