from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Video:
    path: Path
    short_id: bytes = field(default=b"")

    @property
    def short_id_hex(self) -> str:
        return self.short_id.hex()


@dataclass
class Shard:
    index: int
    data_shard: bytes
    key_share: bytes
    cid: str = ""


@dataclass
class ShardBundle:
    short_id: bytes
    shards: list[Shard] = field(default_factory=list)

    def get_shard(self, index: int) -> Shard | None:
        for s in self.shards:
            if s.index == index:
                return s
        return None


@dataclass
class WatermarkPayload:
    bits: bytes
    hamming_distance: int = 0

    @property
    def short_id(self) -> bytes:
        return self.bits[:16]


@dataclass
class VerificationReport:
    status: str               # "真實" | "不確定"
    reason: str
    ssim_score: float = 0.0
    tampered_frames: list[dict] = field(default_factory=list)
    phash_distances: list[int] = field(default_factory=list)
