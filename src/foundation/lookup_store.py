import json
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path


def _hamming_hex(a: str, b: str) -> int:
    ai = int(a, 16)
    bi = int(b, 16)
    return bin(ai ^ bi).count("1")


class LookupStoreInterface(ABC):
    @abstractmethod
    def get(self, short_id_hex: str) -> list[str]:
        ...

    @abstractmethod
    def put(self, short_id_hex: str, cids: list[str], node_ports: list[int] | None = None) -> None:
        ...

    @abstractmethod
    def fuzzy_get(self, short_id: bytes, max_hamming: int) -> tuple[list[str], bytes]:
        ...


class JsonLookupStore(LookupStoreInterface):
    def __init__(self, path: Path) -> None:
        self._path = path
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            self._path.write_text("{}", encoding='utf-8')

    def get(self, short_id_hex: str) -> list[str]:
        table = json.loads(self._path.read_text(encoding='utf-8'))
        entry = table.get(short_id_hex)
        if entry is None:
            return []
        # support both legacy [cid, ...] and new {cids, created_at, node_ports} formats
        if isinstance(entry, list):
            return entry
        return entry.get("cids", [])

    def fuzzy_get(self, short_id: bytes, max_hamming: int) -> tuple[list[str], bytes]:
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
            return [], short_id
        print(f"  [lookup] fuzzy match: Hamming={best_dist} → {best_key[:12]}...")
        entry = table[best_key]
        cids = entry if isinstance(entry, list) else entry.get("cids", [])
        return cids, bytes.fromhex(best_key)

    def put(self, short_id_hex: str, cids: list[str], node_ports: list[int] | None = None) -> None:
        table = json.loads(self._path.read_text(encoding='utf-8'))
        table[short_id_hex] = {
            "cids": cids,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "node_ports": node_ports if node_ports is not None else [],
        }
        self._path.write_text(json.dumps(table, indent=2), encoding='utf-8')
