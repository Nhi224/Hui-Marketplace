"""Tải cấu hình chính sách từ policy.yaml (một nguồn sự thật duy nhất)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "policy.yaml"


@lru_cache(maxsize=4)
def load_policy(path: str | Path | None = None) -> dict[str, Any]:
    """Đọc và cache file policy.yaml."""
    policy_path = Path(path) if path is not None else DEFAULT_POLICY_PATH
    with policy_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)
