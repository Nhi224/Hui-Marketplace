"""Nạp policy.yaml (một nguồn sự thật) và kiểm tra theo models.PolicyConfig. [AB-mới, thay config.py thử của C]"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from models import PolicyConfig

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "policy.yaml"


@lru_cache(maxsize=4)
def _load(path: str) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    PolicyConfig.model_validate(raw)  # sai khóa / sai miền → lỗi ngay khi khởi động
    return raw


def load_policy(path: str | Path | None = None) -> dict[str, Any]:
    """Trả dict đã kiểm tra lược đồ. Code đọc theo khóa Lộ trình 1.3: P["scale"]["A"], P["threshold"]["B0"], ..."""
    return _load(str(Path(path) if path is not None else DEFAULT_POLICY_PATH))
