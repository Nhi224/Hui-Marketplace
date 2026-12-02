"""
Phase 3 · Bước 3.6 (Người A): Eligibility Engine (5 luật theo thứ tự bảng A4)
và kiểm tra điều kiện niêm yết của Chủ hụi (L4, L7, P2).

Bàn giao v0 cho B (Phase 4) và tích hợp vào FastAPI (Phase 5).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from huiscore.config import load_policy
from huiscore.scorecard import load_scorecard, score_from_features
from huiscore.threshold import max_contribution, threshold


def evaluate_eligibility(
    user_row: dict[str, Any],
    group_row: dict[str, Any],
    user_score: int,
    thin_file: bool,
    slot: int | None = None,
    active_groups: int = 0,
    active_hui_monthly: float = 0.0,
    already_joined: bool = False,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Hàm thuần đánh giá 5 luật Eligibility theo thứ tự bảng A4, dừng ở luật đầu không đạt.
    """
    cfg = policy if policy is not None else load_policy()
    elig_cfg = cfg["eligibility"]

    uid = int(user_row["user_id"])
    gid = int(group_row["group_id"])
    k = 1 if slot is None else int(slot)

    c_g = int(group_row["contribution"])
    n_slots = int(group_row["n_slots"])
    p_g = float(group_row["period_m"])

    th_info = threshold(c_g, n_slots, p_g, slot=k, policy=cfg)
    t_gk = int(th_info["threshold"])

    def _result(status: str, reasons: list[str], gap: int = 0) -> dict[str, Any]:
        return {
            "user_id": uid,
            "group_id": gid,
            "slot": k,
            "status": status,
            "reasons": reasons,
            "gap": int(gap),
            "score": int(user_score),
            "threshold": t_gk,
        }

    # Luật 1: Dây đang mở, còn chỗ và chưa tham gia
    if str(group_row.get("status", "open")) != "open":
        return _result("NOT_ELIGIBLE", ["CLOSED"])
    if int(group_row.get("filled", 0)) >= n_slots:
        return _result("NOT_ELIGIBLE", ["FULL"])
    if already_joined:
        return _result("NOT_ELIGIBLE", ["ALREADY_JOINED"])

    # Luật 2: Giới hạn số dây đang chạy (< 3)
    if int(active_groups) >= int(elig_cfg["max_active_groups"]):
        return _result("NOT_ELIGIBLE", ["MAX_GROUPS"])

    # Luật 3: Khả năng chi trả (tất cả quy đổi về VNĐ/tháng)
    inflow_raw = user_row.get("inflow_month_avg")
    if inflow_raw is None or pd.isna(inflow_raw) or float(inflow_raw) <= 0.0:
        return _result("NOT_ELIGIBLE", ["AFFORDABILITY"])

    inflow_m = float(inflow_raw)
    oblig_m = float(user_row.get("obligations_month", 0.0))
    new_hui_m = float(c_g) / p_g
    total_burden = (oblig_m + float(active_hui_monthly) + new_hui_m) / inflow_m
    if total_burden > float(elig_cfg["max_burden"]):
        return _result("NOT_ELIGIBLE", ["AFFORDABILITY"])

    # Luật 4: Hồ sơ mỏng & T_{g,k} > 50 -> REVIEW_REQUIRED
    if thin_file and t_gk > int(elig_cfg["thin_file"]["review_if_T_gt"]):
        return _result("REVIEW_REQUIRED", ["THIN_FILE"])

    # Luật 5: Điểm Hụi Score >= T_{g,k}
    if int(user_score) < t_gk:
        return _result("NOT_ELIGIBLE", ["SCORE_BELOW"], gap=t_gk - int(user_score))

    return _result("ELIGIBLE", [], gap=0)


def check_organizer_listing(
    organizer_score: int,
    c: int,
    N: int,
    p: float,
    organizer_active_groups: int = 0,
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Kiểm tra luật chủ hụi (L4), chặn niêm yết theo T^{raw} (L7) và cờ thông báo UBND (P2)."""
    cfg = policy if policy is not None else load_policy()
    th_info = threshold(c, N, p, slot=1, policy=cfg)
    c_max = max_contribution(organizer_score, N, p, slot=1, policy=cfg)

    notify_groups = int(organizer_active_groups) + 1 >= int(cfg["rules"]["notify_organizer_groups_ge"])
    notify_required = bool(th_info["notify_required"] or notify_groups)

    reasons: list[str] = []
    if not th_info["can_list"]:
        reasons.append("THRESHOLD_EXCEEDS_MAX")
    if int(organizer_score) < int(th_info["threshold"]):
        reasons.append("ORGANIZER_SCORE_BELOW")

    return {
        **th_info,
        "can_list": bool(len(reasons) == 0),
        "reasons": reasons,
        "suggested_max_contribution": c_max,
        "notify_required": notify_required,
    }


def eligibility(
    uid: int,
    gid: int,
    slot: int | None = None,
    users_path: str | Path = "data/raw/users.parquet",
    features_path: str | Path = "data/processed/risk_features.parquet",
    groups_path: str | Path = "data/raw/hui_groups.parquet",
    scorecard_path: str | Path = "artifacts/scorecard.json",
    active_groups: int = 0,
    active_hui_monthly: float = 0.0,
    already_joined: bool = False,
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    """Hàm mức cao khớp hợp đồng API Bước 1.4: eligibility(uid, gid, slot=None)."""
    cfg = load_policy(policy_path)
    artifact = load_scorecard(scorecard_path)

    users_df = pd.read_parquet(users_path)
    feat_df = pd.read_parquet(features_path)
    groups_df = pd.read_parquet(groups_path)

    u_raw = users_df[users_df["user_id"] == int(uid)]
    u_feat = feat_df[feat_df["user_id"] == int(uid)]
    g_raw = groups_df[groups_df["group_id"] == int(gid)]

    if u_raw.empty or u_feat.empty:
        raise ValueError(f"Không tìm thấy user_id={uid}")
    if g_raw.empty:
        raise ValueError(f"Không tìm thấy group_id={gid}")

    score_res = score_from_features(u_feat.iloc[0].to_dict(), artifact, policy=cfg)
    return evaluate_eligibility(
        user_row=u_raw.iloc[0].to_dict(),
        group_row=g_raw.iloc[0].to_dict(),
        user_score=int(score_res["score"]),
        thin_file=bool(score_res["thin_file"]),
        slot=slot,
        active_groups=active_groups,
        active_hui_monthly=active_hui_monthly,
        already_joined=already_joined,
        policy=cfg,
    )
