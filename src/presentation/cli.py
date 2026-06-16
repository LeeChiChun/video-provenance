"""
Usage:
  python -m src.presentation.cli upload <video_path>
  python -m src.presentation.cli verify <video_path>
  python -m src.presentation.cli benchmark <original_video>
"""
import sys
from pathlib import Path

import yaml

from attack.attacker import Attacker
from benchmark.runner import BenchmarkRunner
from services.comparison import PHashSSIMComparisonService
from services.crypto import AESGCMCryptoService
from services.erasure import ZfecErasureService
from services.secret_sharing import PyShamirSecretSharingService
from services.watermark import VideoSealWatermarkService
from src.control.upload_controller import UploadController
from src.control.verify_controller import VerifyController
from src.foundation.ipfs_client import KuboIPFSClient
from src.foundation.routing_store import JsonRoutingStore
from src.mediator.pipeline_state import PipelineState

ROUTING_PATH = Path("routing.json")


def _load_config(cfg_path: Path = Path("config.yaml")) -> dict:
    return yaml.safe_load(cfg_path.read_text(encoding='utf-8'))


def _build_controllers(cfg: dict):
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
    routing_store = JsonRoutingStore(ROUTING_PATH)
    cmp_svc = PHashSSIMComparisonService()

    upload_ctrl = UploadController(
        wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients, routing_store
    )
    verify_ctrl = VerifyController(
        wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients, routing_store, cmp_svc,
        hamming_threshold=cfg["watermark"]["hamming_threshold"],
        ssim_threshold=cfg["comparison"]["ssim_threshold"],
        phash_frame_threshold=cfg["comparison"]["phash_frame_threshold"],
        tampered_ratio_threshold=cfg["comparison"]["tampered_frame_ratio_threshold"],
    )
    return upload_ctrl, verify_ctrl


def cmd_upload(args: list[str], cfg: dict) -> None:
    video_path = Path(args[0])
    upload_ctrl, _ = _build_controllers(cfg)
    state = PipelineState()
    wm_path, bundle = upload_ctrl.run(video_path, state)
    print(f"\nWatermarked video: {wm_path}")
    print(f"short_id: {bundle.short_id.hex()}")
    print(f"Phase-2 CIDs: {[s.cid for s in bundle.shards]}")


def cmd_verify(args: list[str], cfg: dict) -> None:
    video_path = Path(args[0])
    _, verify_ctrl = _build_controllers(cfg)
    state = PipelineState()
    tmp = Path("tmp")
    report = verify_ctrl.run(video_path, state, tmp)
    print(f"\nStatus: {report.status}")
    print(f"Reason: {report.reason}")
    print(f"SSIM: {report.ssim_score:.4f}")
    print(f"Tampered frames: {len(report.tampered_frames)}")


def cmd_benchmark(args: list[str], cfg: dict) -> None:
    original_video = Path(args[0])
    upload_ctrl, verify_ctrl = _build_controllers(cfg)
    attacker = Attacker()
    runner = BenchmarkRunner(
        upload_ctrl=upload_ctrl,
        verify_ctrl=verify_ctrl,
        attacker=attacker,
        output_path=Path(cfg["benchmark"]["output_path"]),
        attack_cfg=cfg["attack"],
    )
    state = PipelineState()
    wm_path, _ = upload_ctrl.run(original_video, state)
    runner.run(original_video, wm_path)


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cfg = _load_config()
    cmd = sys.argv[1]
    rest = sys.argv[2:]

    dispatch = {
        "upload": cmd_upload,
        "verify": cmd_verify,
        "benchmark": cmd_benchmark,
    }
    if cmd not in dispatch:
        print(f"Unknown command: {cmd}")
        print(__doc__)
        sys.exit(1)

    dispatch[cmd](rest, cfg)


if __name__ == "__main__":
    main()
