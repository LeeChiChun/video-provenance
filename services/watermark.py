import subprocess
import time
import zlib
from pathlib import Path

import cv2
import numpy as np
import torch

from .interfaces import WatermarkServiceInterface

_MODEL_CACHE: dict = {}

# prefer MPS (Apple Silicon) for faster inference; fallback to CPU
_DEVICE = torch.device("mps") if torch.backends.mps.is_available() else torch.device("cpu")
print(f"[VideoSeal] using device: {_DEVICE}")


def _get_model(model_card: str):
    if model_card not in _MODEL_CACHE:
        import videoseal
        model = videoseal.load(model_card)
        model.eval()
        model = model.to(_DEVICE)
        _MODEL_CACHE[model_card] = model
        print(f"[VideoSeal] model '{model_card}' loaded on {_DEVICE}")
    return _MODEL_CACHE[model_card]


def _build_payload_1024(short_id: bytes) -> list[int]:
    """
    Build 1024-bit ChunkySeal payload:
      [0:256]   short_id copy 1
      [256:512] short_id copy 2
      [512:768] short_id copy 3
      [768:776] version = 0x01
      [776:784] protocol_id = 0x01
      [784:816] CRC-32 of short_id (big-endian)
      [816:1024] zero padding
    """
    assert len(short_id) == 32, f"ChunkySeal short_id must be 32 bytes, got {len(short_id)}"
    id_bits = _bytes_to_bits(short_id, 256)
    crc_val = zlib.crc32(short_id) & 0xFFFFFFFF
    crc_bits = _bytes_to_bits(crc_val.to_bytes(4, "big"), 32)
    version_bits = _bytes_to_bits(bytes([0x01]), 8)
    proto_bits = _bytes_to_bits(bytes([0x01]), 8)
    padding = [0] * 208
    return id_bits + id_bits + id_bits + version_bits + proto_bits + crc_bits + padding


def _decode_payload_1024(bits: list[int]) -> bytes:
    """
    Extract 32-byte short_id from 1024 decoded bits.
    Majority vote across three 256-bit copies at positions [0:256], [256:512], [512:768].
    """
    assert len(bits) == 1024, f"Expected 1024 bits, got {len(bits)}"
    c1, c2, c3 = bits[0:256], bits[256:512], bits[512:768]
    voted = [1 if c1[i] + c2[i] + c3[i] >= 2 else 0 for i in range(256)]
    recovered = _bits_to_bytes(voted)  # 32 bytes

    # validate CRC; warn on mismatch (don't hard-fail — noise may corrupt CRC region too)
    crc_bits = bits[784:816]
    decoded_crc = int("".join(str(b) for b in crc_bits), 2)
    expected_crc = zlib.crc32(recovered) & 0xFFFFFFFF
    if decoded_crc != expected_crc:
        print(f"  [ChunkySeal] CRC mismatch: decoded={decoded_crc:#010x} expected={expected_crc:#010x}")

    return recovered


class VideoSealWatermarkService(WatermarkServiceInterface):
    def __init__(self, model_card: str, payload_bits: int = 96, model_bits: int = 96) -> None:
        self._model_card = model_card
        self._payload_bits = payload_bits
        self._model_bits = model_bits

    @property
    def payload_bytes(self) -> int:
        return self._payload_bits // 8

    @property
    def short_id_bytes(self) -> int:
        """Bytes of meaningful short_id this model embeds/extracts."""
        if self._model_bits == 1024:
            return 32  # ChunkySeal: full SHA-256, extracted via majority vote
        return self._payload_bits // 8

    # MPS per-chunk limit: ~30 frames at 854×480 float32 ≈ 140 MB, safe headroom
    _MPS_CHUNK_FRAMES = 30

    def embed(self, video_path: Path, payload: bytes) -> Path:
        t0 = time.perf_counter()
        model = _get_model(self._model_card)

        frames_np, fps, width, height = _read_video(video_path)

        if self._model_bits == 1024:
            # ChunkySeal: build structured 1024-bit payload from 32-byte short_id
            msg_bits = _build_payload_1024(payload)
        else:
            msg_bits = _bytes_to_bits(payload, self._payload_bits)
            if self._model_bits > self._payload_bits:
                msg_bits = msg_bits + [0] * (self._model_bits - self._payload_bits)

        msgs_cpu = torch.tensor(msg_bits, dtype=torch.float32).unsqueeze(0)  # (1, model_bits)

        watermarked_np = np.empty_like(frames_np)
        chunk = self._MPS_CHUNK_FRAMES
        total = len(frames_np)

        for start in range(0, total, chunk):
            end = min(start + chunk, total)
            batch = torch.from_numpy(frames_np[start:end]).float() / 255.0
            batch = batch.permute(0, 3, 1, 2).to(_DEVICE)
            msgs = msgs_cpu.to(_DEVICE)
            with torch.no_grad():
                out = model.embed(batch, msgs, is_video=True)
            wm = out["imgs_w"].permute(0, 2, 3, 1).cpu().numpy()
            watermarked_np[start:end] = (wm * 255).clip(0, 255).astype(np.uint8)

        out_path = video_path.parent / (video_path.stem + "_wm" + video_path.suffix)
        _write_video(out_path, watermarked_np, fps, width, height)

        elapsed = time.perf_counter() - t0
        print(f"  [VideoSeal] embed {total} frames ({chunk}-frame chunks) → {elapsed:.3f}s ({_DEVICE})")
        return out_path

    def decode(self, video_path: Path) -> bytes:
        t0 = time.perf_counter()
        model = _get_model(self._model_card)

        frames_np, _, _, _ = _read_video(video_path)
        chunk = self._MPS_CHUNK_FRAMES
        total = len(frames_np)
        all_bits: list[list[int]] = []

        for start in range(0, total, chunk):
            end = min(start + chunk, total)
            batch = torch.from_numpy(frames_np[start:end]).float() / 255.0
            batch = batch.permute(0, 3, 1, 2).to(_DEVICE)
            with torch.no_grad():
                out = model.extract_message(batch)
            raw = out.squeeze(0).cpu()
            bits = raw.int().tolist() if raw.dtype == torch.bool else raw.numpy().round().astype(int).tolist()
            all_bits.append(bits[:self._model_bits])

        # majority vote across all chunks (operates on model_bits, not payload_bits)
        n_chunks = len(all_bits)
        voted = [
            1 if sum(cb[i] for cb in all_bits) > n_chunks / 2 else 0
            for i in range(self._model_bits)
        ]

        elapsed = time.perf_counter() - t0
        print(f"  [VideoSeal] decode {total} frames ({chunk}-frame chunks, majority vote) → {elapsed:.3f}s ({_DEVICE})")

        if self._model_bits == 1024:
            return _decode_payload_1024(voted)
        return _bits_to_bytes(voted[:self._payload_bits])


def _read_video(path: Path) -> tuple[np.ndarray, float, int, int]:
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    cap.release()
    return np.stack(frames, axis=0), fps, width, height


def _write_video(path: Path, frames: np.ndarray, fps: float, width: int, height: int) -> None:
    # H.264 CRF=17 (near-lossless) — VideoSeal trained with H.264 augmentation
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "pipe:0",
        "-vcodec", "libx264", "-crf", "17", "-preset", "fast",
        "-pix_fmt", "yuv420p",
        str(path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for frame in frames:
        proc.stdin.write(frame.astype(np.uint8).tobytes())
    proc.stdin.close()
    proc.wait()


def _bytes_to_bits(data: bytes, total_bits: int) -> list[int]:
    bits = []
    for byte in data:
        for i in range(7, -1, -1):
            bits.append((byte >> i) & 1)
    if len(bits) < total_bits:
        bits.extend([0] * (total_bits - len(bits)))
    return bits[:total_bits]


def _bits_to_bytes(bits: list[int]) -> bytes:
    result = []
    for i in range(0, len(bits), 8):
        chunk = bits[i:i + 8]
        if len(chunk) < 8:
            chunk.extend([0] * (8 - len(chunk)))
        result.append(int("".join(str(b) for b in chunk), 2))
    return bytes(result)
