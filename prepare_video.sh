#!/bin/bash
# 將 IMG_7562拷貝.MOV 轉為 480p/30s 測試影片
set -euo pipefail

INPUT="IMG_7562拷貝.MOV"
OUTPUT="test_videos/sample_480p.mp4"

mkdir -p test_videos

if [ ! -f "$INPUT" ]; then
    echo "ERROR: $INPUT not found in $(pwd)"
    exit 1
fi

echo "Converting $INPUT → $OUTPUT (480p, 30s loop)..."
ffmpeg -y \
    -stream_loop -1 -i "$INPUT" \
    -t 30 \
    -vf "scale=854:480:force_original_aspect_ratio=decrease,pad=854:480:(ow-iw)/2:(oh-ih)/2" \
    -c:v libx264 -crf 20 -preset fast \
    -an \
    "$OUTPUT"

echo "Done: $(du -h $OUTPUT)"
