"""huirec — Recommendation engine của B.

Artefact đầu ra:
- huirec/segments.json        : định nghĩa phân khúc người dùng
- huirec/topk_cache.parquet   : top-K dây hụi cho từng user (Bước 4.7)

Phải hiện thực `api.contracts.RecEngineProtocol` để C cắm vào ở Phase 5.5.
"""

__version__ = "0.0.1"
