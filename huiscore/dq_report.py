"""Bước 2.3 + tài liệu 2.4/2.5: sinh `reports/data_quality.md`, 6 biểu đồ `reports/figures/*.svg`,
`docs/feature_dictionary.md`. Mọi con số trong 3 file này do script tính từ dữ liệu thật trong repo.

    python -m huiscore.build_features && python -m huirec.build_features && python -m huiscore.dq_report

EDA làm MỘT LẦN ở đây; Phase 3, 4 không làm lại (Lộ trình 2.3).
"""

from __future__ import annotations

import datetime
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd

from huiscore import charts
from huiscore.config import load_policy
from huiscore.features import EXPECTED_RISK_DIRECTION, FEATURES
from huiscore.quality import risk_checks, risk_figures_data
from huirec.quality import rec_checks, rec_figures_data

ROOT = Path(__file__).resolve().parent.parent
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"
REPORTS, FIG, DOCS = ROOT / "reports", ROOT / "reports" / "figures", ROOT / "docs"

RISK_DEF = {
    "on_time_rate_s": ("(số kỳ đúng hạn + 4) / (số kỳ + 5), làm trơn Beta(4, 1)", "Không bao giờ thiếu (0 kỳ → 0,8)"),
    "max_days_late_12m": ("Số ngày trễ lớn nhất trong 12 tháng", "0 nếu không có kỳ nào"),
    "n_missed_12m": ("Số kỳ `missed` trong 12 tháng", "0 nếu không có kỳ nào"),
    "log_inflow": ("ln(inflow_month_avg + 1)", "NaN khi thiếu thu nhập → bin missing (3.2)"),
    "inflow_cv": ("Độ lệch chuẩn / trung bình thu nhập tháng (ddof 0)", "NaN khi < 2 tháng có thu nhập"),
    "burden_ratio": ("obligations / (inflow + ε), cắt ở 3", "NaN khi thiếu thu nhập"),
    "buffer_months": ("balance_avg / (obligations + ε), cắt ở 12", "Không thiếu"),
    "tenure_months": ("Tuổi tài khoản (tháng)", "Không thiếu"),
}
PREF_DEF = {
    "log_pref_c": "ln(mức góp ưa thích)", "pref_duration_m": "Thời hạn ưa thích (tháng)",
    "goal_tich_luy": "One-hot mục tiêu tích lũy", "goal_can_von": "One-hot mục tiêu cần vốn",
    "goal_linh_hoat": "One-hot mục tiêu linh hoạt", "goal_horizon_m": "Chân trời mục tiêu (tháng)",
    "n_views": "Số dây đã xem", "n_saves": "Số dây đã lưu", "save_rate": "(n_saves + 1) / (n_views + 2), Laplace",
    "avg_c_viewed_log": "Trung bình ln(c) các dây đã xem; chưa xem → log_pref_c", "is_cold_start": "1 nếu chưa xem dây nào",
}
GROUP_DEF = {
    "log_c": "ln(c)", "N": "Số phần = số kỳ", "p": "Tháng / kỳ", "M": "Thời hạn N·p (tháng)", "pot": "Bát một kỳ N·c",
    "EAD": "c(N − 1): phơi nhiễm tối đa ở kỳ 1 (D-10)", "fill_rate": "filled / N", "organizer_id": "Chủ hụi",
    "status": "open / full / closed", "t_raw_g": "T_raw kỳ 1 (huiscore.threshold)", "T_g": "Ngưỡng kỳ 1 sau làm tròn, kẹp [35, 90]",
    "can_list": "T_raw kỳ 1 ≤ T_max (L7)",
}


def _pct(v: float) -> str:
    return f"{v * 100:.1f}%".replace(".", ",")


def _num(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    if isinstance(v, (int, np.integer)) or float(v).is_integer():
        return f"{int(v):,}".replace(",", ".")
    return f"{v:,.3f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def _table(rows: list[list[str]], head: list[str]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def main() -> dict:
    P = load_policy()
    users = pd.read_parquet(RAW / "users.parquet")
    payments = pd.read_parquet(RAW / "payments_monthly.parquet")
    groups = pd.read_parquet(RAW / "hui_groups.parquet")
    prefs = pd.read_parquet(RAW / "user_prefs.parquet")
    inter = pd.read_parquet(RAW / "interactions.parquet")
    truth = json.loads((RAW / "truth.json").read_text(encoding="utf-8"))
    ctruth = json.loads((RAW / "choice_truth.json").read_text(encoding="utf-8"))

    checks = risk_checks(users, payments, truth, P) + rec_checks(users, groups, prefs, inter, ctruth, P)
    rf, gf = risk_figures_data(users, payments, P), rec_figures_data(groups, inter, users)

    FIG.mkdir(parents=True, exist_ok=True)
    charts.bar_chart(FIG / "dq_1_inflow_dist.svg", list(rf["inflow_hist"].index), list(rf["inflow_hist"].values),
                     "Phân phối thu nhập tháng", f"{len(users) - rf['n_missing_inflow']:,} người có thu nhập; "
                     f"{rf['n_missing_inflow']} người thiếu (không vẽ)".replace(",", "."), "Số người", "Triệu đồng / tháng",
                     fmt=lambda v: f"{v:,.0f}".replace(",", "."))
    charts.bar_chart(FIG / "dq_2_default_by_archetype.svg", list(rf["default_by_arch"].index), list(rf["default_by_arch"].values),
                     "Tỷ lệ vỡ hụi theo archetype", "Nhãn L8 từ tháng 13–24; archetype xếp theo rủi ro ẩn tăng dần",
                     "Tỷ lệ vỡ hụi", fmt=_pct)
    lbm = rf["late_by_month"]
    charts.line_chart(FIG / "dq_3_late_rate_by_month.svg", list(lbm.index), list(lbm.values),
                      "Tỷ lệ kỳ trễ hoặc bỏ góp theo tháng", "Trên các kỳ có khoản đến hạn", "Tỷ lệ", "Tháng", fmt=_pct,
                      split_after=P["label"]["obs_window"][1], split_labels=("Cửa sổ quan sát", "Cửa sổ nhãn"))
    cn = [f"c {int(c) // 1000}k" if c < 1e6 else f"c {int(c) // 1_000_000}tr" for c in gf["c_counts"].index] + \
         [f"N {int(n)}" for n in gf["n_counts"].index]
    charts.bar_chart(FIG / "dq_4_c_and_N.svg", cn, list(gf["c_counts"].values) + list(gf["n_counts"].values),
                     "Phân phối mức góp c và số kỳ N của 150 dây", "Sáu cột đầu: mức góp mỗi kỳ; sáu cột sau: số kỳ",
                     "Số dây", fmt=lambda v: f"{v:g}")

    risk = pd.read_parquet(PROC / "risk_features.parquet") if (PROC / "risk_features.parquet").exists() else None
    corr_src = risk[FEATURES + ["default"]] if risk is not None else None
    if corr_src is not None:
        cm = corr_src.corr(method="spearman").to_numpy()
        charts.heatmap(FIG / "dq_5_corr_matrix.svg", FEATURES + ["default"], cm.tolist(),
                       "Tương quan hạng (Spearman) giữa 8 đặc trưng rủi ro và nhãn", "Tính trên risk_features.parquet; ô trống = cặp thiếu dữ liệu")
    charts.bar_chart(FIG / "dq_6_interactions_per_user.svg", list(gf["inter_hist"].index), list(gf["inter_hist"].values),
                     "Số tương tác mỗi người", f"Trung vị {gf['inter_median']:g} tương tác / người; cột “0” gồm người mới",
                     "Số người", "Số tương tác", fmt=lambda v: f"{v:,.0f}".replace(",", "."))

    n_block_fail = sum(1 for c in checks if c["blocking"] and not c["passed"])
    now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    env = f"Python {platform.python_version()}, numpy {np.__version__}, pandas {pd.__version__}, máy {platform.node()}"

    rows = [[c["id"], c["desc"], "✔ đạt" if c["passed"] else ("✘ **KHÔNG ĐẠT**" if c["blocking"] else "⚠ cảnh báo"),
             "chặn" if c["blocking"] else "không chặn", c["detail"].replace("|", "/")] for c in checks]
    md = [
        "# Kiểm tra chất lượng dữ liệu mô phỏng (Bước 2.3)",
        "",
        f"- **Sinh lúc:** {now}, chạy thật trên máy nhóm ({env}).",
        f"- **Dữ liệu:** `data/raw/` seed {truth['seed']}, policy {truth['policy_version']}.",
        f"- **Kết luận:** {'**không còn lỗi chặn G2**' if n_block_fail == 0 else f'**{n_block_fail} lỗi chặn G2**'}; "
        f"{sum(c['passed'] for c in checks)}/{len(checks)} kiểm tra đạt.",
        "- EDA chỉ làm một lần ở đây; Phase 3 và Phase 4 dùng lại, không làm lại.",
        "",
        "## 1. Bảng kiểm tra",
        "",
        _table(rows, ["Mã", "Kiểm tra", "Kết quả", "Mức", "Chi tiết"]),
        "",
        "## 2. Sáu biểu đồ cố định",
        "",
        "| # | Biểu đồ | Đọc nhanh |",
        "|---|---|---|",
        f"| 1 | ![](figures/dq_1_inflow_dist.svg) | Thu nhập lệch phải (lognormal); {rf['n_missing_inflow']} người thiếu thu nhập không vẽ |",
        "| 2 | ![](figures/dq_2_default_by_archetype.svg) | " +
        " < ".join(f"{a} {_pct(v)}" for a, v in rf["default_by_arch"].items()) + " |",
        f"| 3 | ![](figures/dq_3_late_rate_by_month.svg) | Tháng 1–12: {_pct(lbm.loc[1:12].mean())}; tháng 13–24: {_pct(lbm.loc[13:24].mean())} "
        "(người vỡ hụi bỏ góp trong cửa sổ nhãn) |",
        "| 4 | ![](figures/dq_4_c_and_N.svg) | Mức góp và số kỳ theo trọng số của bộ sinh; mọi dây niêm yết được (L7) |",
        "| 5 | ![](figures/dq_5_corr_matrix.svg) | Tương quan giữa đặc trưng và nhãn đúng hướng dự kiến (mục 3) |",
        f"| 6 | ![](figures/dq_6_interactions_per_user.svg) | Trung vị {gf['inter_median']:g} tương tác / người |",
        "",
    ]
    if risk is not None:
        rho = risk[FEATURES + ["default"]].corr(method="spearman")["default"]
        md += ["## 3. Hướng tác động đơn biến (Spearman với nhãn)", "",
               _table([[f, f"{'+' if EXPECTED_RISK_DIRECTION[f] > 0 else '−'}", f"{rho[f]:+.3f}",
                        "✔" if np.sign(rho[f]) == EXPECTED_RISK_DIRECTION[f] else "✘"] for f in FEATURES],
                      ["Đặc trưng", "Hướng dự kiến", "ρ với `default`", "Khớp"]), ""]
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "data_quality.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # ---- từ điển đặc trưng (2.4 + 2.5) ----
    dd = ["# Từ điển đặc trưng (Bước 2.4, 2.5)", "",
          f"Sinh lúc {now} từ `data/processed/*.parquet` ({env}). Thống kê tính trên toàn bộ dữ liệu; "
          "winsorize p1–p99 fit trên tập train ở Bước 3.1.", ""]
    if risk is not None:
        d = risk[FEATURES].describe(percentiles=[0.01, 0.5, 0.99]).T
        dd += ["## 1. `risk_features.parquet` (A · Bước 2.4)", "",
               f"{len(risk):,} dòng; nhãn `default` (L8, tháng 13–24) = {_pct(risk['default'].mean())}; "
               f"`n_payment_periods` dùng cho luật THIN_FILE.".replace(",", "."), "",
               _table([[f, RISK_DEF[f][0], "+" if EXPECTED_RISK_DIRECTION[f] > 0 else "−", RISK_DEF[f][1],
                        _pct(risk[f].isna().mean()), _num(d.loc[f, "1%"]), _num(d.loc[f, "50%"]), _num(d.loc[f, "99%"])]
                       for f in FEATURES],
                      ["Đặc trưng", "Định nghĩa (tháng 1–12)", "Hướng rủi ro", "Thiếu dữ liệu", "% NaN", "p1", "p50", "p99"]), ""]
    if (PROC / "pref_features.parquet").exists():
        pf = pd.read_parquet(PROC / "pref_features.parquet")
        dd += ["## 2. `pref_features.parquet` (B · Bước 2.5)", "",
               "Đếm trên toàn bộ tương tác. **Bước 4.1/4.6 phải gọi lại `huirec.build_features.pref_features(..., until_ts=mốc_train)`** "
               "để không rò rỉ tập test. Lượt `join` không dùng làm đặc trưng (là nhãn của 4.6).", "",
               _table([[k, v, _num(pf[k].mean()), _num(pf[k].median())] for k, v in PREF_DEF.items()],
                      ["Cột", "Định nghĩa", "Trung bình", "Trung vị"]), ""]
    if (PROC / "group_features.parquet").exists():
        gdf = pd.read_parquet(PROC / "group_features.parquet")
        dd += ["## 3. `group_features.parquet` (B · Bước 2.5)", "",
               _table([[k, v, (_num(gdf[k].min()) + " – " + _num(gdf[k].max())) if gdf[k].dtype.kind in "if" else
                        ", ".join(f"{a}: {b}" for a, b in gdf[k].value_counts().items()) if gdf[k].dtype.kind != "b" else
                        f"{int(gdf[k].sum())}/{len(gdf)}"]
                       for k, v in GROUP_DEF.items() if k != "organizer_id"],
                      ["Cột", "Định nghĩa", "Miền / phân bố"]), ""]
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "feature_dictionary.md").write_text("\n".join(dd) + "\n", encoding="utf-8")

    summary = {"checks_total": len(checks), "checks_passed": sum(c["passed"] for c in checks), "blocking_fail": n_block_fail,
               "failed": [c["id"] for c in checks if not c["passed"]]}
    print(f"[2.3] {summary} → {REPORTS / 'data_quality.md'}, {FIG}, {DOCS / 'feature_dictionary.md'}")
    return summary


if __name__ == "__main__":
    main()
