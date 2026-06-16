import base64
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from src.entity.video import Shard, ShardBundle
from src.foundation.ipfs_client import IPFSClientInterface
from src.foundation.routing_store import RoutingStoreInterface
from src.mediator.pipeline_state import PipelineState
from services.interfaces import (
    CryptoServiceInterface,
    ErasureServiceInterface,
    SecretSharingServiceInterface,
    WatermarkServiceInterface,
)


class UploadController:
    def __init__(
        self,
        watermark_svc: WatermarkServiceInterface,
        crypto_svc: CryptoServiceInterface,
        erasure_svc: ErasureServiceInterface,
        secret_svc: SecretSharingServiceInterface,
        ipfs_clients: list[IPFSClientInterface],
        routing_store: RoutingStoreInterface,
    ) -> None:
        self._wm = watermark_svc
        self._crypto = crypto_svc
        self._erasure = erasure_svc
        self._secret = secret_svc
        self._nodes = ipfs_clients
        self._routing = routing_store

    def run(self, video_path: Path, state: PipelineState) -> tuple[Path, ShardBundle]:
        t_total = time.perf_counter()
        print(f"\n=== UPLOAD: {video_path.name} ===")

        raw_bytes = video_path.read_bytes()

        # Step 1: short_id — full SHA-256, truncated to model's short_id_bytes
        state.start("short_id")
        full_id = self._crypto.compute_short_id(raw_bytes)
        sid_bytes = getattr(self._wm, "short_id_bytes", getattr(self._wm, "payload_bytes", 16))
        short_id = full_id[:sid_bytes]
        state.stop("short_id")
        print(f"  short_id ({sid_bytes*8}bit): {short_id.hex()}")

        # Step 2: watermark embed
        state.start("watermark_embed")
        wm_path = self._wm.embed(video_path, short_id)
        state.stop("watermark_embed")

        # Step 3: AES encrypt original
        state.start("aes_encrypt")
        ciphertext, key = self._crypto.encrypt(raw_bytes)
        state.stop("aes_encrypt")

        # Step 4: erasure coding
        state.start("erasure_encode")
        data_shards = self._erasure.encode(ciphertext)
        state.stop("erasure_encode")

        # Step 5: secret sharing
        state.start("secret_split")
        key_shares = self._secret.split(key)
        state.stop("secret_split")

        created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        # Step 6a: Phase 1 — upload {short_id, shard_index, data_shard, key_share} (no routing)
        state.start("ipfs_phase1")
        phase1_cids: list[str] = []
        for i, (node, d_shard, k_share) in enumerate(zip(self._nodes, data_shards, key_shares)):
            payload = json.dumps({
                "short_id": short_id.hex(),
                "shard_index": i,
                "data_shard": base64.b64encode(d_shard).decode(),
                "key_share": base64.b64encode(bytes(k_share)).decode(),
            }).encode()
            cid = node.upload(payload)
            phase1_cids.append(cid)
        state.stop("ipfs_phase1")

        # Step 6b: Phase 2 — re-upload with routing embedded (all_cids = phase1_cids)
        state.start("ipfs_phase2")
        bundle = ShardBundle(short_id=short_id)
        phase2_cids: list[str] = []
        for i, (node, d_shard, k_share) in enumerate(zip(self._nodes, data_shards, key_shares)):
            payload = json.dumps({
                "short_id": short_id.hex(),
                "shard_index": i,
                "data_shard": base64.b64encode(d_shard).decode(),
                "key_share": base64.b64encode(bytes(k_share)).decode(),
                "routing": {
                    "all_cids": phase1_cids,
                    "created_at": created_at,
                },
            }).encode()
            cid = node.upload(payload)
            phase2_cids.append(cid)
            bundle.shards.append(Shard(index=i, data_shard=d_shard, key_share=bytes(k_share), cid=cid))
        state.stop("ipfs_phase2")

        # Step 7: write routing index — short_id → phase2_cid[0] (entry point)
        self._routing.put(short_id.hex(), phase2_cids[0])
        print(f"  routing updated: {short_id.hex()[:12]}... → entry={phase2_cids[0][:12]}...")

        state.timings["total_upload"] = time.perf_counter() - t_total
        return wm_path, bundle
