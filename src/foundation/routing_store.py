import json
from abc import ABC, abstractmethod
from pathlib import Path


def _hamming_hex(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


class RoutingStoreInterface(ABC):
    """Maps short_id → one entry CID (phase-2 upload that embeds routing).
    From that entry CID, routing.all_cids gives all phase-1 shard CIDs."""

    @abstractmethod
    def get(self, short_id_hex: str) -> str | None:
        ...

    @abstractmethod
    def put(self, short_id_hex: str, entry_cid: str) -> None:
        ...

    @abstractmethod
    def fuzzy_get(self, short_id: bytes, max_hamming: int) -> tuple[str | None, bytes]:
        """Returns (entry_cid | None, matched_short_id_bytes)."""
        ...


class JsonRoutingStore(RoutingStoreInterface):
    """Persists {short_id_hex: entry_cid_str} to a JSON file."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text("{}", encoding='utf-8')

    def get(self, short_id_hex: str) -> str | None:
        table = json.loads(self._path.read_text(encoding='utf-8'))
        return table.get(short_id_hex)

    def put(self, short_id_hex: str, entry_cid: str) -> None:
        table = json.loads(self._path.read_text(encoding='utf-8'))
        table[short_id_hex] = entry_cid
        self._path.write_text(json.dumps(table, indent=2), encoding='utf-8')

    def fuzzy_get(self, short_id: bytes, max_hamming: int) -> tuple[str | None, bytes]:
        table = json.loads(self._path.read_text(encoding='utf-8'))
        candidate_hex = short_id.hex()
        best_dist = max_hamming + 1
        best_key = None
        for stored_hex in table:
            cmp_len = min(len(candidate_hex), len(stored_hex))
            dist = _hamming_hex(candidate_hex[:cmp_len], stored_hex[:cmp_len])
            if dist < best_dist:
                best_dist = dist
                best_key = stored_hex
        if best_key is None:
            return None, short_id
        print(f"  [routing] fuzzy match: Hamming={best_dist} → {best_key[:12]}...")
        return table[best_key], bytes.fromhex(best_key)
