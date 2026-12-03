"""Bước 2.1 (A · PX-01 RISK): sinh users, payments_monthly, nhãn vỡ hụi và truth.json. [AB-mới]

Mô hình biến ẩn (Lộ trình 2.1; Mô hình toán §2.3):
    archetype ~ Cat(π);  r_u | a ~ N(μ_a, 1)                       (rủi ro ẩn, KHÔNG đưa vào đặc trưng)
    ln(inflow_u) ~ N(μ_inc − 0,3·r_u, 0,5²)
    P(trễ_{u,t}) = σ(α0 + α1·r_u + α2·burden_u + ε_t)              (tháng 1–12)
    P(Y_u = 1)   = σ(γ0 + Σ_j γ_j·x̃_uj + 0,5·r_u),  x̃ = đặc trưng tháng 1–12 đã chuẩn hóa
    γ0 tìm bằng chia đôi để tỷ lệ vỡ hụi ≈ 8%; hành vi tháng 13–24 sinh THEO nhãn (chống rò rỉ).
Kịch bản biên: 10% hồ sơ mỏng (tenure < 3), 5% thiếu thu nhập, 2% ngoại lai.

Chạy:  python -m huiscore.generate_data            (ở gốc repo)
       python -m huiscore.generate_data --seed 7 --out data/raw_seed7   (seed khác cho kiểm PSI ở 3.7)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from huiscore.config import load_policy
from huiscore.features import FEATURES, default_label, risk_features

# ----------------------------------------------------------------------------- tham số bộ sinh (ghi vào truth.json)
ARCHETYPES = ["on_dinh", "tich_luy", "tieu_thuong", "thu_nhap_thap", "rui_ro"]   # theo thứ tự μ tăng dần


@dataclass
class RiskGenParams:
    pi: list[float] = field(default_factory=lambda: [0.30, 0.25, 0.20, 0.15, 0.10])
    mu_arch: list[float] = field(default_factory=lambda: [-1.3, -0.6, 0.0, 0.6, 1.5])   # giãn để tỷ lệ vỡ hụi tăng đơn điệu ở mọi seed đã thử
    mu_inc_ln: float = float(np.log(12_000_000))
    inc_sd: float = 0.5
    inc_r_coef: float = -0.3
    burden_logit_intercept: float = -1.8
    burden_r_coef: float = 0.45
    burden_noise_sd: float = 0.5
    buffer_ln_intercept: float = 1.0
    buffer_r_coef: float = -0.45
    buffer_noise_sd: float = 0.8
    cv_base: float = 0.10
    cv_r_coef: float = 0.06
    alpha0: float = -2.7          # P(trễ) — tháng 1–12
    alpha1: float = 0.9
    alpha2: float = 2.0
    eps_t_sd: float = 0.3
    missed_given_late_intercept: float = -1.2
    missed_given_late_r: float = 0.7
    late_days_scale: float = 8.0
    late_days_r_scale: float = 6.0
    # Cường độ tín hiệu đã dò để AUC trần ≈ 0,85 (PX-01 §6.1: 0,78–0,90). Bản đầu (×1,0) cho AUC trần 0,943 → quá dễ.
    gamma: dict[str, float] = field(default_factory=lambda: {
        "on_time_rate_s": -0.3025, "max_days_late_12m": 0.1375, "n_missed_12m": 0.1925, "log_inflow": -0.165,
        "inflow_cv": 0.1375, "burden_ratio": 0.2475, "buffer_months": -0.165, "tenure_months": -0.11,
    })
    gamma_r: float = 0.275
    default_rate_target: float = 0.08
    thin_share: float = 0.10
    missing_inflow_share: float = 0.05
    outlier_share: float = 0.02
    defaulter_late_gt60_share: float = 0.30   # phần vỡ hụi do trễ > 60 ngày (còn lại: 2 kỳ missed liên tiếp)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _round_vnd(x: np.ndarray, step: int = 1000) -> np.ndarray:
    return (np.round(np.asarray(x, dtype=float) / step) * step).astype(np.int64)


def _calibrate_intercept(lin: np.ndarray, target: float) -> float:
    lo, hi = -15.0, 5.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if _sigmoid(mid + lin).mean() > target:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def _month_rows(rng, n_users, r, burden, due, months, alpha, gp: RiskGenParams):
    """Sinh trạng thái thanh toán ma trận (n_users × len(months)) theo quá trình trễ chuẩn."""
    T = len(months)
    eps_t = rng.normal(0, gp.eps_t_sd, size=T)
    p_late = _sigmoid(alpha[0] + alpha[1] * r[:, None] + alpha[2] * burden[:, None] + eps_t[None, :])
    late = rng.random((n_users, T)) < p_late
    p_missed = _sigmoid(gp.missed_given_late_intercept + gp.missed_given_late_r * r)[:, None]
    missed = late & (rng.random((n_users, T)) < p_missed)
    scale = gp.late_days_scale + gp.late_days_r_scale * np.maximum(r, 0)[:, None]
    days = np.where(late & ~missed, 1 + np.floor(rng.exponential(scale, size=(n_users, T))), 0).astype(int)
    days = np.minimum(days, 120)
    status = np.where(missed, "missed", np.where(late, "late", "on_time"))
    return status, days


def generate(seed: int | None = None, P: dict[str, Any] | None = None, gp: RiskGenParams | None = None):
    P = P or load_policy()
    gp = gp or RiskGenParams()
    seed = P["meta"]["random_state"] if seed is None else seed
    rng = np.random.default_rng(seed)
    n = int(P["data_sim"]["n_users"])
    n_months = int(P["data_sim"]["n_months"])
    obs_lo, obs_hi = P["label"]["obs_window"]
    perf_lo, perf_hi = P["label"]["perf_window"]

    # ---- người dùng và biến ẩn
    arch_idx = rng.choice(len(ARCHETYPES), size=n, p=gp.pi)
    r = rng.normal(np.array(gp.mu_arch)[arch_idx], 1.0)
    inflow_true = np.exp(rng.normal(gp.mu_inc_ln + gp.inc_r_coef * r, gp.inc_sd))
    burden = _sigmoid(gp.burden_logit_intercept + gp.burden_r_coef * r + rng.normal(0, gp.burden_noise_sd, n))
    oblig = _round_vnd(burden * inflow_true)
    buffer = np.exp(rng.normal(gp.buffer_ln_intercept + gp.buffer_r_coef * r, gp.buffer_noise_sd))
    balance = _round_vnd(buffer * np.maximum(oblig, 500_000))

    thin = rng.random(n) < gp.thin_share
    tenure = np.where(thin, rng.integers(0, 3, n), 3 + rng.geometric(1 / 24, n).clip(max=117))
    outlier = rng.random(n) < gp.outlier_share
    inflow_true = np.where(outlier, inflow_true * rng.uniform(4, 8, n), inflow_true)
    balance = np.where(outlier, _round_vnd(balance * rng.uniform(5, 15, n)), balance)
    inflow_avg = _round_vnd(inflow_true)
    ekyc = np.where(thin, rng.choice([0, 1], n, p=[0.6, 0.4]), rng.choice([1, 2], n, p=[0.3, 0.7]))

    # ---- thu nhập theo tháng (để tính inflow_cv) và nghĩa vụ phải trả mỗi tháng
    cv = np.clip(gp.cv_base + gp.cv_r_coef * (r + 1.5), 0.03, 0.8)
    inflow_m = inflow_true[:, None] * np.exp(rng.normal(-cv[:, None] ** 2 / 2, cv[:, None], size=(n, n_months)))
    small_bill = rng.choice([150_000, 200_000, 300_000, 500_000], n)
    due = np.where(oblig > 0, oblig, small_bill)

    # ---- cửa sổ quan sát (tháng 1–12): chỉ có các tháng sau khi mở tài khoản
    obs_months = np.arange(obs_lo, obs_hi + 1)
    st_obs, days_obs = _month_rows(rng, n, r, burden, due, obs_months, (gp.alpha0, gp.alpha1, gp.alpha2), gp)
    first_obs_month = obs_hi - np.minimum(tenure, obs_hi - obs_lo + 1) + 1          # tenure tính tới cuối tháng 12
    has_obs = obs_months[None, :] >= first_obs_month[:, None]

    # ---- đặc trưng tháng 1–12 trên dữ liệu "thật" (trước khi che thu nhập) → xác suất vỡ hụi thật
    def _payments_frame(status, days, months, mask, inflow_matrix, inflow_mask_users):
        uu, mm = np.nonzero(mask)
        st = status[uu, mm]
        due_u = due[uu]
        partial = rng.random(len(uu)) < 0.3
        paid = np.where(st == "missed", np.where(partial, np.floor(due_u * rng.uniform(0.1, 0.9, len(uu)) / 1000) * 1000, 0), due_u)
        inf = inflow_matrix[uu, months[mm] - 1]
        inf = np.where(inflow_mask_users[uu], np.nan, np.round(inf / 1000) * 1000)
        return pd.DataFrame({
            "user_id": uu + 1, "month": months[mm].astype(int), "due_amount": due_u.astype(np.int64),
            "paid_amount": paid.astype(np.int64), "days_late": days[uu, mm].astype(int), "status": st,
            "inflow_month": pd.array(inf, dtype="Float64").round(0).astype("Int64"),
        })

    no_mask = np.zeros(n, dtype=bool)
    users_true = pd.DataFrame({"user_id": np.arange(1, n + 1), "tenure_months": tenure, "inflow_month_avg": inflow_avg,
                               "obligations_month": oblig, "balance_avg": balance})
    pay_obs_true = _payments_frame(st_obs, days_obs, obs_months, has_obs, inflow_m, no_mask)
    feats_true = risk_features(users_true, pay_obs_true, P).set_index("user_id").loc[np.arange(1, n + 1)]
    X = feats_true[FEATURES].astype(float)
    mu, sd = X.mean(), X.std(ddof=0).replace(0, 1)
    Xs = ((X - mu) / sd).fillna(0.0)                                                # NaN (vd. inflow_cv hồ sơ mỏng) → trung bình
    lin = Xs.values @ np.array([gp.gamma[f] for f in FEATURES]) + gp.gamma_r * r
    gamma0 = _calibrate_intercept(lin, gp.default_rate_target)
    p_true = _sigmoid(gamma0 + lin)
    y = (rng.random(n) < p_true).astype(int)

    # ---- cửa sổ kết quả (tháng 13–24) sinh THEO nhãn
    perf_months = np.arange(perf_lo, perf_hi + 1)
    st_perf, days_perf = _month_rows(rng, n, r, burden, due, perf_months, (gp.alpha0, gp.alpha1, gp.alpha2), gp)
    st_perf = st_perf.astype(object)
    k = int(P["label"]["default_consecutive_missed"])
    dlate = int(P["label"]["default_days_late_gt"])
    for i in range(n):
        st_row, d_row = st_perf[i], days_perf[i]
        # dọn mọi dấu hiệu vỡ hụi tình cờ: không có k kỳ missed liên tiếp, trễ tối đa = ngưỡng
        run = 0
        for t in range(len(perf_months)):
            if st_row[t] == "missed":
                run += 1
                if run >= k:
                    st_row[t] = "late"
                    d_row[t] = int(rng.integers(5, 31))
                    run = 0
            else:
                run = 0
            d_row[t] = min(int(d_row[t]), dlate)
        if y[i] == 1:
            s = int(rng.integers(0, len(perf_months) - k + 1))
            if rng.random() < gp.defaulter_late_gt60_share:
                st_row[s] = "late"
                d_row[s] = int(rng.integers(dlate + 1, 121))
            else:
                for j in range(k):
                    st_row[s + j] = "missed"
                    d_row[s + j] = 0
                for t in range(s + k, len(perf_months)):
                    if rng.random() < 0.6:
                        st_row[t] = "missed"
                        d_row[t] = 0
        for t in range(len(perf_months)):
            if st_row[t] != "late":
                d_row[t] = 0 if st_row[t] in ("on_time", "missed") else d_row[t]
            elif d_row[t] == 0:
                d_row[t] = 1
    days_perf = days_perf.astype(int)
    st_perf = st_perf.astype(str)

    # ---- che 5% thu nhập (sau khi sinh nhãn: thiếu ngẫu nhiên, mô hình không biết giá trị thật)
    miss_inflow = rng.random(n) < gp.missing_inflow_share
    users = pd.DataFrame({
        "user_id": np.arange(1, n + 1),
        "tenure_months": tenure.astype(int),
        "ekyc_level": ekyc.astype(int),
        "inflow_month_avg": pd.array(np.where(miss_inflow, np.nan, inflow_avg), dtype="Float64").astype("Int64"),
        "obligations_month": oblig.astype(np.int64),
        "balance_avg": balance.astype(np.int64),
        "archetype": np.array(ARCHETYPES)[arch_idx],
    })
    pay_obs = _payments_frame(st_obs, days_obs, obs_months, has_obs, inflow_m, miss_inflow)
    pay_perf = _payments_frame(st_perf, days_perf, perf_months, np.ones((n, len(perf_months)), bool), inflow_m, miss_inflow)
    payments = pd.concat([pay_obs, pay_perf], ignore_index=True).sort_values(["user_id", "month"]).reset_index(drop=True)

    # ---- kiểm tra nhất quán nhãn: nhãn tính lại từ cửa sổ kết quả phải trùng y
    y_rule = default_label(payments, P).reindex(users["user_id"]).fillna(0).astype(int).values
    if not np.array_equal(y_rule, y):
        raise AssertionError("Nhãn tính lại từ tháng 13–24 không khớp nhãn sinh ra")

    from sklearn.metrics import roc_auc_score
    auc_ceiling = float(roc_auc_score(y, p_true))
    arch_rates = pd.Series(y).groupby(arch_idx).mean()
    truth = {
        "step": "2.1", "seed": int(seed), "policy_version": P["version"],
        "generator": "huiscore.generate_data", "params": asdict(gp), "archetypes": ARCHETYPES,
        "gamma0": gamma0, "gamma": gp.gamma, "gamma_r": gp.gamma_r,
        "gamma_sign_convention": "γ_j > 0: đặc trưng tăng → rủi ro vỡ hụi tăng (dự báo Y=1)",
        "feature_standardization": {"mean": mu.to_dict(), "sd": sd.to_dict(), "nan_fill": "0 sau chuẩn hóa (bằng trung bình)"},
        "realized": {
            "default_rate": float(y.mean()), "auc_ceiling": auc_ceiling,
            "default_rate_by_archetype": {ARCHETYPES[i]: float(v) for i, v in arch_rates.items()},
            "thin_share_tenure_lt3": float((tenure < 3).mean()), "missing_inflow_share": float(miss_inflow.mean()),
            "outlier_share": float(outlier.mean()), "n_payments_rows": int(len(payments)),
        },
        "hidden_columns_never_for_training": ["archetype", "r_u", "p_true"],
    }
    return users, payments, truth


def environment() -> dict[str, str]:
    """Phiên bản thư viện lúc sinh. numpy không cam kết cùng seed → cùng số giữa các phiên bản, nên so khớp file chỉ hợp lệ khi trùng môi trường."""
    import platform

    import pyarrow
    return {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "pyarrow": pyarrow.__version__}


def content_hash(df: pd.DataFrame) -> str:
    return format(int(pd.util.hash_pandas_object(df, index=False).sum()) & ((1 << 64) - 1), "016x")


def main() -> None:
    ap = argparse.ArgumentParser(description="Bước 2.1: sinh users, payments_monthly, nhãn và truth.json")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", type=str, default="data/raw")
    args = ap.parse_args()
    users, payments, truth = generate(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    users.to_parquet(out / "users.parquet", index=False)
    payments.to_parquet(out / "payments_monthly.parquet", index=False)
    truth["content_hash"] = {"users": content_hash(users), "payments_monthly": content_hash(payments)}
    truth["environment"] = environment()
    (out / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    rz = truth["realized"]
    print(f"[2.1] users={len(users)} payments={len(payments)} default_rate={rz['default_rate']:.4f} "
          f"auc_ceiling={rz['auc_ceiling']:.4f} → {out}")


if __name__ == "__main__":
    main()
