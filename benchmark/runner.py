import json
import time
from pathlib import Path

from attack.attacker import Attacker
from src.control.upload_controller import UploadController
from src.control.verify_controller import VerifyController
from src.mediator.pipeline_state import PipelineState


class BenchmarkRunner:
    def __init__(
        self,
        upload_ctrl: UploadController,
        verify_ctrl: VerifyController,
        attacker: Attacker,
        output_path: Path,
        attack_cfg: dict,
        fps: float = 30.0,
    ) -> None:
        self._upload = upload_ctrl
        self._verify = verify_ctrl
        self._attacker = attacker
        self._output = output_path
        self._cfg = attack_cfg
        self._fps = fps

    def run(self, original_video: Path, wm_video: Path) -> dict:
        results: dict = {
            "watermark": {},
            "aes": {},
            "erasure_coding": {},
            "secret_sharing": {},
            "ipfs": {},
            "pipeline": {},
            "comparison": {},
            "attacks": [],
        }

        # --- upload baseline ---
        print("\n[benchmark] Running baseline upload...")
        state = PipelineState()
        wm_path, bundle = self._upload.run(original_video, state)
        self._fill_upload_metrics(results, state, original_video)

        # --- verify baseline (no attack) ---
        print("\n[benchmark] Running baseline verify (no attack)...")
        v_state = PipelineState()
        report = self._verify.run(wm_path, v_state, original_video.parent / "tmp")
        self._fill_verify_metrics(results, v_state, report)

        # --- attacks ---
        attack_results = self._run_attacks(wm_path, original_video)
        results["attacks"] = attack_results

        # write output
        self._output.parent.mkdir(parents=True, exist_ok=True)
        self._output.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"\n[benchmark] Results written to {self._output}")
        return results

    def _run_attacks(self, wm_path: Path, original_video: Path) -> list[dict]:
        results = []
        tmp = original_video.parent / "tmp"

        for crf in self._cfg.get("h264_crf", []):
            attacked = self._attacker.h264_reencode(wm_path, crf)
            entry = self._verify_attacked(attacked, tmp, f"h264_crf{crf}")
            results.append(entry)

        for ratio in self._cfg.get("crop_ratios", []):
            attacked = self._attacker.crop(wm_path, ratio)
            entry = self._verify_attacked(attacked, tmp, f"crop_{int(ratio*100)}pct")
            results.append(entry)

        for deg in self._cfg.get("rotate_degrees", []):
            attacked = self._attacker.rotate(wm_path, deg)
            entry = self._verify_attacked(attacked, tmp, f"rotate_{deg}deg")
            results.append(entry)

        for sigma in self._cfg.get("gaussian_sigma", []):
            attacked = self._attacker.gaussian_noise(wm_path, sigma)
            entry = self._verify_attacked(attacked, tmp, f"gaussian_sigma{sigma}")
            results.append(entry)

        tamper_cfg = self._cfg.get("tamper", {})
        if tamper_cfg:
            attacked = self._attacker.tamper_segment(
                wm_path, wm_path,
                tamper_cfg.get("start_sec", 10),
                tamper_cfg.get("end_sec", 15),
            )
            entry = self._verify_attacked(attacked, tmp, "tamper_segment")
            results.append(entry)

        return results

    def _verify_attacked(self, attacked: Path, tmp: Path, label: str) -> dict:
        v_state = PipelineState()
        report = self._verify.run(attacked, v_state, tmp)
        return {
            "attack": label,
            "verdict": report.status,
            "ssim": report.ssim_score,
            "tampered_frames": len(report.tampered_frames),
            "total_verify_sec": v_state.timings.get("total_verify", 0),
            "watermark_decode_sec": v_state.timings.get("watermark_decode", 0),
        }

    def _fill_upload_metrics(self, results: dict, state: PipelineState, video: Path) -> None:
        t = state.timings
        size_mb = video.stat().st_size / 1024 / 1024
        results["watermark"]["embed_time_sec"] = t.get("watermark_embed", 0)
        results["aes"]["encrypt_throughput_mbps"] = size_mb / t.get("aes_encrypt", 1)
        results["erasure_coding"]["encode_time_sec"] = t.get("erasure_encode", 0)
        results["erasure_coding"]["encode_throughput_mbps"] = size_mb / t.get("erasure_encode", 1)
        results["secret_sharing"]["split_time_ms"] = t.get("secret_split", 0) * 1000
        results["ipfs"]["upload_all_sec"] = t.get("ipfs_upload_all", 0)
        results["pipeline"]["total_upload_time_sec"] = t.get("total_upload", 0)

    def _fill_verify_metrics(self, results: dict, state: PipelineState, report) -> None:
        t = state.timings
        results["watermark"]["decode_time_sec"] = t.get("watermark_decode", 0)
        results["aes"]["decrypt_throughput_mbps"] = 0  # computed post-decrypt in service
        results["erasure_coding"]["decode_time_sec"] = t.get("erasure_decode", 0)
        results["secret_sharing"]["combine_time_ms"] = t.get("secret_combine", 0) * 1000
        results["ipfs"]["download_3nodes_sec"] = t.get("ipfs_download", 0)
        results["pipeline"]["total_verify_time_sec"] = t.get("total_verify", 0)
        results["comparison"]["ssim_score"] = report.ssim_score
        results["comparison"]["tampered_frame_count"] = len(report.tampered_frames)
