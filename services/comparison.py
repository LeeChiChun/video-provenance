import time
from pathlib import Path

import cv2
import imagehash
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity

from .interfaces import ComparisonServiceInterface


class PHashSSIMComparisonService(ComparisonServiceInterface):
    def phash_compare(self, original: Path, target: Path, threshold: int) -> dict:
        t0 = time.perf_counter()
        orig_frames = _extract_frames(original)
        tgt_frames = _extract_frames(target)

        n = min(len(orig_frames), len(tgt_frames))
        distances = []
        tampered = []

        for i in range(n):
            h1 = imagehash.phash(Image.fromarray(orig_frames[i]))
            h2 = imagehash.phash(Image.fromarray(tgt_frames[i]))
            dist = h1 - h2
            distances.append(dist)
            if dist > threshold:
                tampered.append({"frame_index": i, "hamming_distance": dist})

        elapsed = time.perf_counter() - t0
        print(f"  [pHash] {n} frames compared → {elapsed:.3f}s, tampered={len(tampered)}")
        return {
            "distances": distances,
            "tampered_frames": tampered,
            "frame_count": n,
        }

    def ssim_compare(self, original: Path, target: Path) -> float:
        t0 = time.perf_counter()
        orig_frames = _extract_frames(original)
        tgt_frames = _extract_frames(target)

        n = min(len(orig_frames), len(tgt_frames))
        scores = []
        for i in range(n):
            o = cv2.cvtColor(orig_frames[i], cv2.COLOR_RGB2GRAY)
            t_ = cv2.cvtColor(tgt_frames[i], cv2.COLOR_RGB2GRAY)
            # resize target to match original if needed
            if o.shape != t_.shape:
                t_ = cv2.resize(t_, (o.shape[1], o.shape[0]))
            score, _ = structural_similarity(o, t_, full=True)
            scores.append(score)

        ssim = float(np.mean(scores)) if scores else 0.0
        elapsed = time.perf_counter() - t0
        print(f"  [SSIM] {n} frames → score={ssim:.4f} ({elapsed:.3f}s)")
        return ssim


def _extract_frames(path: Path) -> list[np.ndarray]:
    cap = cv2.VideoCapture(str(path))
    frames = []
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    cap.release()
    return frames
