#!/usr/bin/env python3
"""
Full benchmark: upload → attack → verify → comparison table.

Usage:
    cd /Users/lee/Desktop/專案新架構
    source venv/bin/activate
    python3 -m benchmark.run_full
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import torch
import yaml

from attack.attacker import Attacker
from services.comparison import PHashSSIMComparisonService
from services.crypto import AESGCMCryptoService
from services.erasure import ZfecErasureService
from services.secret_sharing import PyShamirSecretSharingService
from services.watermark import VideoSealWatermarkService, _get_model, _read_video, _bytes_to_bits, _bits_to_bytes, _DEVICE
from src.control.upload_controller import UploadController
from src.control.verify_controller import VerifyController
from src.foundation.ipfs_client import KuboIPFSClient
from src.foundation.routing_store import JsonRoutingStore
from src.mediator.pipeline_state import PipelineState

CFG_PATH = Path("config.yaml")
ORIG_VIDEO = Path("test_videos/sample_480p.mp4")
WM_VIDEO = Path("test_videos/sample_480p_wm.mp4")
OLD_RESULTS = Path("results/attack_results.json")
OUT_PATH = Path("results/results.json")

ATTACKS = {
    "baseline (no attack)":  WM_VIDEO,
    "H.264 CRF=23":          Path("test_videos/sample_480p_wm_crf23.mp4"),
    "H.264 CRF=28":          Path("test_videos/sample_480p_wm_crf28.mp4"),
    "H.264 CRF=35":          Path("test_videos/sample_480p_wm_crf35.mp4"),
    "Crop 10%":              Path("test_videos/sample_480p_wm_crop10.mp4"),
    "Crop 20%":              Path("test_videos/sample_480p_wm_crop20.mp4"),
    "Rotate -15":            Path("test_videos/sample_480p_wm_rot-15.mp4"),
    "Rotate -5":             Path("test_videos/sample_480p_wm_rot-5.mp4"),
    "Rotate +5":             Path("test_videos/sample_480p_wm_rot5.mp4"),
    "Rotate +15":            Path("test_videos/sample_480p_wm_rot15.mp4"),
    "Gaussian sigma=5":      Path("test_videos/sample_480p_wm_noise5.mp4"),
    "Gaussian sigma=15":     Path("test_videos/sample_480p_wm_noise15.mp4"),
    "Tamper 10-15s":         Path("test_videos/sample_480p_wm_tampered.mp4"),
}


def _build(cfg: dict):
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
    routing_store = JsonRoutingStore(Path("routing.json"))
    cmp_svc = PHashSSIMComparisonService()

    upload_ctrl = UploadController(wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients, routing_store)
    verify_ctrl = VerifyController(
        wm_svc, crypto_svc, erasure_svc, secret_svc, ipfs_clients, routing_store, cmp_svc,
        hamming_threshold=cfg["watermark"]["hamming_threshold"],
        ssim_threshold=cfg["comparison"]["ssim_threshold"],
        phash_frame_threshold=cfg["comparison"]["phash_frame_threshold"],
        tampered_ratio_threshold=cfg["comparison"]["tampered_frame_ratio_threshold"],
    )
    return wm_svc, upload_ctrl, verify_ctrl


_CHUNK = 30  # max frames per MPS batch (~140 MB each)


def _decode_one(model, path: Path, payload_bits: int, short_id: bytes) -> tuple[int, float, float]:
    """Returns (hamming, bit_accuracy_pct, decode_sec). Uses chunked MPS inference + majority vote."""
    frames_np, _, _, _ = _read_video(path)
    all_bits: list[list[int]] = []
    t0 = time.perf_counter()
    for start in range(0, len(frames_np), _CHUNK):
        end = min(start + _CHUNK, len(frames_np))
        batch = torch.from_numpy(frames_np[start:end]).float() / 255.0
        batch = batch.permute(0, 3, 1, 2).to(_DEVICE)
        with torch.no_grad():
            out = model.extract_message(batch)
        raw = out.squeeze(0).cpu()
        bits = raw.int().tolist() if raw.dtype == torch.bool else raw.numpy().round().astype(int).tolist()
        all_bits.append(bits[:payload_bits])
    dec_sec = time.perf_counter() - t0

    n_chunks = len(all_bits)
    voted = [1 if sum(cb[i] for cb in all_bits) > n_chunks / 2 else 0
             for i in range(payload_bits)]
    decoded = _bits_to_bytes(voted)
    n = payload_bits // 8
    hamming = bin(
        int.from_bytes(decoded, "big") ^ int.from_bytes(short_id[:n], "big")
    ).count("1")
    return hamming, round((payload_bits - hamming) / payload_bits * 100, 1), round(dec_sec, 2)


def _print_comparison(old_rows: list[dict], new_rows: list[dict], old_label: str, new_label: str):
    header = f"{'Attack':<22} | {'WM Hamm':>8} {'Acc%':>6} {'Det':>5} | {'WM Hamm':>8} {'Acc%':>6} {'Det':>5} | {'SSIM △':>8}"
    sep = "-" * len(header)
    print(f"\n{'OLD MODEL: ' + old_label:^{len(header)}}")
    print(f"{'NEW MODEL: ' + new_label:^{len(header)}}")
    print(sep)
    print(f"{'Attack':<22} | {'Old Hamm':>8} {'Acc%':>6} {'Det':>5} | {'New Hamm':>8} {'Acc%':>6} {'Det':>5} | {'ΔSSIM':>8}")
    print(sep)
    old_by_name = {r["attack"]: r for r in old_rows}
    for row in new_rows:
        name = row["attack"]
        old = old_by_name.get(name, {})
        oh = old.get("wm_hamming", "—")
        oa = old.get("wm_bit_accuracy_pct", "—")
        od = old.get("wm_detect", "—")
        nh = row["wm_hamming"]
        na = row["wm_bit_accuracy_pct"]
        nd = row["wm_detect"]
        ds = row["ssim"] - old.get("ssim", row["ssim"])
        ds_str = f"{ds:+.4f}" if isinstance(oh, int) else "—"
        print(f"{name:<22} | {oh:>8} {oa:>6} {od:>5} | {nh:>8} {na:>6} {nd:>5} | {ds_str:>8}")
    print(sep)


def main():
    cfg = yaml.safe_load(CFG_PATH.read_text(encoding='utf-8'))

    # load old results for comparison
    old_results = []
    if OLD_RESULTS.exists():
        old_results = json.loads(OLD_RESULTS.read_text(encoding='utf-8'))
        print(f"Loaded {len(old_results)} old results for comparison.")

    wm_svc, upload_ctrl, verify_ctrl = _build(cfg)

    # ── Step 1: clear lookup and re-upload ──
    print(f"\n{'='*60}")
    print(f"MODEL: {cfg['watermark']['model_card']}  |  device: {_DEVICE}")
    print(f"payload_bits: {cfg['watermark']['payload_bits']}  |  model_bits: {cfg['watermark']['model_bits']}")
    print(f"{'='*60}")

    routing_path = Path("routing.json")
    routing_path.write_text("{}", encoding='utf-8')  # clear routing index
    print("Routing index cleared.")

    state = PipelineState()
    wm_path, bundle = upload_ctrl.run(ORIG_VIDEO, state)
    short_id = bundle.short_id
    print(f"Upload done. short_id: {short_id.hex()}")
    print(f"  embed time: {state.timings.get('watermark_embed', 0):.2f}s")

    # ── Step 2: re-generate attack videos from new watermarked video ──
    print("\nRe-generating attack videos from new watermarked video...")
    attacker = Attacker()
    attacker.h264_reencode(wm_path, 23)
    attacker.h264_reencode(wm_path, 28)
    attacker.h264_reencode(wm_path, 35)
    attacker.crop(wm_path, 0.10)
    attacker.crop(wm_path, 0.20)
    attacker.rotate(wm_path, -15)
    attacker.rotate(wm_path, -5)
    attacker.rotate(wm_path, 5)
    attacker.rotate(wm_path, 15)
    attacker.gaussian_noise(wm_path, 5)
    attacker.gaussian_noise(wm_path, 15)
    attacker.tamper_segment(wm_path, wm_path, 10, 15)
    print("All attack videos regenerated.")

    # ── Step 3: watermark decode benchmark for all attacks ──
    model = _get_model(cfg["watermark"]["model_card"])
    cmp = PHashSSIMComparisonService()
    payload_bits = cfg["watermark"]["payload_bits"]
    hamming_thresh = cfg["watermark"]["hamming_threshold"]

    new_rows = []
    print(f"\nDecoding watermarks ({len(ATTACKS)} videos, device={_DEVICE})...")
    for label, path in ATTACKS.items():
        if not path.exists():
            print(f"  SKIP (missing): {path}")
            continue
        print(f"  {label}...", end="", flush=True)
        hamming, acc, dec_sec = _decode_one(model, path, payload_bits, short_id)
        detect = "HIT" if hamming <= hamming_thresh else "MISS"
        ssim = cmp.ssim_compare(wm_path, path)
        phash_r = cmp.phash_compare(wm_path, path, cfg["comparison"]["phash_frame_threshold"])
        print(f" Hamming={hamming} acc={acc}% {detect}  SSIM={ssim:.4f}  tampered_frames={len(phash_r['tampered_frames'])}")
        new_rows.append({
            "attack": label,
            "wm_hamming": hamming,
            "wm_bit_accuracy_pct": acc,
            "wm_detect": detect,
            "ssim": round(ssim, 4),
            "tampered_frames": len(phash_r["tampered_frames"]),
            "total_frames": phash_r["frame_count"],
            "tampered_ratio_pct": round(len(phash_r["tampered_frames"]) / phash_r["frame_count"] * 100, 1),
            "wm_decode_sec": dec_sec,
        })

    # ── Step 4: print comparison ──
    _print_comparison(
        old_results, new_rows,
        old_label="videoseal_1.0 (256bit img, CPU)",
        new_label=f"{cfg['watermark']['model_card']} ({payload_bits}bit video, {_DEVICE})",
    )

    # ── Step 5: build and write full results.json ──
    full = {
        "video_info": {
            "filename": str(ORIG_VIDEO),
            "resolution": "854x480",
            "fps": 30,
            "duration_sec": 30,
            "size_mb": round(ORIG_VIDEO.stat().st_size / 1024 / 1024, 2),
            "total_frames": 900,
            "short_id": short_id.hex(),
        },
        "watermark": {
            "model": cfg["watermark"]["model_card"],
            "device": str(_DEVICE),
            "model_bits": cfg["watermark"]["model_bits"],
            "payload_bits": payload_bits,
            "embed_time_sec": round(state.timings.get("watermark_embed", 0), 2),
            "hamming_threshold": hamming_thresh,
        },
        "aes": state.timings.get("aes_encrypt"),
        "erasure": state.timings.get("erasure_encode"),
        "secret_sharing": state.timings.get("secret_split"),
        "ipfs": state.timings.get("ipfs_upload_all"),
        "pipeline": {
            "total_upload_sec": round(state.timings.get("total_upload", 0), 2),
        },
        "attacks": new_rows,
    }
    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text(json.dumps(full, indent=2, ensure_ascii=False), encoding='utf-8')
    print(f"\nResults written to {OUT_PATH}")


if __name__ == "__main__":
    main()
