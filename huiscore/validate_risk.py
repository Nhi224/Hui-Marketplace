"""
Phase 3 · Bước 3.7 & 3.8 (Người A):
- Kiểm định Risk Engine 1 lần duy nhất trên tập test đã khóa (AUC, Gini, KS, Brier, ECE, dấu truth.json, PSI 3 seed).
- Xuất reports/risk_report.md và 3 biểu đồ phần Risk (phục vụ luôn Bước 6.1).
- Xuất toàn bộ artifact đóng băng (Bước 3.8): user_scores.parquet, group_thresholds.parquet, manifest_huiscore.json.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, roc_auc_score

from huiscore.calibrate_policy import calibrate_and_backtest
from huiscore.config import load_policy
from huiscore.features import compute_risk_features
from huiscore.generate_data import generate_risk_data
from huiscore.scorecard import (
    compute_ece,
    load_scorecard,
    score_from_features,
    split_dataset,
)
from huiscore.threshold import build_group_thresholds, threshold


def compute_ks(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """Tính Kolmogorov-Smirnov statistic giữa nhóm Bad (y=1) và Good (y=0)."""
    order = np.argsort(y_prob)
    y_sorted = y_true[order]
    n_bad = max(int(np.sum(y_sorted == 1)), 1)
    n_good = max(int(np.sum(y_sorted == 0)), 1)
    cdf_bad = np.cumsum(y_sorted == 1) / n_bad
    cdf_good = np.cumsum(y_sorted == 0) / n_good
    return float(np.max(np.abs(cdf_bad - cdf_good)))


def compute_psi(base_scores: np.ndarray, target_scores: np.ndarray, n_bins: int = 10) -> float:
    """Tính Population Stability Index (PSI) của phân phối Hụi Score trên [0, 100]."""
    edges = np.linspace(0.0, 100.0, n_bins + 1)
    base_counts, _ = np.histogram(base_scores, bins=edges)
    targ_counts, _ = np.histogram(target_scores, bins=edges)
    # Làm trơn nhẹ 0.5 để tránh chia 0 khi bin rỗng
    p = (base_counts + 0.5) / (len(base_scores) + 0.5 * n_bins)
    q = (targ_counts + 0.5) / (len(target_scores) + 0.5 * n_bins)
    return float(np.sum((p - q) * np.log(p / q)))


def _score_dataframe(
    df: pd.DataFrame, artifact: dict[str, Any], policy: dict[str, Any]
) -> pd.DataFrame:
    rows = [score_from_features(rec, artifact, policy=policy) for rec in df.to_dict(orient="records")]
    return pd.DataFrame(rows)


def _generate_risk_charts(
    y_test: np.ndarray,
    pd_test: np.ndarray,
    policy: dict[str, Any],
    cal_summary: dict[str, Any],
    figures_dir: Path,
) -> None:
    """Xuất 3 biểu đồ Risk (dùng cho risk_report.md và Slide Bước 6.1)."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 200, "axes.grid": True, "grid.alpha": 0.25})

    # 1. Reliability curve (10 bin)
    prob_true, prob_pred = calibration_curve(y_test, pd_test, n_bins=10, strategy="uniform")
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    ax.plot([0, 1], [0, 1], "k--", label="Hiệu chỉnh hoàn hảo (y = x)")
    ax.plot(prob_pred, prob_true, "o-", color="#d82d8b", linewidth=2, label="Hụi Score (Test)")
    ax.set_title("Đường cong hiệu chỉnh xác suất Hụi Score khớp sát tần suất thực tế")
    ax.set_xlabel("PD dự báo trung bình")
    ax.set_ylabel("Tỷ lệ vỡ nợ thực tế")
    ax.legend()
    fig.tight_layout()
    fig.savefig(figures_dir / "risk_calibration_curve.png")
    plt.close(fig)

    # 2. Bản đồ nhiệt T_g theo c x N
    c_vals = [200_000, 500_000, 1_000_000, 2_000_000, 5_000_000]
    n_vals = [6, 10, 12, 15, 20, 24]
    mat = np.zeros((len(c_vals), len(n_vals)), dtype=int)
    for i, c in enumerate(c_vals):
        for j, n in enumerate(n_vals):
            mat[i, j] = threshold(c, n, 1.0, slot=1, policy=policy)["threshold"]

    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    im = ax.imshow(mat, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(n_vals)), labels=[f"{n} kỳ" for n in n_vals])
    ax.set_yticks(range(len(c_vals)), labels=[f"{c // 1000:,}k" for c in c_vals])
    for i in range(len(c_vals)):
        for j in range(len(n_vals)):
            ax.text(j, i, str(mat[i, j]), ha="center", va="center", color="black", fontsize=9, fontweight="bold")
    fig.colorbar(im, ax=ax, label="Điểm tối thiểu T_g")
    ax.set_title("Điểm tối thiểu T_g tăng đơn điệu theo mức góp và số kỳ của dây hụi")
    ax.set_xlabel("Số phần / số kỳ (N)")
    ax.set_ylabel("Mức góp mỗi kỳ (c)")
    fig.tight_layout()
    fig.savefig(figures_dir / "risk_threshold_heatmap.png")
    plt.close(fig)

    # 3. Tổn thất mỗi chỗ có vs không có chính sách (Bước 3.5)
    tb = cal_summary["test_backtest"]
    b0 = float(cal_summary["chosen_B0"])
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    labels = ["Không áp chính sách", "Có lọc Eligibility"]
    vals = [tb["loss_per_seat_unfiltered"], tb["loss_per_seat_filtered"]]
    bars = ax.bar(labels, vals, color=["#8c8c8c", "#d82d8b"], width=0.5)
    ax.axhline(b0, color="#1f77b4", linestyle="--", linewidth=2, label=f"Ngân sách B0 = {int(b0):,} đ")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + b0 * 0.03, f"{v:,.0f} đ", ha="center", va="bottom", fontsize=9)
    ax.set_title("Chính sách ngưỡng giúp giữ tổn thất kỳ vọng mỗi chỗ trong ngân sách B0")
    ax.set_ylabel("Tổn thất mô phỏng trung bình / chỗ (VNĐ)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(figures_dir / "risk_loss_backtest.png")
    plt.close(fig)


def validate_and_export(
    features_path: str | Path = "data/processed/risk_features.parquet",
    truth_path: str | Path = "data/raw/truth.json",
    scorecard_path: str | Path = "artifacts/scorecard.json",
    groups_path: str | Path = "data/raw/hui_groups.parquet",
    calibration_path: str | Path = "reports/policy_calibration.json",
    report_path: str | Path = "reports/risk_report.md",
    figures_dir: str | Path = "reports/figures",
    artifacts_dir: str | Path = "artifacts",
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    """Chạy kiểm định Bước 3.7 trên tập test & xuất artifact đóng băng Bước 3.8."""
    policy = load_policy(policy_path)
    artifact = load_scorecard(scorecard_path)
    df = pd.read_parquet(features_path)
    truth = json.loads(Path(truth_path).read_text(encoding="utf-8"))

    _, _, test_df = split_dataset(df, policy)
    test_scored = _score_dataframe(test_df, artifact, policy)
    y_test = test_df["default"].to_numpy(dtype=int)
    pd_test = test_scored["pd_12m"].to_numpy(dtype=float)

    test_auc = float(roc_auc_score(y_test, pd_test))
    test_gini = 2.0 * test_auc - 1.0
    test_ks = compute_ks(y_test, pd_test)
    test_brier = float(brier_score_loss(y_test, pd_test))
    test_ece = compute_ece(y_test, pd_test, n_bins=int(policy["model"]["calibration"]["n_bins_ece"]))

    # Đối chiếu dấu hiệu dụng với truth.json
    sign_checks = []
    for col in artifact["selected_features"]:
        expected = int(truth["expected_signs"][col])
        actual = int(artifact["features"][col]["effective_risk_sign"])
        sign_checks.append(actual == expected)
    sign_match_ratio = float(np.mean(sign_checks))

    # Kiểm tra ổn định PSI giữa 3 seed sinh dữ liệu
    base_scores = test_scored["score"].to_numpy(dtype=float)
    psi_values: dict[str, float] = {}
    with tempfile.TemporaryDirectory() as tmpdir:
        for alt_seed in (101, 202):
            sub_dir = Path(tmpdir) / f"seed_{alt_seed}"
            generate_risk_data(seed=alt_seed, output_dir=sub_dir, policy_path=policy_path)
            u_alt = pd.read_parquet(sub_dir / "users.parquet")
            p_alt = pd.read_parquet(sub_dir / "payments_monthly.parquet")
            f_alt = compute_risk_features(u_alt, p_alt, policy=policy, include_label=True)
            s_alt = _score_dataframe(f_alt, artifact, policy)["score"].to_numpy(dtype=float)
            psi_values[f"seed_{alt_seed}"] = compute_psi(base_scores, s_alt)
    max_psi = max(psi_values.values()) if psi_values else 0.0

    # Đọc hoặc chạy lại hiệu chỉnh & backtest B0
    cal_file = Path(calibration_path)
    if cal_file.exists():
        cal_summary = json.loads(cal_file.read_text(encoding="utf-8"))
    else:
        cal_summary = calibrate_and_backtest(
            features_path=features_path,
            scorecard_path=scorecard_path,
            groups_path=groups_path,
            output_path=calibration_path,
            policy_path=policy_path,
        )

    _generate_risk_charts(y_test, pd_test, policy, cal_summary, Path(figures_dir))

    # Bước 3.8: Xuất user_scores.parquet, group_thresholds.parquet & manifest
    art_dir = Path(artifacts_dir)
    art_dir.mkdir(parents=True, exist_ok=True)
    all_scored = _score_dataframe(df, artifact, policy)
    all_scored.to_parquet(art_dir / "user_scores.parquet", index=False)
    groups_th_df = build_group_thresholds(
        groups_path=groups_path, output_path=art_dir / "group_thresholds.parquet", policy_path=policy_path
    )

    manifest = {
        "tag": "huiscore-v1",
        "policy_version": policy["meta"]["policy_version"],
        "scorecard_hash": artifact["artifact_hash"],
        "n_users_scored": int(len(all_scored)),
        "n_groups_thresholded": int(len(groups_th_df)),
        "test_metrics": {
            "auc": test_auc,
            "gini": test_gini,
            "ks": test_ks,
            "brier": test_brier,
            "ece": test_ece,
            "truth_sign_match_ratio": sign_match_ratio,
            "psi_by_seed": psi_values,
            "max_psi": max_psi,
        },
    }
    (art_dir / "manifest_huiscore.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Ghi báo cáo risk_report.md
    targets = policy["model"]["validation_targets"]
    rep = [
        "# Báo cáo Kiểm định Risk Engine (`huiscore-v1`)",
        "",
        f"- **Artifact hash:** `{artifact['artifact_hash']}` · **Policy:** `{policy['meta']['policy_version']}`",
        f"- **Kích thước tập test (khóa):** {len(test_df):,} hồ sơ",
        "",
        "## 1. Kết quả kiểm định trên tập test",
        "",
        "| Hạng mục | Chỉ số | Kết quả | Ngưỡng đạt | Trạng thái |",
        "| :--- | :--- | :---: | :---: | :---: |",
        f"| Phân biệt | AUC | {test_auc:.4f} | >= {targets['min_auc']:.2f} | {'PASS' if test_auc >= targets['min_auc'] else 'FAIL'} |",
        f"| Phân biệt | Gini | {test_gini:.4f} | — | Báo cáo |",
        f"| Phân biệt | KS | {test_ks:.4f} | — | Báo cáo |",
        f"| Hiệu chỉnh | Brier score | {test_brier:.4f} | — | Báo cáo |",
        f"| Hiệu chỉnh | ECE (10 bin) | {test_ece:.4f} | <= {policy['model']['calibration']['max_ece_target']:.2f} | {'PASS' if test_ece <= policy['model']['calibration']['max_ece_target'] else 'FAIL'} |",
        f"| Đúng bản chất | Khớp dấu `truth.json` | {sign_match_ratio:.0%} | 100% | {'PASS' if sign_match_ratio == 1.0 else 'FAIL'} |",
        f"| Ổn định | Max PSI (3 seed) | {max_psi:.4f} | < {targets['max_psi_seeds']:.2f} | {'PASS' if max_psi < targets['max_psi_seeds'] else 'FAIL'} |",
        "",
        "## 2. Backtest chính sách ngưỡng (Bước 3.5)",
        "",
        f"- **Ngân sách $B_0$ đề xuất:** {cal_summary['chosen_B0']:,} VNĐ/chỗ",
        f"- **Tỷ lệ đủ điều kiện trung vị (Test):** {cal_summary['test_backtest']['median_eligible_rate']:.1%}",
        f"- **Tổn thất trung bình / chỗ (Không lọc):** {cal_summary['test_backtest']['loss_per_seat_unfiltered']:,.0f} VNĐ",
        f"- **Tổn thất trung bình / chỗ (Có lọc Eligibility):** {cal_summary['test_backtest']['loss_per_seat_filtered']:,.0f} VNĐ",
        "",
        "## 3. Biểu đồ đính kèm",
        "- `reports/figures/risk_calibration_curve.png`",
        "- `reports/figures/risk_threshold_heatmap.png`",
        "- `reports/figures/risk_loss_backtest.png`",
        "",
    ]
    rep_file = Path(report_path)
    rep_file.parent.mkdir(parents=True, exist_ok=True)
    rep_file.write_text("\n".join(rep), encoding="utf-8")

    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Kiểm định Risk Engine & xuất artifact (Bước 3.7–3.8).")
    parser.add_argument("--features", type=str, default="data/processed/risk_features.parquet")
    parser.add_argument("--truth", type=str, default="data/raw/truth.json")
    parser.add_argument("--scorecard", type=str, default="artifacts/scorecard.json")
    parser.add_argument("--groups", type=str, default="data/raw/hui_groups.parquet")
    args = parser.parse_args()

    m = validate_and_export(
        features_path=args.features,
        truth_path=args.truth,
        scorecard_path=args.scorecard,
        groups_path=args.groups,
    )
    tm = m["test_metrics"]
    print(
        f"[3.7–3.8] {m['tag']} (hash={m['scorecard_hash']}): "
        f"test_AUC={tm['auc']:.4f}, test_ECE={tm['ece']:.4f}, "
        f"sign_match={tm['truth_sign_match_ratio']:.0%}, max_PSI={tm['max_psi']:.4f}, "
        f"users_scored={m['n_users_scored']}."
    )


if __name__ == "__main__":
    main()
