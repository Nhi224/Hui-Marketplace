"""Bước 2.4 — Đặc trưng rủi ro (A). Xuất `data/processed/risk_features.parquet`.

    python -m huiscore.build_features

Cột: user_id, 8 đặc trưng (huiscore.features.FEATURES, chỉ từ tháng 1–12), n_payment_periods (cho luật THIN_FILE),
default (nhãn L8, chỉ từ tháng 13–24). Giá trị không tính được để NaN (bin "missing" ở 3.2), KHÔNG điền 0.
Winsorize p1–p99 KHÔNG làm ở đây: fit trên tập train ở Bước 3.1 (policy.yaml › preprocess.winsorize_fit_on).
Không có cột nhạy cảm (tuổi, giới tính, vùng miền) và không có cột ẩn của bộ sinh (archetype, r_u, p_true).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from huiscore.config import load_policy
from huiscore.features import FEATURES, default_label, risk_features

ROOT = Path(__file__).resolve().parent.parent
COLUMNS = ["user_id", *FEATURES, "n_payment_periods", "default"]


def build(P: dict[str, Any], raw: Path = ROOT / "data" / "raw") -> pd.DataFrame:
    users = pd.read_parquet(raw / "users.parquet")
    payments = pd.read_parquet(raw / "payments_monthly.parquet")
    X = risk_features(users, payments, P)
    y = default_label(payments, P).reindex(X["user_id"]).fillna(0).astype(int).to_numpy()
    out = X.assign(default=y)[COLUMNS].sort_values("user_id").reset_index(drop=True)
    banned = set(P["preprocess"]["excluded_features"]) | {"archetype", "r_u", "p_true"}
    assert not banned & set(out.columns), banned & set(out.columns)
    return out


if __name__ == "__main__":
    P = load_policy()
    df = build(P)
    dst = ROOT / "data" / "processed"
    dst.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dst / "risk_features.parquet", index=False)
    print(f"[2.4] risk_features: {len(df)} dòng, {df.shape[1]} cột, vỡ hụi {df['default'].mean():.2%}, "
          f"NaN theo cột {df.isna().sum()[lambda s: s > 0].to_dict()} → {dst / 'risk_features.parquet'}")
