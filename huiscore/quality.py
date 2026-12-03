"""Bước 2.3 (phần A): kiểm tra chất lượng `users`, `payments_monthly` bằng code (Lộ trình 2.3, PX-01 §6.1).

Mỗi kiểm tra trả một dòng: mã, mô tả, đạt/không, chi tiết, có chặn G2 hay không. Hàm thuần, chỉ đọc dữ liệu.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from huiscore.features import default_label
from models import PaymentMonthlyRecord, UserRecord

ARCH_ORDER = ["on_dinh", "tich_luy", "tieu_thuong", "thu_nhap_thap", "rui_ro"]  # rủi ro tăng dần (truth.json)


def check(cid: str, desc: str, passed: bool, detail: str, blocking: bool = True) -> dict:
    return {"id": cid, "desc": desc, "passed": bool(passed), "detail": detail, "blocking": blocking}


def _contract_errors(df: pd.DataFrame, model) -> tuple[int, str]:
    bad, first = 0, ""
    for row in df.to_dict(orient="records"):
        row = {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in row.items()}
        try:
            model(**row)
        except Exception as e:  # noqa: BLE001 — đếm mọi lỗi hợp đồng
            bad += 1
            first = first or str(e).splitlines()[0]
    return bad, first


def risk_checks(users: pd.DataFrame, payments: pd.DataFrame, truth: dict[str, Any], P: dict[str, Any]) -> list[dict]:
    D, L = P["data_sim"], P["label"]
    out = []

    bad_u, e_u = _contract_errors(users, UserRecord)
    bad_p, e_p = _contract_errors(payments, PaymentMonthlyRecord)
    out.append(check("R01", "Mọi dòng `users`, `payments_monthly` đúng hợp đồng `models.py` (miền giá trị, trạng thái nhất quán)",
                     bad_u == 0 and bad_p == 0, f"lỗi users {bad_u}/{len(users)}, payments {bad_p}/{len(payments)} {e_u or e_p}"))

    ids = users["user_id"]
    out.append(check("R02", f"`user_id` duy nhất, đủ 1…{D['n_users']}",
                     ids.is_unique and set(ids) == set(range(1, D["n_users"] + 1)), f"{ids.nunique()} id duy nhất"))
    out.append(check("R03", "Khóa ngoại `payments.user_id` ⊂ `users`; khóa (`user_id`, `month`) duy nhất; tháng trong 1…24",
                     payments["user_id"].isin(ids).all() and not payments.duplicated(["user_id", "month"]).any()
                     and payments["month"].between(1, D["n_months"]).all(),
                     f"{len(payments):,} dòng; tháng {payments['month'].min()}–{payments['month'].max()}".replace(",", ".")))

    due = payments["due_amount"] > 0
    m = payments["status"] == "missed"
    out.append(check("R04", "Kỳ `missed` không có thanh toán đủ (paid < due); kỳ `on_time` không trễ ngày nào",
                     not (m & due & (payments["paid_amount"] >= payments["due_amount"])).any()
                     and (payments.loc[payments["status"] == "on_time", "days_late"] == 0).all(),
                     f"{int(m.sum()):,} kỳ missed".replace(",", ".")))

    # tháng có thu nhập thiếu ⇔ người dùng thiếu inflow_month_avg
    miss_users = set(users.loc[users["inflow_month_avg"].isna(), "user_id"])
    pay_miss = set(payments.loc[payments["inflow_month"].isna(), "user_id"].unique())
    out.append(check("R05", "Người thiếu `inflow_month_avg` thì `inflow_month` hằng tháng cũng thiếu (không rò giá trị thật)",
                     pay_miss <= miss_users, f"{len(miss_users)} người thiếu thu nhập"))

    y = default_label(payments, P).reindex(users["user_id"]).fillna(0).astype(int)
    rate = float(y.mean())
    out.append(check("R06", "Tỷ lệ vỡ hụi (L8, chỉ từ tháng 13–24) trong 8% ± 1 điểm %", 0.07 <= rate <= 0.09, f"{rate:.2%}"))
    out.append(check("R07", "Nhãn tính lại từ dữ liệu khớp `truth.json`",
                     abs(rate - truth["realized"]["default_rate"]) < 1e-9, f"truth {truth['realized']['default_rate']:.2%}"))

    by_arch = y.groupby(users.set_index("user_id")["archetype"]).mean().reindex(ARCH_ORDER)
    mono = bool(np.all(np.diff(by_arch.to_numpy()) > 0))
    out.append(check("R08", "Logic nhân quả: tỷ lệ vỡ hụi tăng đơn điệu theo archetype rủi ro", mono,
                     " < ".join(f"{a} {v:.1%}" for a, v in by_arch.items())))

    thin = float((users["tenure_months"] < P["eligibility"]["thin_file"]["tenure_lt"]).mean())
    miss = float(users["inflow_month_avg"].isna().mean())
    out.append(check("R09", f"Kịch bản biên: hồ sơ mỏng ≈ {D['thin_file_share']:.0%}, thiếu thu nhập ≈ {D['missing_inflow_share']:.0%}, "
                     f"ngoại lai ≈ {D['outlier_share']:.0%} (sai số ± 2 điểm %)",
                     abs(thin - D["thin_file_share"]) <= 0.02 and abs(miss - D["missing_inflow_share"]) <= 0.02
                     and abs(truth["realized"]["outlier_share"] - D["outlier_share"]) <= 0.02,
                     f"mỏng {thin:.1%}, thiếu thu nhập {miss:.1%}, ngoại lai {truth['realized']['outlier_share']:.1%}",
                     blocking=False))

    lo, hi = L["obs_window"]
    obs_months = payments.loc[payments["month"] <= hi, "month"]
    out.append(check("R10", f"Cửa sổ quan sát {lo}–{hi} tách khỏi cửa sổ nhãn {L['perf_window'][0]}–{L['perf_window'][1]}",
                     hi < L["perf_window"][0] and obs_months.max() <= hi, "point-in-time"))

    sensitive = set(P["preprocess"]["excluded_features"]) & set(users.columns)
    out.append(check("R11", "Không có thuộc tính nhạy cảm (tuổi, giới tính, vùng miền) trong dữ liệu", not sensitive,
                     "không có" if not sensitive else str(sorted(sensitive))))
    return out


def risk_figures_data(users: pd.DataFrame, payments: pd.DataFrame, P: dict[str, Any]) -> dict:
    """Số liệu cho 3 biểu đồ phần A: phân phối thu nhập, vỡ hụi theo archetype, tỷ lệ trễ theo tháng."""
    inflow_tr = users["inflow_month_avg"].dropna() / 1e6
    edges = [0, 3, 5, 7, 10, 15, 20, 30, 50, np.inf]
    labels = ["<3", "3–5", "5–7", "7–10", "10–15", "15–20", "20–30", "30–50", "≥50"]
    hist = pd.cut(inflow_tr, edges, right=False, labels=labels).value_counts().reindex(labels).fillna(0).astype(int)

    y = default_label(payments, P).reindex(users["user_id"]).fillna(0).astype(int)
    by_arch = y.groupby(users.set_index("user_id")["archetype"]).mean().reindex(ARCH_ORDER)

    due = payments[payments["due_amount"] > 0]
    late_by_month = due.groupby("month")["status"].apply(lambda s: float((s != "on_time").mean()))
    return {"inflow_hist": hist, "default_by_arch": by_arch, "late_by_month": late_by_month,
            "n_missing_inflow": int(users["inflow_month_avg"].isna().sum())}
