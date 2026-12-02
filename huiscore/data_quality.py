"""
Phase 2 · Bước 2.3 (Người A): Kiểm tra chất lượng dữ liệu rủi ro & EDA (làm 1 lần duy nhất).

Chức năng:
1. Kiểm tra hợp đồng dữ liệu bằng assert (khóa, miền giá trị, logic status/paid_amount/days_late).
2. Kiểm tra logic nhân quả: tỷ lệ vỡ nợ (W_label) tăng đơn điệu theo archetype rủi ro.
3. Xuất 3 biểu đồ EDA phần Risk vào reports/figures/ và báo cáo reports/data_quality_risk.md.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from huiscore.config import load_policy
from huiscore.generate_data import ARCHETYPES


def compute_default_labels(payments_df: pd.DataFrame, policy: dict[str, Any]) -> pd.Series:
    """Tính nhãn vỡ nợ Y_u từ cửa sổ kết quả W_label = [13, 24] theo luật L8."""
    perf_start, perf_end = policy["label"]["perf_window"]
    consec_req = int(policy["label"]["consecutive_missed_ge"])
    late_gt = int(policy["label"]["days_late_gt"])

    perf = (
        payments_df[payments_df["month"].between(perf_start, perf_end)]
        .sort_values(["user_id", "month"])
        .copy()
    )

    def _is_user_default(grp: pd.DataFrame) -> int:
        if (grp["days_late"] > late_gt).any():
            return 1
        streak = 0
        for st in grp["status"]:
            if st == "missed":
                streak += 1
                if streak >= consec_req:
                    return 1
            else:
                streak = 0
        return 0

    labels = perf.groupby("user_id", sort=True).apply(_is_user_default, include_groups=False)
    labels.name = "default"
    return labels


def run_data_quality_checks(
    raw_dir: str | Path = "data/raw",
    report_path: str | Path = "reports/data_quality_risk.md",
    figures_dir: str | Path = "reports/figures",
    policy_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Chạy kiểm tra chất lượng dữ liệu rủi ro và xuất báo cáo + 3 biểu đồ EDA."""
    policy = load_policy(policy_path)
    raw_path = Path(raw_dir)
    users_df = pd.read_parquet(raw_path / "users.parquet")
    payments_df = pd.read_parquet(raw_path / "payments_monthly.parquet")
    labels = compute_default_labels(payments_df, policy)

    checks: list[dict[str, Any]] = []

    def _add_check(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    # 1. Khóa chính và số lượng
    n_expected = int(policy["data_generation"]["n_users"])
    _add_check(
        "Số lượng & khóa user_id",
        len(users_df) == n_expected and users_df["user_id"].is_unique,
        f"rows={len(users_df)}, unique_ids={users_df['user_id'].nunique()}",
    )

    # 2. Khóa ngoại payments -> users
    orphan_users = set(payments_df["user_id"].unique()) - set(users_df["user_id"].unique())
    _add_check(
        "Khóa ngoại payments_monthly.user_id",
        len(orphan_users) == 0,
        f"orphan_user_ids={len(orphan_users)}",
    )

    # 3. Miền giá trị hợp lệ
    valid_months = payments_df["month"].between(1, int(policy["data_generation"]["n_months"])).all()
    valid_status = payments_df["status"].isin(["on_time", "late", "missed"]).all()
    non_neg_money = (
        (users_df["obligations_month"] >= 0).all()
        and (users_df["balance_avg"] >= 0).all()
        and (users_df["inflow_month_avg"].dropna() >= 0).all()
        and (payments_df["due_amount"] >= 0).all()
        and (payments_df["paid_amount"] >= 0).all()
    )
    _add_check(
        "Miền giá trị tháng, trạng thái và tiền tệ",
        bool(valid_months and valid_status and non_neg_money),
        f"valid_months={valid_months}, valid_status={valid_status}, non_neg_money={non_neg_money}",
    )

    # 4. Logic nghiệp vụ thanh toán: missed => paid_amount == 0 & days_late > 0; on_time => days_late == 0
    missed_rows = payments_df[payments_df["status"] == "missed"]
    on_time_rows = payments_df[payments_df["status"] == "on_time"]
    missed_ok = bool((missed_rows["paid_amount"] == 0).all() and (missed_rows["days_late"] > 0).all())
    on_time_ok = bool((on_time_rows["days_late"] == 0).all())
    _add_check(
        "Tính nhất quán status vs paid_amount & days_late",
        missed_ok and on_time_ok,
        f"missed_ok={missed_ok} (n={len(missed_rows)}), on_time_ok={on_time_ok} (n={len(on_time_rows)})",
    )

    # 5. Kịch bản biên
    thin_pct = float((users_df["tenure_months"] < 3).mean())
    miss_inflow_pct = float(users_df["inflow_month_avg"].isna().mean())
    _add_check(
        "Kịch bản biên (hồ sơ mỏng ~10%, thiếu inflow ~5%)",
        0.07 <= thin_pct <= 0.13 and 0.03 <= miss_inflow_pct <= 0.07,
        f"thin_file={thin_pct:.2%}, missing_inflow={miss_inflow_pct:.2%}",
    )

    # 6. Logic nhân quả: tỷ lệ vỡ nợ tăng đơn điệu theo archetype
    merged = users_df[["user_id", "archetype"]].merge(
        labels.reset_index(), on="user_id", how="inner"
    )
    arch_rates = (
        merged.groupby("archetype")["default"]
        .mean()
        .reindex(list(ARCHETYPES))
    )
    monotonic = bool(arch_rates.is_monotonic_increasing)
    rate_str = ", ".join(f"{k}={v:.2%}" for k, v in arch_rates.items())
    _add_check(
        "Logic nhân quả: tỷ lệ vỡ nợ tăng đơn điệu theo archetype",
        monotonic,
        rate_str,
    )

    # 7. Xuất 3 biểu đồ EDA phần Risk
    fig_dir = Path(figures_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 150, "axes.grid": True, "grid.alpha": 0.25})

    # Biểu đồ 1: Phân phối inflow (triệu VNĐ, thang log)
    fig, ax = plt.subplots(figsize=(7, 4))
    inflow_m = users_df["inflow_month_avg"].dropna().astype(float) / 1e6
    ax.hist(np.log10(np.maximum(inflow_m, 0.1)), bins=40, color="#d82d8b", alpha=0.85, edgecolor="white")
    ax.set_title("Phân phối dòng tiền vào hàng tháng (log10 triệu VNĐ)")
    ax.set_xlabel("log10(inflow_month_avg / 1 triệu VNĐ)")
    ax.set_ylabel("Số người dùng")
    fig.tight_layout()
    fig.savefig(fig_dir / "eda_inflow_dist.png")
    plt.close(fig)

    # Biểu đồ 2: Tỷ lệ vỡ nợ theo archetype
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(arch_rates.index.tolist(), (arch_rates.values * 100.0), color=["#2ca02c", "#1f77b4", "#ff7f0e", "#d62728"])
    ax.set_title("Tỷ lệ vỡ nợ tăng đơn điệu theo nhóm rủi ro ẩn (archetype)")
    ax.set_ylabel("Tỷ lệ vỡ nợ (%)")
    for idx, val in enumerate(arch_rates.values * 100.0):
        ax.text(idx, val + 0.4, f"{val:.1f}%", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(fig_dir / "eda_default_by_archetype.png")
    plt.close(fig)

    # Biểu đồ 3: Tỷ lệ trễ / missed theo tháng (1..24)
    monthly = (
        payments_df.assign(is_issue=payments_df["status"] != "on_time")
        .groupby("month")["is_issue"]
        .mean()
        * 100.0
    )
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(monthly.index, monthly.values, marker="o", color="#b0006d", linewidth=2)
    ax.axvline(12.5, color="#333333", linestyle="--", label="Ranh giới W_obs | W_label")
    ax.set_title("Tỷ lệ kỳ thanh toán trễ hoặc bỏ lỡ theo tháng (1–24)")
    ax.set_xlabel("Tháng")
    ax.set_ylabel("Tỷ lệ trễ/missed (%)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(fig_dir / "eda_late_rate_by_month.png")
    plt.close(fig)

    # 8. Ghi báo cáo data_quality_risk.md
    rep_path = Path(report_path)
    rep_path.parent.mkdir(parents=True, exist_ok=True)
    overall_default = float(labels.mean())
    lines = [
        "# Báo cáo Kiểm tra Chất lượng Dữ liệu Rủi ro (Bước 2.3 — Người A)",
        "",
        f"- **Tổng số người dùng:** {len(users_df):,}",
        f"- **Tổng số dòng thanh toán:** {len(payments_df):,}",
        f"- **Tỷ lệ vỡ nợ thực tế (W_label 13–24):** {overall_default:.2%}",
        "",
        "## Bảng kiểm tra đạt / không đạt",
        "",
        "| Hạng mục | Trạng thái | Chi tiết |",
        "| :--- | :---: | :--- |",
    ]
    for c in checks:
        badge = "PASS" if c["passed"] else "FAIL"
        lines.append(f"| {c['name']} | {badge} | {c['detail']} |")

    lines.extend(
        [
            "",
            "## Biểu đồ EDA phần Risk",
            "- `reports/figures/eda_inflow_dist.png`",
            "- `reports/figures/eda_default_by_archetype.png`",
            "- `reports/figures/eda_late_rate_by_month.png`",
            "",
        ]
    )
    rep_path.write_text("\n".join(lines), encoding="utf-8")

    failed = [c for c in checks if not c["passed"]]
    assert not failed, f"Kiểm tra chất lượng dữ liệu thất bại: {failed}"
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiểm tra chất lượng dữ liệu rủi ro (Bước 2.3).")
    parser.add_argument("--raw-dir", type=str, default="data/raw")
    parser.add_argument("--report", type=str, default="reports/data_quality_risk.md")
    parser.add_argument("--figures-dir", type=str, default="reports/figures")
    args = parser.parse_args()

    checks = run_data_quality_checks(
        raw_dir=args.raw_dir, report_path=args.report, figures_dir=args.figures_dir
    )
    print(f"[2.3] Tất cả {len(checks)}/{len(checks)} kiểm tra chất lượng dữ liệu rủi ro đều PASS.")


if __name__ == "__main__":
    main()
