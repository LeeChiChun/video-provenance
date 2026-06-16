#!/usr/bin/env python3
"""
Usage:
    cd /Users/lee/Desktop/專案新架構
    source venv/bin/activate
    python3 upload.py <video_path>
"""
import sys
import time
from pathlib import Path

import yaml

from services.crypto import AESGCMCryptoService
from services.erasure import ZfecErasureService
from services.secret_sharing import PyShamirSecretSharingService
from services.watermark import VideoSealWatermarkService
from src.control.upload_controller import UploadController
from src.foundation.ipfs_client import KuboIPFSClient
from src.foundation.routing_store import JsonRoutingStore
from src.mediator.pipeline_state import PipelineState

ROUTING_PATH = Path("routing.json")


def _build(cfg: dict) -> UploadController:
    wm_svc = VideoSealWatermarkService(
        model_card=cfg["watermark"]["model_card"],
        payload_bits=cfg["watermark"]["payload_bits"],
        model_bits=cfg["watermark"].get("model_bits", 96),
    )
    crypto_svc = AESGCMCryptoService()
    erasure_svc = ZfecErasureService(k=cfg["erasure"]["k"], n=cfg["erasure"]["n"])
    secret_svc = PyShamirSecretSharingService(
        threshold=cfg["secret_sharing"]["threshold"],
        shares=cfg["secret_sharing"]["shares"],
    )
    ipfs_clients = [
        KuboIPFSClient(node["api"], timeout=cfg["ipfs"]["timeout_sec"])
        for node in cfg["ipfs"]["nodes"]
    ]
    return UploadController(
        wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients,
        JsonRoutingStore(ROUTING_PATH),
    )


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    video_path = Path(sys.argv[1])
    if not video_path.exists():
        print(f"Error: file not found: {video_path}")
        sys.exit(1)

    cfg = yaml.safe_load(Path("config.yaml").read_text(encoding='utf-8'))
    ctrl = _build(cfg)
    state = PipelineState()

    t0 = time.perf_counter()
    wm_path, bundle = ctrl.run(video_path, state)
    elapsed = time.perf_counter() - t0

    print(f"\n{'='*50}")
    print(f"Upload complete in {elapsed:.2f}s")
    print(f"  Watermarked video : {wm_path}")
    print(f"  short_id          : {bundle.short_id.hex()}")
    print(f"  Phase-2 CIDs      : {[s.cid for s in bundle.shards]}")
    print(f"  Timings (s):")
    for k, v in state.timings.items():
        print(f"    {k:<22}: {v:.3f}")
    print(f"  routing.json      : {ROUTING_PATH}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
