#!/usr/bin/env python3
"""
Usage:
    cd /Users/lee/Desktop/專案新架構
    source venv/bin/activate
    python3 verify.py <video_path>
"""
import sys
import time
from pathlib import Path

import yaml

from services.comparison import PHashSSIMComparisonService
from services.crypto import AESGCMCryptoService
from services.erasure import ZfecErasureService
from services.secret_sharing import PyShamirSecretSharingService
from services.watermark import VideoSealWatermarkService
from src.control.verify_controller import VerifyController
from src.foundation.ipfs_client import KuboIPFSClient
from src.foundation.routing_store import JsonRoutingStore
from src.mediator.pipeline_state import PipelineState

ROUTING_PATH = Path("routing.json")


def _build(cfg: dict) -> VerifyController:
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
    return VerifyController(
        wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients,
        JsonRoutingStore(ROUTING_PATH),
        PHashSSIMComparisonService(),
        hamming_threshold=cfg["watermark"]["hamming_threshold"],
        ssim_threshold=cfg["comparison"]["ssim_threshold"],
        phash_frame_threshold=cfg["comparison"]["phash_frame_threshold"],
        tampered_ratio_threshold=cfg["comparison"]["tampered_frame_ratio_threshold"],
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
    tmp = Path("tmp")

    t0 = time.perf_counter()
    report = ctrl.run(video_path, state, tmp)
    elapsed = time.perf_counter() - t0

    print(f"\n{'='*50}")
    print(f"Verify complete in {elapsed:.2f}s")
    print(f"  Video   : {video_path}")
    print(f"  Status  : {report.status}")
    print(f"  Reason  : {report.reason}")
    print(f"  SSIM    : {report.ssim_score:.4f}")
    print(f"  Tampered frames: {len(report.tampered_frames)}")
    if report.tampered_frames:
        print(f"  Frame timeline : {report.tampered_frames[:20]}")
    print(f"  Timings (s):")
    for k, v in state.timings.items():
        print(f"    {k:<22}: {v:.3f}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
