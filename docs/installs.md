# 安裝紀錄

### 2026-05-18｜Python venv
- **What**: 專案隔離虛擬環境
- **Where**: /Users/lee/Desktop/專案新架構/venv/
- **Install**: `python3 -m venv venv && source venv/bin/activate`
- **Uninstall**: `rm -rf venv/`
- **Notes**: Python 3.13.12

### 2026-05-18｜pip 套件（批次）
- **What**: 所有 pipeline 依賴套件
- **Where**: venv/lib/python3.13/site-packages/
- **Install**: `pip install -r requirements.txt`
- **Uninstall**: `pip uninstall -r requirements.txt -y`
- **Notes**: 詳見 requirements.txt

### 2026-05-18｜Kubo (IPFS)
- **What**: IPFS 節點執行環境，5 個本機 daemon
- **Where**: /opt/homebrew/bin/ipfs
- **Install**: `brew install ipfs`
- **Uninstall**: `brew uninstall ipfs`
- **Notes**: 節點設定在 ipfs_nodes/node{0-4}/, port 5001-5005

### 2026-05-18｜VideoSeal (Meta)
- **What**: 影片浮水印嵌入/解碼模型
- **Where**: venv/lib/python3.13/site-packages/videoseal/
- **Install**: `pip install git+https://github.com/facebookresearch/videoseal.git`
- **Uninstall**: `pip uninstall videoseal -y`
- **Notes**: 需要 torch，使用 CPU 推論
