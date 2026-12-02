"""
Phase 3 · Bước 3.5 (Người A): Hiệu chỉnh tham số B_0 trên tập validation & Backtest tổn thất.

Mục tiêu:
- Grid search B_0 trong policy["threshold"]["B0_grid"] trên tập validation:
  + Người dùng trung vị đủ điều kiện khoảng 40–60% số dây.
  + Tổn thất kỳ vọng thực nghiệm mỗi chỗ <= B_0.
- Backtest Monte Carlo trên tập test (không lọc vs có lọc Eligibility) + phân tích độ nhạy (LGD, PD_cap).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from huiscore.config import load_policy
from huiscore.scorecard import load_scorecard, score_from_features, split_dataset
from huiscore.threshold import build_reference_group_grid, threshold


def _score_users_batch(
    df: pd.DataFrame, artifact: dict[str, Any], policy: dict[str, Any]
) -> pd.DataFrame:
    """Chấm điểm hàng loạt cho DataFrame người dùng."""
    rows = []
    for rec in df.to_dict(orient="records"):
        res = score_from_features(rec, artifact, policy=policy)
        rows.append(
            {
                "user_id": int(rec["user_id"]),
                "score": int(res["score"]),
                "pd_12m": float(res["pd_12m"]),
                "thin_file": bool(res["thin_file"]),
                "default": int(rec["default"]),
                "burden_ratio": rec.get("burden_ratio"),
            }
        )
    return pd.DataFrame(rows)


def _evaluate_b0(
    scored_df: pd.DataFrame,
    groups_df: pd.DataFrame,
    b0: float,
    policy: dict[str, Any],
    lgd_override: float | None = None,
    pd_cap_override: float | None = None,
) -> dict[str, Any]:
    """Đánh giá tỷ lệ đủ điều kiện trung vị và tổn thất mô phỏng mỗi chỗ tại mức B0."""
    cfg = json.loads(json.dumps(policy))
    if lgd_override is not None:
        cfg["threshold"]["LGD"] = float(lgd_override)
    if pd_cap_override is not None:
        cfg["threshold"]["PD_cap"] = float(pd_cap_override)

    LGD = float(cfg["threshold"]["LGD"])
    max_burden = float(cfg["eligibility"]["max_burden"])
    thin_t = int(cfg["eligibility"]["thin_file"]["review_if_T_gt"])

    # Chỉ giữ dây hợp lệ để niêm yết (can_list)
    g_records = []
    for row in groups_df.itertuples(index=False):
        th = threshold(int(row.contribution), int(row.n_slots), float(row.period_m), slot=1, policy=cfg, b0_override=b0)
        if th["can_list"]:
            g_records.append(
                {
                    "group_id": int(row.group_id),
                    "contribution": int(row.contribution),
                    "n_slots": int(row.n_slots),
                    "ead": int(th["ead"]),
                    "threshold": int(th["threshold"]),
                }
            )
    if not g_records:
        return {
            "b0": b0,
            "n_listable_groups": 0,
            "median_eligible_rate": 0.0,
            "loss_per_seat_filtered": 0.0,
            "loss_per_seat_unfiltered": 0.0,
        }

    g_df = pd.DataFrame(g_records)
    u_scores = scored_df["score"].to_numpy(dtype=int)[:, None]
    u_default = scored_df["default"].to_numpy(dtype=float)[:, None]
    u_thin = scored_df["thin_file"].to_numpy(dtype=bool)[:, None]
    u_burden = scored_df["burden_ratio"].to_numpy(dtype=float)[:, None]

    g_thresh = g_df["threshold"].to_numpy(dtype=int)[None, :]
    g_ead = g_df["ead"].to_numpy(dtype=float)[None, :]

    # Kiểm tra các điều kiện rủi ro & khả năng chi trả cấp cặp (u, g) tại kỳ 1
    afford_ok = (~np.isnan(u_burden)) & (u_burden <= max_burden)
    not_thin_block = ~(u_thin & (g_thresh > thin_t))
    elig_matrix = afford_ok & not_thin_block & (u_scores >= g_thresh)

    elig_rates_per_user = elig_matrix.mean(axis=1)
    median_elig_rate = float(np.median(elig_rates_per_user))

    loss_matrix = u_default * g_ead * LGD
    loss_unfiltered = float(np.mean(loss_matrix))
    loss_filtered = float(np.mean(loss_matrix[elig_matrix])) if np.any(elig_matrix) else 0.0

    return {
        "b0": int(b0),
        "n_listable_groups": int(len(g_df)),
        "median_eligible_rate": median_elig_rate,
        "loss_per_seat_unfiltered": loss_unfiltered,
        "loss_per_seat_filtered": loss_filtered,
        "within_budget": bool(loss_filtered <= b0),
    }


def calibrate_and_backtest(
    features_path: str | Path = "data/processed/risk_features.parquet",
    scorecard_path: str | Path = "artifacts/scorecard.json",
    groups_path: str | Path = "data/raw/hui_groups.parquet",
    output_path: str | Path = "reports/policy_calibration.json",
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    """Chạy grid search B0 trên valid, chọn B0 tối ưu và backtest trên test + độ nhạy."""
    policy = load_policy(policy_path)
    artifact = load_scorecard(scorecard_path)
    df = pd.read_parquet(features_path)

    _, valid_df, test_df = split_dataset(df, policy)
    g_path = Path(groups_path)
    groups_df = pd.read_parquet(g_path) if g_path.exists() else build_reference_group_grid()

    valid_scored = _score_users_batch(valid_df, artifact, policy)
    test_scored = _score_users_batch(test_df, artifact, policy)

    b0_grid = [float(x) for x in policy["threshold"]["B0_grid"]]
    r_lo, r_hi = [float(x) for x in policy["threshold"]["target_median_eligible_rate"]]

    grid_results = [_evaluate_b0(valid_scored, groups_df, b0, policy) for b0 in b0_grid]

    # Chọn B0 đạt within_budget và có median_eligible_rate gần khoảng [0.40, 0.60] nhất
    def _rank_key(item: dict[str, Any]) -> tuple[int, float]:
        rate = item["median_eligible_rate"]
        dist = 0.0 if (r_lo <= rate <= r_hi) else min(abs(rate - r_lo), abs(rate - r_hi))
        return (0 if item["within_budget"] else 1, dist)

    best_valid = min(grid_results, key=_rank_key)
    chosen_b0 = float(best_valid["b0"])

    # Backtest cuối trên tập test (chưa từng dùng để chọn B0)
    test_backtest = _evaluate_b0(test_scored, groups_df, chosen_b0, policy)

    # Phân tích độ nhạy theo LGD và PD_cap trên test
    sensitivity: list[dict[str, Any]] = []
    for lgd_val in (0.4, 0.6, 0.8):
        for pd_cap_val in (0.20, 0.30, 0.40):
            res = _evaluate_b0(
                test_scored, groups_df, chosen_b0, policy, lgd_override=lgd_val, pd_cap_override=pd_cap_val
            )
            sensitivity.append({"LGD": lgd_val, "PD_cap": pd_cap_val, **res})

    payload = {
        "chosen_B0": int(chosen_b0),
        "valid_grid": grid_results,
        "test_backtest": test_backtest,
        "sensitivity": sensitivity,
    }

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Hiệu chỉnh B0 & backtest tổn thất (Bước 3.5).")
    parser.add_argument("--features", type=str, default="data/processed/risk_features.parquet")
    parser.add_argument("--scorecard", type=str, default="artifacts/scorecard.json")
    parser.add_argument("--groups", type=str, default="data/raw/hui_groups.parquet")
    parser.add_argument("--output", type=str, default="reports/policy_calibration.json")
    args = parser.parse_args()

    res = calibrate_and_backtest(
        features_path=args.features,
        scorecard_path=args.scorecard,
        groups_path=args.groups,
        output_path=args.output,
    )
    tb = res["test_backtest"]
    print(
        f"[3.5] B0 đề xuất={res['chosen_B0']:,} VNĐ | Test backtest: "
        f"median_elig={tb['median_eligible_rate']:.1%}, "
        f"loss_unfiltered={tb['loss_per_seat_unfiltered']:,.0f} đ, "
        f"loss_filtered={tb['loss_per_seat_filtered']:,.0f} đ (within_budget={tb['within_budget']})."
    )


if __name__ == "__main__":
    main()
