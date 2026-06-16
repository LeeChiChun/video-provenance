import subprocess
import time
from pathlib import Path

import cv2
import numpy as np


class Attacker:
    def h264_reencode(self, video_path: Path, crf: int) -> Path:
        out = video_path.parent / f"{video_path.stem}_crf{crf}.mp4"
        t0 = time.perf_counter()
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(video_path), "-c:v", "libx264", "-crf", str(crf),
             "-preset", "medium", "-an", str(out)],
            check=True, capture_output=True,
        )
        print(f"  [attack] h264 CRF={crf} → {time.perf_counter()-t0:.3f}s")
        return out

    def crop(self, video_path: Path, ratio: float) -> Path:
        out = video_path.parent / f"{video_path.stem}_crop{int(ratio*100)}.mp4"
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        dx = int(w * ratio / 2)
        dy = int(h * ratio / 2)
        new_w, new_h = w - 2 * dx, h - 2 * dy
        writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (new_w, new_h))
        t0 = time.perf_counter()
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            writer.write(frame[dy:dy + new_h, dx:dx + new_w])
        cap.release()
        writer.release()
        print(f"  [attack] crop {ratio*100:.0f}% → {time.perf_counter()-t0:.3f}s")
        return out

    def rotate(self, video_path: Path, degrees: float) -> Path:
        out = video_path.parent / f"{video_path.stem}_rot{degrees:.0f}.mp4"
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, degrees, 1.0)
        writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        t0 = time.perf_counter()
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            writer.write(cv2.warpAffine(frame, M, (w, h)))
        cap.release()
        writer.release()
        print(f"  [attack] rotate {degrees}° → {time.perf_counter()-t0:.3f}s")
        return out

    def gaussian_noise(self, video_path: Path, sigma: float) -> Path:
        out = video_path.parent / f"{video_path.stem}_noise{sigma:.0f}.mp4"
        cap = cv2.VideoCapture(str(video_path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        t0 = time.perf_counter()
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            noise = np.random.normal(0, sigma, frame.shape).astype(np.int16)
            noisy = np.clip(frame.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            writer.write(noisy)
        cap.release()
        writer.release()
        print(f"  [attack] gaussian σ={sigma} → {time.perf_counter()-t0:.3f}s")
        return out

    def tamper_segment(
        self,
        video_path: Path,
        replacement_path: Path,
        start_sec: float,
        end_sec: float,
    ) -> Path:
        out = video_path.parent / f"{video_path.stem}_tampered.mp4"
        cap_orig = cv2.VideoCapture(str(video_path))
        cap_repl = cv2.VideoCapture(str(replacement_path))
        fps = cap_orig.get(cv2.CAP_PROP_FPS)
        w = int(cap_orig.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap_orig.get(cv2.CAP_PROP_FRAME_HEIGHT))
        writer = cv2.VideoWriter(str(out), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        t0 = time.perf_counter()
        frame_idx = 0
        while True:
            ret, frame = cap_orig.read()
            if not ret:
                break
            current_sec = frame_idx / fps
            if start_sec <= current_sec < end_sec:
                ret2, rep_frame = cap_repl.read()
                if ret2:
                    frame = cv2.resize(rep_frame, (w, h))
            writer.write(frame)
            frame_idx += 1
        cap_orig.release()
        cap_repl.release()
        writer.release()
        print(f"  [attack] tamper {start_sec}-{end_sec}s → {time.perf_counter()-t0:.3f}s")
        return out
