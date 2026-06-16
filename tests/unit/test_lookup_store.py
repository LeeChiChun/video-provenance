import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.foundation.lookup_store import JsonLookupStore


class TestJsonLookupStore:
    def _make_store(self):
        tmp = tempfile.mkdtemp()
        return JsonLookupStore(Path(tmp) / "lookup.json")

    def test_put_and_get(self):
        store = self._make_store()
        store.put("aabbcc", ["cid1", "cid2"])
        assert store.get("aabbcc") == ["cid1", "cid2"]

    def test_get_missing_returns_empty(self):
        store = self._make_store()
        assert store.get("nonexistent") == []

    def test_overwrite_existing(self):
        store = self._make_store()
        store.put("aabb", ["cid1"])
        store.put("aabb", ["cid2", "cid3"])
        assert store.get("aabb") == ["cid2", "cid3"]

    def test_multiple_entries(self):
        store = self._make_store()
        store.put("id1", ["a"])
        store.put("id2", ["b", "c"])
        assert store.get("id1") == ["a"]
        assert store.get("id2") == ["b", "c"]

    def test_persistence_across_instances(self):
        tmp = Path(tempfile.mkdtemp())
        path = tmp / "sub" / "lookup.json"
        store1 = JsonLookupStore(path)
        store1.put("key", ["cid_x"])
        store2 = JsonLookupStore(path)
        assert store2.get("key") == ["cid_x"]
