"""
Phase 2 · Bước 2.1 (Người A): Sinh dữ liệu mô phỏng users, payments_monthly và truth.json.

Đặc điểm thiết kế:
- Mô hình biến ẩn (archetype -> r_u) đảm bảo tương quan nhân quả hợp lý.
- Tách bạch cửa sổ quan sát W_obs = [1, 12] và cửa sổ kết quả W_label = [13, 24] để chống leakage.
- Nhãn vỡ nợ Y_u sinh từ mô hình logistic với hệ số gamma_j biết trước (lưu trong truth.json).
- Cài sẵn kịch bản biên: 10% hồ sơ mỏng, 5% thiếu inflow, 2% ngoại lai.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.special import expit

from huiscore.config import load_policy
from models import PaymentMonthlyRecord, UserRecord

ARCHETYPES: tuple[str, ...] = ("low_risk", "moderate_risk", "elevated_risk", "high_risk")
ARCHETYPE_PROBS: np.ndarray = np.array([0.35, 0.35, 0.20, 0.10], dtype=float)
ARCHETYPE_MU: np.ndarray = np.array([-1.2, -0.2, 0.7, 1.5], dtype=float)

# Hệ số thật gamma_j trên đặc trưng chuẩn hóa từ W_obs (dự báo Y = 1: vỡ nợ)
TRUE_GAMMA: dict[str, float] = {
    "on_time_rate_s": -0.55,
    "max_days_late_12m": 0.35,
    "n_missed_12m": 0.45,
    "log_inflow": -0.30,
    "inflow_cv": 0.25,
    "burden_ratio": 0.45,
    "buffer_months": -0.35,
    "tenure_months": -0.25,
}

ALPHA_PARAMS: dict[str, float] = {
    "alpha_0": -2.30,
    "alpha_1": 0.75,
    "alpha_2": 1.20,
    "time_noise_sd": 0.25,
}


def _simulate_latent_users(
    rng: np.random.Generator, policy: dict[str, Any]
) -> pd.DataFrame:
    """Sinh thuộc tính cơ sở của 5.000 người dùng từ biến rủi ro ẩn r_u."""
    dg = policy["data_generation"]
    n_users = int(dg["n_users"])
    thin_ratio = float(dg["edge_cases"]["thin_file_ratio"])
    missing_ratio = float(dg["edge_cases"]["missing_inflow_ratio"])
    outlier_ratio = float(dg["edge_cases"]["outlier_ratio"])

    arch_idx = rng.choice(len(ARCHETYPES), size=n_users, p=ARCHETYPE_PROBS)
    archetypes = np.array(ARCHETYPES)[arch_idx]
    r_u = rng.normal(loc=ARCHETYPE_MU[arch_idx], scale=1.0)

    # Dòng tiền thật (VNĐ/tháng) ~ Lognormal phụ thuộc r_u
    mu_inc = float(np.log(15_000_000))
    inflow_true = np.maximum(
        2_000_000,
        np.round(np.exp(rng.normal(loc=mu_inc - 0.3 * r_u, scale=0.5))),
    ).astype(np.int64)

    # Tuổi tài khoản: 10% hồ sơ mỏng (1..2 tháng), 90% từ 3..60 tháng
    n_thin = int(round(n_users * thin_ratio))
    thin_mask = np.zeros(n_users, dtype=bool)
    thin_mask[rng.choice(n_users, size=n_thin, replace=False)] = True

    tenure = np.empty(n_users, dtype=np.int64)
    tenure[thin_mask] = rng.integers(1, 3, size=n_thin)
    non_thin_raw = np.round(24.0 - 4.0 * r_u[~thin_mask] + rng.normal(0.0, 12.0, size=n_users - n_thin))
    tenure[~thin_mask] = np.clip(non_thin_raw, 3, 60).astype(np.int64)

    # eKYC level: tương quan thuận với tenure và nghịch nhẹ với rủi ro
    ekyc_score = 2.2 - 0.25 * r_u + 0.5 * (~thin_mask).astype(float) + rng.normal(0.0, 0.5, size=n_users)
    ekyc_level = np.where(ekyc_score < 1.6, 1, np.where(ekyc_score < 2.5, 2, 3)).astype(np.int64)

    # Nghĩa vụ hàng tháng & đệm thanh khoản
    dti = np.clip(expit(-1.4 + 0.35 * r_u + rng.normal(0.0, 0.35, size=n_users)), 0.02, 0.85)
    obligations = np.maximum(100_000, np.round(inflow_true * dti)).astype(np.int64)

    buf_mult = np.exp(0.3 - 0.35 * r_u + rng.normal(0.0, 0.6, size=n_users))
    balance_avg = np.maximum(0, np.round(obligations * buf_mult)).astype(np.int64)

    # Đánh dấu ngoại lai (2%) và thiếu inflow (5%) trên bản quan sát
    outlier_mask = np.zeros(n_users, dtype=bool)
    outlier_mask[rng.choice(n_users, size=int(round(n_users * outlier_ratio)), replace=False)] = True

    missing_inflow_mask = np.zeros(n_users, dtype=bool)
    missing_inflow_mask[rng.choice(n_users, size=int(round(n_users * missing_ratio)), replace=False)] = True

    inflow_obs = inflow_true.astype(float).copy()
    obligations_obs = obligations.copy()
    balance_obs = balance_avg.copy()

    # Áp ngoại lai lên dữ liệu quan sát
    mult = rng.uniform(8.0, 15.0, size=outlier_mask.sum())
    inflow_obs[outlier_mask] = np.round(inflow_obs[outlier_mask] * mult)
    obligations_obs[outlier_mask] = np.round(obligations_obs[outlier_mask] * (mult * 0.6)).astype(np.int64)
    balance_obs[outlier_mask] = np.round(balance_obs[outlier_mask] * mult).astype(np.int64)

    inflow_obs[missing_inflow_mask] = np.nan

    return pd.DataFrame(
        {
            "user_id": np.arange(1, n_users + 1, dtype=np.int64),
            "tenure_months": tenure,
            "ekyc_level": ekyc_level,
            "inflow_month_avg": pd.array(inflow_obs, dtype="Float64"),
            "obligations_month": obligations_obs,
            "balance_avg": balance_obs,
            "archetype": archetypes,
            "latent_r_u": r_u,
            "latent_inflow_true": inflow_true,
            "latent_missing_inflow": missing_inflow_mask,
        }
    )


def _simulate_observation_payments(
    rng: np.random.Generator, users_df: pd.DataFrame, policy: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sinh lịch sử thanh toán W_obs = [1, 12] và tính đặc trưng thô trên tháng 1..12."""
    obs_start, obs_end = policy["label"]["obs_window"]
    alpha_b = float(policy["features"]["beta_smoothing"]["alpha"])
    beta_b = float(policy["features"]["beta_smoothing"]["beta"])
    cap_burden = float(policy["features"]["caps"]["burden_ratio"])
    cap_buffer = float(policy["features"]["caps"]["buffer_months"])
    eps = float(policy["features"]["eps"])

    time_noise = rng.normal(0.0, ALPHA_PARAMS["time_noise_sd"], size=obs_end - obs_start + 1)

    records: list[dict[str, Any]] = []
    obs_summary_rows: list[dict[str, Any]] = []

    for row in users_df.itertuples(index=False):
        uid = int(row.user_id)
        r_u = float(row.latent_r_u)
        inflow_true = float(row.latent_inflow_true)
        oblig = int(row.obligations_month)
        tenure = int(row.tenure_months)
        is_missing_inflow = bool(row.latent_missing_inflow)

        n_obs = min(obs_end - obs_start + 1, max(1, tenure))
        months = range(obs_end - n_obs + 1, obs_end + 1)

        burden = min(oblig / max(inflow_true, 1.0), cap_burden)
        cv_target = float(np.clip(0.12 + 0.06 * r_u + rng.normal(0.0, 0.05), 0.02, 0.60))
        inflow_series = np.maximum(
            500_000,
            np.round(rng.normal(loc=inflow_true, scale=inflow_true * cv_target, size=n_obs)),
        ).astype(np.int64)

        n_on_time = 0
        n_missed = 0
        max_late = 0

        for idx, m in enumerate(months):
            eps_t = float(time_noise[m - obs_start])
            p_issue = float(
                expit(
                    ALPHA_PARAMS["alpha_0"]
                    + ALPHA_PARAMS["alpha_1"] * r_u
                    + ALPHA_PARAMS["alpha_2"] * burden
                    + eps_t
                )
            )
            has_issue = rng.random() < p_issue
            if not has_issue:
                status = "on_time"
                days_late = 0
                paid_amount = oblig
                n_on_time += 1
            else:
                p_miss = float(expit(-1.1 + 0.8 * r_u))
                if rng.random() < p_miss:
                    status = "missed"
                    days_late = int(rng.integers(31, 91))
                    paid_amount = 0
                    n_missed += 1
                else:
                    status = "late"
                    days_late = int(np.clip(round(8 + 6 * max(0.0, r_u) + rng.exponential(6.0)), 1, 55))
                    paid_amount = oblig
                max_late = max(max_late, days_late)

            inflow_m_obs = None if is_missing_inflow else int(inflow_series[idx])
            records.append(
                {
                    "user_id": uid,
                    "month": int(m),
                    "due_amount": oblig,
                    "paid_amount": int(paid_amount),
                    "days_late": int(days_late),
                    "status": status,
                    "inflow_month": inflow_m_obs,
                }
            )

        inflow_mean_true = float(np.mean(inflow_series))
        inflow_sd_true = float(np.std(inflow_series, ddof=1)) if n_obs > 1 else 0.0
        inflow_cv_true = inflow_sd_true / max(inflow_mean_true, 1.0)

        obs_summary_rows.append(
            {
                "user_id": uid,
                "on_time_rate_s": (n_on_time + alpha_b) / (n_obs + alpha_b + beta_b),
                "max_days_late_12m": float(max_late),
                "n_missed_12m": float(n_missed),
                "log_inflow": float(np.log(inflow_mean_true + 1.0)),
                "inflow_cv": float(inflow_cv_true),
                "burden_ratio": min(float(oblig) / (inflow_mean_true + eps), cap_burden),
                "buffer_months": min(float(row.balance_avg) / (float(oblig) + eps), cap_buffer),
                "tenure_months": float(tenure),
            }
        )

    return pd.DataFrame(records), pd.DataFrame(obs_summary_rows)


def _solve_gamma0_and_sample_labels(
    rng: np.random.Generator,
    users_df: pd.DataFrame,
    obs_summary_df: pd.DataFrame,
    target_rate: float,
) -> tuple[float, np.ndarray, np.ndarray]:
    """Hiệu chỉnh gamma_0 sao cho tỷ lệ vỡ nợ kỳ vọng đạt target_rate, rồi lấy mẫu Y_u."""
    feature_cols = list(TRUE_GAMMA.keys())
    X = obs_summary_df[feature_cols].to_numpy(dtype=float)
    X_std = (X - X.mean(axis=0)) / np.where(X.std(axis=0) > 1e-9, X.std(axis=0), 1.0)
    gamma_vec = np.array([TRUE_GAMMA[c] for c in feature_cols], dtype=float)

    r_u = users_df["latent_r_u"].to_numpy(dtype=float)
    linear_part = X_std @ gamma_vec + 0.5 * r_u

    gamma_0 = float(
        brentq(lambda g0: float(np.mean(expit(g0 + linear_part))) - target_rate, -15.0, 10.0)
    )
    pd_true = expit(gamma_0 + linear_part)
    y_default = (rng.random(len(users_df)) < pd_true).astype(np.int64)
    return gamma_0, y_default, pd_true


def _simulate_performance_payments(
    rng: np.random.Generator,
    users_df: pd.DataFrame,
    y_default: np.ndarray,
    policy: dict[str, Any],
) -> pd.DataFrame:
    """
    Sinh lịch sử thanh toán W_label = [13, 24] nhất quán với nhãn vỡ nợ Y_u (L8):
    - Y_u == 1: có ít nhất 2 kỳ liên tiếp missed HOẶC có kỳ days_late > 60.
    - Y_u == 0: KHÔNG có 2 kỳ liên tiếp missed VÀ mọi kỳ có days_late <= 60.
    """
    perf_start, perf_end = policy["label"]["perf_window"]
    n_perf = perf_end - perf_start + 1
    consec_req = int(policy["label"]["consecutive_missed_ge"])
    late_gt = int(policy["label"]["days_late_gt"])

    records: list[dict[str, Any]] = []

    for idx, row in enumerate(users_df.itertuples(index=False)):
        uid = int(row.user_id)
        r_u = float(row.latent_r_u)
        oblig = int(row.obligations_month)
        is_missing_inflow = bool(row.latent_missing_inflow)
        inflow_true = float(row.latent_inflow_true)
        is_default = int(y_default[idx]) == 1

        # Sinh trạng thái ban đầu ở W_label
        statuses = ["on_time"] * n_perf
        days_late_arr = [0] * n_perf

        if is_default:
            # Gài 2 kỳ liên tiếp missed (hoặc thêm kỳ trễ > 60)
            start_miss = int(rng.integers(0, n_perf - consec_req + 1))
            for k in range(consec_req):
                statuses[start_miss + k] = "missed"
                days_late_arr[start_miss + k] = int(rng.integers(45, 91))
            for m_idx in range(n_perf):
                if statuses[m_idx] == "on_time" and rng.random() < expit(-1.2 + 0.5 * r_u):
                    statuses[m_idx] = "late"
                    days_late_arr[m_idx] = int(rng.integers(3, 45))
        else:
            prev_missed = False
            for m_idx in range(n_perf):
                if rng.random() < expit(-2.4 + 0.55 * r_u):
                    if not prev_missed and rng.random() < 0.25:
                        statuses[m_idx] = "missed"
                        days_late_arr[m_idx] = int(rng.integers(31, late_gt + 1))
                        prev_missed = True
                    else:
                        statuses[m_idx] = "late"
                        days_late_arr[m_idx] = int(rng.integers(1, 35))
                        prev_missed = False
                else:
                    prev_missed = False

        for m_idx, month in enumerate(range(perf_start, perf_end + 1)):
            st = statuses[m_idx]
            dl = days_late_arr[m_idx]
            paid = 0 if st == "missed" else oblig
            inflow_m_obs = None if is_missing_inflow else int(round(max(500_000, rng.normal(inflow_true, inflow_true * 0.15))))
            records.append(
                {
                    "user_id": uid,
                    "month": int(month),
                    "due_amount": oblig,
                    "paid_amount": int(paid),
                    "days_late": int(dl),
                    "status": st,
                    "inflow_month": inflow_m_obs,
                }
            )

    return pd.DataFrame(records)


def _validate_contracts(users_out: pd.DataFrame, payments_out: pd.DataFrame) -> None:
    """Xác thực hợp đồng Pydantic trên mẫu biên và toàn bộ bất biến cốt lõi."""
    assert len(users_out) == 5000, f"Kỳ vọng 5000 users, nhận {len(users_out)}"
    assert users_out["user_id"].nunique() == 5000

    # Kiểm tra các dòng biên (thin-file, missing inflow, normal) qua Pydantic
    sample_users = pd.concat(
        [
            users_out.head(10),
            users_out[users_out["tenure_months"] < 3].head(5),
            users_out[users_out["inflow_month_avg"].isna()].head(5),
        ]
    ).drop_duplicates(subset=["user_id"])

    for rec in sample_users.to_dict(orient="records"):
        if pd.isna(rec["inflow_month_avg"]):
            rec["inflow_month_avg"] = None
        else:
            rec["inflow_month_avg"] = int(round(rec["inflow_month_avg"]))
        UserRecord(**rec)

    sample_payments = payments_out.head(20).to_dict(orient="records")
    for rec in sample_payments:
        if pd.isna(rec["inflow_month"]):
            rec["inflow_month"] = None
        else:
            rec["inflow_month"] = int(round(rec["inflow_month"]))
        PaymentMonthlyRecord(**rec)


def generate_risk_data(
    seed: int | None = None,
    output_dir: str | Path = "data/raw",
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    """Chạy toàn bộ quy trình Bước 2.1 và lưu users.parquet, payments_monthly.parquet, truth.json."""
    policy = load_policy(policy_path)
    used_seed = int(seed if seed is not None else policy["meta"]["random_state"])
    rng = np.random.default_rng(used_seed)

    users_df = _simulate_latent_users(rng, policy)
    obs_payments_df, obs_summary_df = _simulate_observation_payments(rng, users_df, policy)

    target_rate = float(policy["data_generation"]["target_default_rate"])
    gamma_0, y_default, pd_true = _solve_gamma0_and_sample_labels(
        rng, users_df, obs_summary_df, target_rate
    )

    perf_payments_df = _simulate_performance_payments(rng, users_df, y_default, policy)

    payments_out = (
        pd.concat([obs_payments_df, perf_payments_df], ignore_index=True)
        .sort_values(["user_id", "month"])
        .reset_index(drop=True)
    )
    payments_out["inflow_month"] = (
        payments_out["inflow_month"].astype("Float64").round().astype("Int64")
    )

    users_out = users_df.drop(
        columns=["latent_r_u", "latent_inflow_true", "latent_missing_inflow"]
    ).copy()
    users_out["inflow_month_avg"] = users_out["inflow_month_avg"].round().astype("Int64")

    _validate_contracts(users_out, payments_out)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    users_out.to_parquet(out_path / "users.parquet", index=False)
    payments_out.to_parquet(out_path / "payments_monthly.parquet", index=False)

    # Thống kê tỷ lệ vỡ nợ theo archetype để kiểm chứng tính đơn điệu
    arch_eval = pd.DataFrame({"archetype": users_df["archetype"], "default": y_default})
    arch_rates = (
        arch_eval.groupby("archetype")["default"]
        .agg(["count", "mean"])
        .reindex(list(ARCHETYPES))
        .to_dict(orient="index")
    )

    truth_payload = {
        "seed": used_seed,
        "target_default_rate": target_rate,
        "actual_default_rate": float(np.mean(y_default)),
        "mean_true_pd": float(np.mean(pd_true)),
        "gamma_0": gamma_0,
        "gamma": TRUE_GAMMA,
        "expected_signs": {k: (1 if v > 0 else -1) for k, v in TRUE_GAMMA.items()},
        "latent_r_weight": 0.5,
        "alpha_params": ALPHA_PARAMS,
        "archetypes": {
            "names": list(ARCHETYPES),
            "probs": ARCHETYPE_PROBS.tolist(),
            "mu": ARCHETYPE_MU.tolist(),
            "realized_default_rates": arch_rates,
        },
        "edge_cases": {
            "thin_file_count": int((users_out["tenure_months"] < 3).sum()),
            "missing_inflow_count": int(users_out["inflow_month_avg"].isna().sum()),
            "n_payment_rows": int(len(payments_out)),
        },
    }

    with (out_path / "truth.json").open("w", encoding="utf-8") as f:
        json.dump(truth_payload, f, ensure_ascii=False, indent=2)

    return truth_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Sinh dữ liệu rủi ro mô phỏng (Bước 2.1).")
    parser.add_argument("--seed", type=int, default=None, help="Seed ngẫu nhiên (mặc định đọc từ policy.yaml)")
    parser.add_argument("--output-dir", type=str, default="data/raw", help="Thư mục xuất parquet/json")
    args = parser.parse_args()

    summary = generate_risk_data(seed=args.seed, output_dir=args.output_dir)
    print(
        f"[2.1] Đã sinh 5.000 users & {summary['edge_cases']['n_payment_rows']} dòng thanh toán "
        f"(seed={summary['seed']}, default_rate={summary['actual_default_rate']:.4f})."
    )


if __name__ == "__main__":
    main()
