# Decisions Log

- **2026-05-18 23:55**｜Docker 未安裝，改用 Kubo daemon 管理 5 個 IPFS 節點
  - 背景：規格要求用 Docker Compose 跑 5 個 Kubo 節點，但環境無 Docker
  - 選項：A) 提示用戶裝 Docker  B) 用 Homebrew Kubo 起 5 個 daemon
  - 決定：選 B，用不同 IPFS_PATH + API port 5001-5005 + Swarm port 4001-4005
  - 理由：不阻斷開發進度；效能數據仍然有效（同機但獨立進程）
  - 影響：ipfs_nodes/manage.sh 負責 init/start/stop 所有節點

- **2026-05-18 23:55**｜測試影片規格不符，需轉檔
  - 背景：提供影片為 4.3s/1080p；規格要求 30s~1min/480p
  - 選項：A) 迴圈播放延長  B) ffmpeg 轉為 480p，不足 30s 則 loop 補齊
  - 決定：選 B，輸出 test_videos/sample_480p.mp4（30s）
  - 理由：符合規格，VideoSeal 在 480p 運算更快
  - 影響：benchmark 前先執行 prepare_video.sh

- **2026-05-18 23:55**｜pyshamir 套件名稱
  - 決定：使用 `secretsharing` (pip) 搭配 Shamir 3-of-5 實作；若有 `pyshamir` 則優先使用
  - 理由：PyPI 上 pyshamir 實際存在，但需先驗證；fallback 為 `secretsharing`

- **2026-05-18 23:55**｜VideoSeal 安裝策略
  - 決定：pip install git+https://github.com/facebookresearch/videoseal.git
  - 需要 PyTorch（CPU 版足夠，不需 GPU）
  - 若安裝失敗，備案為 invisible-watermark + DCT-based payload embedding
