import base64
import json
import time
from pathlib import Path

from src.entity.video import VerificationReport
from src.foundation.ipfs_client import IPFSClientInterface
from src.foundation.routing_store import RoutingStoreInterface
from src.mediator.pipeline_state import PipelineState
from services.interfaces import (
    ComparisonServiceInterface,
    CryptoServiceInterface,
    ErasureServiceInterface,
    SecretSharingServiceInterface,
    WatermarkServiceInterface,
)


def _hamming(a: bytes, b: bytes) -> int:
    return bin(int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).count("1")


class VerifyController:
    def __init__(
        self,
        watermark_svc: WatermarkServiceInterface,
        crypto_svc: CryptoServiceInterface,
        erasure_svc: ErasureServiceInterface,
        secret_svc: SecretSharingServiceInterface,
        ipfs_clients: list[IPFSClientInterface],
        routing_store: RoutingStoreInterface,
        comparison_svc: ComparisonServiceInterface,
        hamming_threshold: int = 28,
        ssim_threshold: float = 0.9,
        phash_frame_threshold: int = 10,
        tampered_ratio_threshold: float = 0.05,
    ) -> None:
        self._wm = watermark_svc
        self._crypto = crypto_svc
        self._erasure = erasure_svc
        self._secret = secret_svc
        self._nodes = ipfs_clients
        self._routing = routing_store
        self._cmp = comparison_svc
        self._hamming_thresh = hamming_threshold
        self._ssim_thresh = ssim_threshold
        self._phash_thresh = phash_frame_threshold
        self._tampered_ratio_thresh = tampered_ratio_threshold

    def run(self, video_path: Path, state: PipelineState, tmp_dir: Path) -> VerificationReport:
        t_total = time.perf_counter()
        print(f"\n=== VERIFY: {video_path.name} ===")
        tmp_dir.mkdir(parents=True, exist_ok=True)

        # Step 1: decode watermark
        state.start("watermark_decode")
        try:
            short_id_candidate = self._wm.decode(video_path)
        except Exception as e:
            state.stop("watermark_decode")
            return VerificationReport(status="不確定", reason=f"watermark decode failed: {e}")
        state.stop("watermark_decode")

        # Step 2: routing lookup — entry CID (phase-2 node 0 with routing embedded)
        entry_cid = self._routing.get(short_id_candidate.hex())
        matched_id = short_id_candidate
        if not entry_cid:
            entry_cid, matched_id = self._routing.fuzzy_get(
                short_id_candidate, self._hamming_thresh
            )
        if not entry_cid:
            return VerificationReport(
                status="不確定",
                reason=f"short_id not in routing index (Hamming>{self._hamming_thresh}): {short_id_candidate.hex()}"
            )
        wm_hamming = _hamming(short_id_candidate, matched_id)
        print(f"  routing entry: {entry_cid[:12]}... (Hamming={wm_hamming})")

        # Step 3: download entry node (phase-2) → parse routing → get phase-1 CIDs
        state.start("ipfs_download")
        try:
            entry_raw = self._nodes[0].download(entry_cid)
            entry_json = json.loads(entry_raw)
        except Exception as e:
            state.stop("ipfs_download")
            return VerificationReport(status="不確定", reason=f"entry node download failed: {e}")

        all_phase1_cids: list[str] = entry_json["routing"]["all_cids"]
        n_nodes = len(all_phase1_cids)
        data_shards: list[bytes | None] = [None] * n_nodes
        key_shares: list[bytes] = []

        # Extract shard from entry node data
        si0 = entry_json.get("shard_index", 0)
        data_shards[si0] = base64.b64decode(entry_json["data_shard"])
        key_shares.append(base64.b64decode(entry_json["key_share"]))

        # Download 2 more shards from phase-1 CIDs (minimum k=3 total)
        for i, p1_cid in enumerate(all_phase1_cids[1:], start=1):
            if sum(1 for s in data_shards if s is not None) >= 3:
                break
            try:
                raw = self._nodes[i % len(self._nodes)].download(p1_cid)
                parsed = json.loads(raw)
                si = parsed.get("shard_index", i)
                data_shards[si] = base64.b64decode(parsed["data_shard"])
                key_shares.append(base64.b64decode(parsed["key_share"]))
            except Exception as e:
                print(f"  [IPFS] node {i} failed: {e}")

        state.stop("ipfs_download")

        available = sum(1 for s in data_shards if s is not None)
        if available < 3:
            return VerificationReport(
                status="不確定", reason=f"only {available} shards available, need 3"
            )
        print(f"  downloaded {available} shards via routing")

        # Step 4: reconstruct key
        state.start("secret_combine")
        try:
            key = self._secret.combine(key_shares[:3])
        except Exception as e:
            state.stop("secret_combine")
            return VerificationReport(status="不確定", reason=f"key reconstruction failed: {e}")
        state.stop("secret_combine")

        # Step 5: reconstruct ciphertext
        state.start("erasure_decode")
        try:
            ciphertext = self._erasure.decode(data_shards)
        except Exception as e:
            state.stop("erasure_decode")
            return VerificationReport(status="不確定", reason=f"erasure decode failed: {e}")
        state.stop("erasure_decode")

        # Step 6: AES decrypt → original video
        state.start("aes_decrypt")
        try:
            raw_bytes = self._crypto.decrypt(ciphertext, key)
        except Exception as e:
            state.stop("aes_decrypt")
            return VerificationReport(status="不確定", reason=f"AES decrypt failed: {e}")
        state.stop("aes_decrypt")

        reconstructed_path = tmp_dir / "reconstructed.mp4"
        reconstructed_path.write_bytes(raw_bytes)

        # Step 7: pHash + SSIM comparison
        state.start("phash_compare")
        phash_result = self._cmp.phash_compare(reconstructed_path, video_path, self._phash_thresh)
        state.stop("phash_compare")

        tampered = phash_result["tampered_frames"]
        tampered_indices = [f["frame_index"] for f in tampered]

        state.start("ssim_compare")
        ssim_score = self._cmp.ssim_compare(reconstructed_path, video_path, tampered_indices)
        state.stop("ssim_compare")
        frame_count = phash_result["frame_count"]
        tampered_ratio = len(tampered) / frame_count if frame_count > 0 else 0

        state.timings["total_verify"] = time.perf_counter() - t_total

        if ssim_score >= self._ssim_thresh and tampered_ratio <= self._tampered_ratio_thresh:
            return VerificationReport(
                status="真實",
                reason="watermark hit + reconstruction succeeded + metrics pass",
                ssim_score=ssim_score,
                tampered_frames=tampered,
                phash_distances=phash_result["distances"],
            )
        return VerificationReport(
            status="不確定",
            reason=f"SSIM={ssim_score:.4f} (thresh {self._ssim_thresh}), tampered_ratio={tampered_ratio:.3f}",
            ssim_score=ssim_score,
            tampered_frames=tampered,
            phash_distances=phash_result["distances"],
        )
