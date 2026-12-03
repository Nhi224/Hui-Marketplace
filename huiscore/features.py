"""Định nghĩa 8 đặc trưng rủi ro (Mô hình toán §1.2; Lộ trình Bước 2.4). [AB-mới]

Một định nghĩa duy nhất, dùng chung cho:
    - Bước 2.1: bộ sinh dữ liệu tính đặc trưng "thật" để sinh nhãn (truth.json);
    - Bước 2.4: xuất risk_features.parquet (thêm winsorize fit trên train ở 3.1, không làm ở đây);
    - Bước 3.6: score_from_self_report ánh xạ dữ liệu tự khai sang cùng các đặc trưng.
Chỉ dùng dữ liệu trong cửa sổ quan sát (policy.yaml › label.obs_window). Giá trị không tính được để NaN
(đi vào bin "missing" ở Bước 3.2), KHÔNG điền 0 (Mô hình toán §13.10).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

FEATURES = [
    "on_time_rate_s", "max_days_late_12m", "n_missed_12m", "log_inflow",
    "inflow_cv", "burden_ratio", "buffer_months", "tenure_months",
]
# Hướng tác động dự kiến lên rủi ro (Mô hình toán §1.2): +1 tăng rủi ro, −1 giảm rủi ro
EXPECTED_RISK_DIRECTION = {
    "on_time_rate_s": -1, "max_days_late_12m": +1, "n_missed_12m": +1, "log_inflow": -1,
    "inflow_cv": +1, "burden_ratio": +1, "buffer_months": -1, "tenure_months": -1,
}


def risk_features(users: pd.DataFrame, payments: pd.DataFrame, P: dict[str, Any]) -> pd.DataFrame:
    """Tính 8 đặc trưng + `n_payment_periods` (cho luật THIN_FILE) cho mỗi user_id.

    users:    user_id, tenure_months, inflow_month_avg (có thể NaN), obligations_month, balance_avg
    payments: user_id, month, due_amount, days_late, status, inflow_month (có thể NaN)
    """
    lo, hi = P["label"]["obs_window"]
    a, b = P["preprocess"]["on_time_beta"]["alpha"], P["preprocess"]["on_time_beta"]["beta"]
    eps = float(P["preprocess"]["eps_vnd"])
    cap_burden = float(P["preprocess"]["burden_ratio_cap"])
    cap_buffer = float(P["preprocess"]["buffer_months_cap"])

    obs = payments[(payments["month"] >= lo) & (payments["month"] <= hi)]
    periods = obs[obs["due_amount"] > 0]
    g = periods.groupby("user_id")
    agg = pd.DataFrame({
        "n_payment_periods": g.size(),
        "n_on_time": g["status"].apply(lambda s: int((s == "on_time").sum())),
        "n_missed_12m": g["status"].apply(lambda s: int((s == "missed").sum())),
        "max_days_late_12m": g["days_late"].max(),
    })
    inflow_stats = obs.dropna(subset=["inflow_month"]).groupby("user_id")["inflow_month"].agg(["mean", "std", "count"])

    out = users[["user_id", "tenure_months"]].set_index("user_id").join(agg).join(inflow_stats)
    out[["n_payment_periods", "n_on_time", "n_missed_12m", "max_days_late_12m"]] = (
        out[["n_payment_periods", "n_on_time", "n_missed_12m", "max_days_late_12m"]].fillna(0)
    )
    out["on_time_rate_s"] = (out["n_on_time"] + a) / (out["n_payment_periods"] + a + b)

    u = users.set_index("user_id")
    inflow = u["inflow_month_avg"].astype("float64")
    oblig = u["obligations_month"].astype("float64")
    bal = u["balance_avg"].astype("float64")
    out["log_inflow"] = np.log(inflow + 1.0)                                  # NaN nếu thiếu
    std0 = out["std"] * np.sqrt((out["count"] - 1).clip(lower=0) / out["count"].where(out["count"] > 0))  # ddof = 0
    cv = std0 / out["mean"]
    out["inflow_cv"] = cv.where((out["count"] >= 2) & (out["mean"] > 0))      # NaN nếu < 2 tháng hoặc trung bình 0
    out["burden_ratio"] = np.minimum(oblig / (inflow + eps), cap_burden)      # NaN nếu thiếu thu nhập
    out["buffer_months"] = np.minimum(bal / (oblig + eps), cap_buffer)
    out = out.reset_index()
    cols = ["user_id"] + FEATURES + ["n_payment_periods"]
    out = out[cols]
    out["n_payment_periods"] = out["n_payment_periods"].astype(int)
    out["n_missed_12m"] = out["n_missed_12m"].astype(int)
    out["max_days_late_12m"] = out["max_days_late_12m"].astype(int)
    return out


def default_label(payments: pd.DataFrame, P: dict[str, Any]) -> pd.Series:
    """Nhãn vỡ hụi L8 chỉ từ cửa sổ kết quả: ≥ k kỳ missed liên tiếp HOẶC days_late > ngưỡng. Trả Series theo user_id."""
    lo, hi = P["label"]["perf_window"]
    k = int(P["label"]["default_consecutive_missed"])
    dlate = int(P["label"]["default_days_late_gt"])
    perf = payments[(payments["month"] >= lo) & (payments["month"] <= hi)].sort_values(["user_id", "month"])
    missed = (perf["status"] == "missed").astype(int)
    # độ dài chuỗi missed liên tiếp (tháng liền nhau)
    grp = (missed.ne(missed.groupby(perf["user_id"]).shift()) | perf["month"].diff().ne(1)).cumsum()
    run = missed.groupby([perf["user_id"], grp]).cumsum()
    by_user = pd.DataFrame({"user_id": perf["user_id"], "run": run, "late_gt": perf["days_late"] > dlate})
    res = by_user.groupby("user_id").agg(run=("run", "max"), late=("late_gt", "any"))
    return ((res["run"] >= k) | res["late"]).astype(int).rename("default")
