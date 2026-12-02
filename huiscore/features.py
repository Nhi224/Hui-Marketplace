"""
Phase 2 · Bước 2.4 (Người A): Tạo 8 đặc trưng rủi ro từ cửa sổ quan sát W_obs = [1, 12]
và gắn nhãn vỡ nợ từ W_label = [13, 24].

Nguyên tắc chống leakage:
- Mọi đặc trưng chỉ sử dụng thông tin trong obs_window [1, 12].
- Giá trị thiếu inflow giữ nguyên là NaN (không thay bằng 0) để OptimalBinning đưa vào bin Missing.
- Không sử dụng tuổi, giới tính, vùng miền.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from huiscore.config import load_policy
from huiscore.data_quality import compute_default_labels

RISK_FEATURE_COLS: tuple[str, ...] = (
    "on_time_rate_s",
    "max_days_late_12m",
    "n_missed_12m",
    "log_inflow",
    "inflow_cv",
    "burden_ratio",
    "buffer_months",
    "tenure_months",
)


def compute_risk_features(
    users_df: pd.DataFrame,
    payments_df: pd.DataFrame,
    policy: dict[str, Any] | None = None,
    include_label: bool = True,
) -> pd.DataFrame:
    """
    Tính bảng đặc trưng rủi ro cho toàn bộ người dùng.
    Hàm thuần từ (users_df, payments_df), dùng được cả khi train và khi inference.
    """
    cfg = policy if policy is not None else load_policy()
    obs_start, obs_end = cfg["label"]["obs_window"]
    alpha_b = float(cfg["features"]["beta_smoothing"]["alpha"])
    beta_b = float(cfg["features"]["beta_smoothing"]["beta"])
    cap_burden = float(cfg["features"]["caps"]["burden_ratio"])
    cap_buffer = float(cfg["features"]["caps"]["buffer_months"])
    eps = float(cfg["features"]["eps"])

    obs = payments_df[payments_df["month"].between(obs_start, obs_end)].copy()
    obs["is_on_time"] = (obs["status"] == "on_time").astype(np.int64)
    obs["is_missed"] = (obs["status"] == "missed").astype(np.int64)

    agg = (
        obs.groupby("user_id", sort=True)
        .agg(
            n_periods=("month", "count"),
            n_on_time=("is_on_time", "sum"),
            max_days_late_12m=("days_late", "max"),
            n_missed_12m=("is_missed", "sum"),
            inflow_mean=("inflow_month", "mean"),
            inflow_sd=("inflow_month", "std"),
        )
        .reset_index()
    )

    df = users_df[
        ["user_id", "tenure_months", "ekyc_level", "inflow_month_avg", "obligations_month", "balance_avg"]
    ].merge(agg, on="user_id", how="left")

    df["n_periods"] = df["n_periods"].fillna(0).astype(np.int64)
    df["n_on_time"] = df["n_on_time"].fillna(0).astype(np.int64)
    df["max_days_late_12m"] = df["max_days_late_12m"].fillna(0).astype(float)
    df["n_missed_12m"] = df["n_missed_12m"].fillna(0).astype(float)

    # 1. on_time_rate_s (Beta smoothing)
    df["on_time_rate_s"] = (df["n_on_time"] + alpha_b) / (df["n_periods"] + alpha_b + beta_b)

    # 4. log_inflow (giữ NaN nếu thiếu inflow)
    inflow_avg = df["inflow_month_avg"].to_numpy(dtype=float, na_value=np.nan)
    valid_inflow_avg = ~np.isnan(inflow_avg)
    safe_inflow_avg = np.where(valid_inflow_avg, np.maximum(inflow_avg, 0.0), 0.0)
    df["log_inflow"] = np.where(valid_inflow_avg, np.log(safe_inflow_avg + 1.0), np.nan)

    # 5. inflow_cv (giữ NaN nếu thiếu inflow; 0.0 nếu chỉ có 1 kỳ hợp lệ)
    inflow_mean = df["inflow_mean"].to_numpy(dtype=float, na_value=np.nan)
    inflow_sd = df["inflow_sd"].to_numpy(dtype=float, na_value=np.nan)
    n_periods_arr = df["n_periods"].to_numpy(dtype=np.int64)
    has_inflow = (~np.isnan(inflow_mean)) & (inflow_mean > 0.0)
    safe_mean = np.where(has_inflow, inflow_mean, 1.0)
    safe_sd = np.where(np.isnan(inflow_sd), 0.0, inflow_sd)
    df["inflow_cv"] = np.where(
        has_inflow,
        np.where(n_periods_arr > 1, safe_sd / safe_mean, 0.0),
        np.nan,
    )

    # 6. burden_ratio (giữ NaN nếu thiếu inflow; cắt trần ở 3)
    oblig = df["obligations_month"].to_numpy(dtype=float, na_value=0.0)
    df["burden_ratio"] = np.where(
        valid_inflow_avg,
        np.minimum(oblig / (safe_inflow_avg + eps), cap_burden),
        np.nan,
    )

    # 7. buffer_months (xử lý an toàn obligations == 0 bằng +eps, cắt trần ở 12)
    balance = df["balance_avg"].to_numpy(dtype=float, na_value=0.0)
    df["buffer_months"] = np.minimum(balance / (np.maximum(oblig, 0.0) + eps), cap_buffer)

    # 8. tenure_months
    df["tenure_months"] = df["tenure_months"].astype(float)

    # Bảo đảm không có giá trị Inf trong toàn bộ đặc trưng
    for col in RISK_FEATURE_COLS:
        assert not np.isinf(df[col].dropna()).any(), f"Phát hiện Inf ở đặc trưng {col}"

    out_cols = ["user_id", *RISK_FEATURE_COLS, "n_periods"]
    out = df[out_cols].copy()

    if include_label:
        labels = compute_default_labels(payments_df, cfg).reset_index()
        out = out.merge(labels, on="user_id", how="inner")

    return out


def build_and_save_risk_features(
    raw_dir: str | Path = "data/raw",
    processed_dir: str | Path = "data/processed",
    policy_path: str | Path | None = None,
) -> pd.DataFrame:
    """Đọc dữ liệu thô, tính đặc trưng rủi ro và lưu data/processed/risk_features.parquet."""
    policy = load_policy(policy_path)
    raw_path = Path(raw_dir)
    users_df = pd.read_parquet(raw_path / "users.parquet")
    payments_df = pd.read_parquet(raw_path / "payments_monthly.parquet")

    feat_df = compute_risk_features(users_df, payments_df, policy=policy, include_label=True)

    proc_path = Path(processed_dir)
    proc_path.mkdir(parents=True, exist_ok=True)
    feat_df.to_parquet(proc_path / "risk_features.parquet", index=False)
    return feat_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Tính 8 đặc trưng rủi ro từ W_obs (Bước 2.4).")
    parser.add_argument("--raw-dir", type=str, default="data/raw")
    parser.add_argument("--processed-dir", type=str, default="data/processed")
    args = parser.parse_args()

    df = build_and_save_risk_features(raw_dir=args.raw_dir, processed_dir=args.processed_dir)
    print(
        f"[2.4] Đã lưu data/processed/risk_features.parquet: {len(df)} dòng, "
        f"{len(RISK_FEATURE_COLS)} đặc trưng, default_rate={df['default'].mean():.4f}."
    )


if __name__ == "__main__":
    main()
