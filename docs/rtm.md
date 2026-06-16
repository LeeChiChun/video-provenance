# Requirements Traceability Matrix (RTM)

| 需求 ID | 需求描述 | 所屬子系統 | 設計文件 | 實作檔案 | 測試案例 ID |
|---------|----------|------------|----------|----------|-------------|
| REQ-U01 | 計算 SHA-256 前 16 bytes 為 short_id | CryptoService | architecture.md | services/crypto.py | TC-U01 |
| REQ-U02 | VideoSeal 嵌入 short_id 到影片 | WatermarkService | architecture.md | services/watermark.py | TC-U02 |
| REQ-U03 | AES-256-GCM 加密原始影片 | CryptoService | architecture.md | services/crypto.py | TC-U03 |
| REQ-U04 | zfec (k=3,n=5) 對密文做 erasure coding | ErasureService | architecture.md | services/erasure.py | TC-U04 |
| REQ-U05 | pyshamir (t=3,n=5) 拆分金鑰 | SecretSharingService | architecture.md | services/secret_sharing.py | TC-U05 |
| REQ-U06 | 上傳 (data_shard_i, key_share_i) 至 5 個 IPFS 節點 | IPFSFoundation | architecture.md | src/foundation/ipfs_client.py | TC-U06 |
| REQ-U07 | short_id → [CID_1..CID_5] 寫入 lookup table | LookupFoundation | architecture.md | src/foundation/lookup_store.py | TC-U07 |
| REQ-V01 | VideoSeal 解碼浮水印取 short_id（Hamming ≤ 5） | WatermarkService | architecture.md | services/watermark.py | TC-V01 |
| REQ-V02 | 查 lookup table 取 CID 列表 | LookupFoundation | architecture.md | src/foundation/lookup_store.py | TC-V02 |
| REQ-V03 | 從任意 3 個節點下載 shard | IPFSFoundation | architecture.md | src/foundation/ipfs_client.py | TC-V03 |
| REQ-V04 | pyshamir 從 3 個 key share 重建金鑰 | SecretSharingService | architecture.md | services/secret_sharing.py | TC-V04 |
| REQ-V05 | zfec 從 3 個 data shard 重建密文 | ErasureService | architecture.md | services/erasure.py | TC-V05 |
| REQ-V06 | AES-256-GCM 解密重建原始影片 | CryptoService | architecture.md | services/crypto.py | TC-V06 |
| REQ-V07 | pHash 逐幀比對，標記超過門檻的幀 | ComparisonService | architecture.md | services/comparison.py | TC-V07 |
| REQ-V08 | 計算整體 SSIM | ComparisonService | architecture.md | services/comparison.py | TC-V08 |
| REQ-V09 | 輸出驗證狀態（真實/不確定）與比對報告 | VerifyController | architecture.md | src/control/verify_controller.py | TC-V09 |
| REQ-A01 | H.264 重編碼 CRF=23/28/35 | AttackController | architecture.md | attack/attacker.py | TC-A01 |
| REQ-A02 | 裁切畫面 10%/20% | AttackController | architecture.md | attack/attacker.py | TC-A02 |
| REQ-A03 | 旋轉 ±5°/±15° | AttackController | architecture.md | attack/attacker.py | TC-A03 |
| REQ-A04 | Gaussian noise σ=5/σ=15 | AttackController | architecture.md | attack/attacker.py | TC-A04 |
| REQ-A05 | 手動篡改：指定區段替換 | AttackController | architecture.md | attack/attacker.py | TC-A05 |
| REQ-B01 | 自動跑所有攻擊組合的完整 upload+verify | BenchmarkRunner | architecture.md | benchmark/runner.py | TC-B01 |
| REQ-B02 | 收集所有指定效能數據 | BenchmarkRunner | architecture.md | benchmark/runner.py | TC-B02 |
| REQ-B03 | 輸出 results/results.json | BenchmarkRunner | architecture.md | benchmark/runner.py | TC-B03 |
| REQ-I01 | 5 個獨立 IPFS Kubo 節點，API port 5001-5005 | IPFSFoundation | architecture.md | ipfs_nodes/manage.sh | TC-I01 |
| REQ-C01 | 所有可調參數集中於 config.yaml | — | — | config.yaml | — |
