# System Architecture

## 子系統清單（7個）

| 子系統 | 職責 |
|--------|------|
| WatermarkService | VideoSeal 浮水印嵌入/解碼 |
| CryptoService | AES-256-GCM 加密/解密 |
| ErasureService | zfec (k=3,n=5) 編碼/解碼 |
| SecretSharingService | pyshamir (t=3,n=5) 金鑰拆分/重建 |
| IPFSFoundation | 5 個節點上傳/下載 shard |
| LookupFoundation | short_id → CID[] 查詢表 (JSON) |
| ComparisonService | pHash 逐幀 + SSIM 比對 |

## PCMEF 層對應

```
Presentation   cli.py                      # 指令入口
Control        UploadController            # 協調上傳流程
               VerifyController            # 協調驗證流程
               AttackController            # 執行攻擊
               BenchmarkRunner             # 跑基準測試
Mediator       PipelineState               # 快取中間產物，timing 累計
Entity         Video, Shard, WatermarkPayload, ShardBundle
Foundation     IPFSClient, LookupStore
```

## 介面定義（Control ↔ Services）

所有 Service 均透過 ABC interface 注入：

```python
class WatermarkServiceInterface(ABC):
    def embed(self, video_path: Path, payload: bytes) -> Path: ...
    def decode(self, video_path: Path) -> bytes: ...

class CryptoServiceInterface(ABC):
    def encrypt(self, data: bytes) -> tuple[bytes, bytes]: ...   # (ciphertext, key)
    def decrypt(self, ciphertext: bytes, key: bytes) -> bytes: ...

class ErasureServiceInterface(ABC):
    def encode(self, data: bytes) -> list[bytes]: ...            # n=5 shards
    def decode(self, shards: list[bytes]) -> bytes: ...          # any k=3

class SecretSharingServiceInterface(ABC):
    def split(self, secret: bytes) -> list[bytes]: ...           # n=5 shares
    def combine(self, shares: list[bytes]) -> bytes: ...         # any t=3

class ComparisonServiceInterface(ABC):
    def phash_compare(self, v1: Path, v2: Path) -> dict: ...
    def ssim_compare(self, v1: Path, v2: Path) -> float: ...
```

## 子系統依賴圖 (Mermaid)

```mermaid
graph TD
    CLI[Presentation: CLI] --> UC[Control: UploadController]
    CLI --> VC[Control: VerifyController]
    CLI --> AC[Control: AttackController]
    CLI --> BR[Control: BenchmarkRunner]

    UC --> PS[Mediator: PipelineState]
    VC --> PS

    UC --> WS[WatermarkService]
    UC --> CS[CryptoService]
    UC --> ES[ErasureService]
    UC --> SS[SecretSharingService]
    UC --> IF[Foundation: IPFSClient]
    UC --> LS[Foundation: LookupStore]

    VC --> WS
    VC --> CS
    VC --> ES
    VC --> SS
    VC --> IF
    VC --> LS
    VC --> CMP[ComparisonService]

    BR --> UC
    BR --> VC
    BR --> AC
```

## 關係強度決策

- Control → Service: **Dependency**（方法參數注入）
- Control → Foundation: **Dependency**（constructor DI）
- Entity 物件之間: **Aggregation**（ShardBundle has-a Shard[]）
- Foundation → IPFS HTTP API: **Dependency**（偶爾呼叫）
