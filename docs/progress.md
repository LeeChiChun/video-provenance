# Progress Tracker

**Project**: 影片真實性驗證 Pipeline（VideoSeal + AES + zfec + IPFS）
**Last updated**: 2026-05-18 23:55
**Current focus**: Step 8 — 整合測試 + 試跑 upload pipeline
**Resume point**: 試跑 `python -m src.presentation.cli upload test_videos/sample_480p.mp4`（需 IPFS 啟動），觀察 VideoSeal embed 時間，視情況進行 benchmark run

## Step 進度

| Step | 子任務狀態 | Status | Notes |
|------|------------|--------|-------|
| 0. Bootstrap | venv✅ dirs✅ docs✅ | ✅ Done | 2026-05-18 |
| 1. Import SRS | 1.1✅ 1.2✅ 1.3⏸ | ✅ Done | SRS 已從用戶規格轉換 |
| 2. Subsystem Split | 2.1✅ 2.2✅ 2.3✅ 2.4✅ 2.5✅ 2.6✅ | ✅ Done | 見 architecture.md |
| 3. RTM | 3.1✅ 3.2✅ | ✅ Done | 見 rtm.md |
| 4. Cross-validate | - | ✅ Done | |
| 5. JSON output | - | ⏸ Pending | |
| 6. UI Guide | - | ⏸ N/A | CLI 專案跳過 |
| 7. Unit Tests + Impl | All layers✅ 32 tests✅ | ✅ Done | 全層實作完成，32 tests pass |
| 8. Integration | - | ⏸ Pending | |

## Token 使用紀錄

- 本 session 開始時 token 估計：~30%
- 中斷原因：-

## 已完成的關鍵產出

- docs/architecture.md
- docs/rtm.md
- docs/decisions.md
- .gitignore, venv/

## 待解決問題

- Docker 未安裝 → 用 Kubo homebrew 跑 5 個 daemon（見 decisions.md）
- 測試影片 4.3s/1080p → 轉檔為 480p/30s 測試用（見 decisions.md）

## 決策紀錄索引

詳見 `docs/decisions.md`。
