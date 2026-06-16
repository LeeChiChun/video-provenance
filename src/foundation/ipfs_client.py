import time
from abc import ABC, abstractmethod

import requests


class IPFSClientInterface(ABC):
    @abstractmethod
    def upload(self, data: bytes) -> str:
        ...

    @abstractmethod
    def download(self, cid: str) -> bytes:
        ...


class KuboIPFSClient(IPFSClientInterface):
    def __init__(self, api_url: str, timeout: int = 30) -> None:
        self._api = api_url.rstrip("/")
        self._timeout = timeout

    def upload(self, data: bytes) -> str:
        t0 = time.perf_counter()
        resp = requests.post(
            f"{self._api}/api/v0/add",
            files={"file": data},
            timeout=self._timeout,
        )
        resp.raise_for_status()
        cid = resp.json()["Hash"]
        elapsed = time.perf_counter() - t0
        print(f"  [IPFS] upload {len(data)/1024:.1f}KB → {cid[:12]}... ({elapsed:.3f}s)")
        return cid

    def download(self, cid: str) -> bytes:
        t0 = time.perf_counter()
        resp = requests.post(
            f"{self._api}/api/v0/cat",
            params={"arg": cid},
            timeout=self._timeout,
        )
        resp.raise_for_status()
        elapsed = time.perf_counter() - t0
        print(f"  [IPFS] download {cid[:12]}... ({elapsed:.3f}s)")
        return resp.content
