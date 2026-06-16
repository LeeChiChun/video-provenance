# Windows 環境建置指南

## 系統需求

| 項目 | 最低需求 |
|------|---------|
| OS | Windows 10/11 64-bit |
| Python | 3.11（推薦）或 3.12 |
| RAM | 16 GB（model 推理需要）|
| 磁碟 | 10 GB 可用空間 |
| GPU | 可選：CUDA 12.x（若有 NVIDIA GPU）|

> **注意**：Apple MPS 後端僅 macOS 可用。Windows 上 PyTorch 自動降回 CPU 或 CUDA。

---

## 步驟一：安裝 Python

從 [python.org](https://www.python.org/downloads/) 下載 **Python 3.11.x**（3.13 在 Windows 上 av 套件有相容問題）。

安裝時勾選 **Add Python to PATH**。

---

## 步驟二：安裝 FFmpeg

1. 從 [ffmpeg.org](https://ffmpeg.org/download.html) 下載 Windows build（BtbN 或 gyan.dev 版本）
2. 解壓到 `C:\ffmpeg\`
3. 將 `C:\ffmpeg\bin` 加入系統 PATH

驗證：
```cmd
ffmpeg -version
```

---

## 步驟三：安裝 Docker Desktop

從 [docker.com](https://www.docker.com/products/docker-desktop/) 下載安裝。

用於跑 5 個 Kubo IPFS 節點（見步驟六）。

---

## 步驟四：建立虛擬環境

```cmd
cd C:\path\to\專案新架構
python -m venv venv
venv\Scripts\activate
```

---

## 步驟五：安裝相依套件

```cmd
pip install -r requirements.txt
```

VideoSeal 需從 patched 版本安裝（已修正 decord → opencv）：

```cmd
git clone https://github.com/facebookresearch/videoseal /tmp/videoseal
# 手動替換 /tmp/videoseal/videoseal/data/loader.py 中的 decord import（參考 docs/decisions.md）
pip install /tmp/videoseal --no-deps
pip install av pycocotools
```

---

## 步驟六：啟動 IPFS 節點

使用 Docker Compose 啟動 5 個 Kubo 節點：

```cmd
cd ipfs_nodes
docker compose up -d
```

驗證（等待 10 秒後）：
```cmd
curl http://127.0.0.1:5001/api/v0/id
curl http://127.0.0.1:5002/api/v0/id
# ... 以此類推 5001~5005
```

> **注意**：若無 Docker，也可以手動安裝 5 個 Kubo binary 並分別用不同 port 啟動（參考 `ipfs_nodes/manage.sh`，改為 `.bat` 版本）。

---

## 步驟七：初始化 routing.json

```cmd
echo {} > routing.json
```

---

## 步驟八：執行上傳與驗證

```cmd
venv\Scripts\activate
python upload.py test_videos\sample_480p.mp4
python verify.py test_videos\sample_480p_wm.mp4
```

---

## 環境變數清單

| 變數名稱 | 用途 | 必填 |
|---------|------|------|
| `HF_TOKEN` | HuggingFace access token，下載 ChunkySeal 模型時需要 | **是** |
| `IPFS_NODE_0` | 節點 0 API URL | 否（預設 `http://127.0.0.1:5001`）|
| `TORCH_DEVICE` | 強制指定裝置 | 否（自動偵測 CUDA/CPU）|

### 設定 HF_TOKEN

```cmd
set HF_TOKEN=你的token
```

Token 取得方式：https://huggingface.co/settings/tokens（需登入 HuggingFace，建立 Read 權限的 token）

> **注意**：此環境變數僅在當前 CMD 視窗有效。若要永久設定，請至「系統內容 → 進階 → 環境變數」新增。

---

## 常見問題

**Q: `torch.backends.mps` 在 Windows 報錯**  
A: 正常，MPS 僅 macOS。Windows 自動用 CPU（較慢但功能完整）。

**Q: `zfec` 安裝失敗**  
A: 需要 C compiler。安裝 [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)，勾選 "C++ build tools"。

**Q: `pycocotools` 安裝失敗**  
A: 同上，需要 C compiler。或改用 `pip install pycocotools-windows`。

**Q: IPFS 節點連不上**  
A: 確認 Docker 已啟動，且 port 5001~5005 未被佔用。
