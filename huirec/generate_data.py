"""Bước 2.2 (B · PX-01 REC): sinh hui_groups, user_prefs, interactions và choice_truth.json. [AB-mới]

Cần chạy SAU Bước 2.1 (đọc users.parquet để sở thích tương quan log–log với thu nhập, Lộ trình 2.2).

Lựa chọn của người dùng sinh từ mô hình lựa chọn rời rạc (MNL, Gumbel-max) với tiện ích ẩn U* có DẠNG HÀM KHÁC
hàm xếp hạng R(u,g) của Bước 4.4 (Lộ trình 2.2; PX-01 §3.3(g)), để đánh giá ở 4.6 không thành vòng lặp tự khẳng định:

    U*_ug = b_budget(c_g; c_pref, c_max_user)              bậc thang theo ngân sách (R dùng Gaussian trong log)
          − κ_dur · |M_g − D_pref|                         tuyến tính theo trị tuyệt đối (R dùng Gaussian)
          + β_goal · 1[M_g ≤ H_u]                          bậc thang (R dùng phạt mũ)
          + β_half · θ_u · 1[p_g = 0,5]                    khẩu vị kỳ nửa tháng (R không có)
          + β_fill · fill_g + δ_g                          hiệu ứng đám đông + độ phổ biến riêng của dây
          + Gumbel(0, 1)
U* không dùng điểm rủi ro, ngưỡng hay Eligibility.

Phễu mỗi phiên: xem (top-v theo Gumbel-max trong tập ứng viên ngẫu nhiên) → lưu (σ(U* − τ_save)) → tham gia (≤ 1/phiên,
≤ max_active_groups/người). Khóa (user_id, group_id, event) duy nhất: giữ lần đầu.

Chạy:  python -m huirec.generate_data            (sau python -m huiscore.generate_data)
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
from huiscore.threshold import can_list

GOALS = ["tích lũy", "cần vốn", "linh hoạt"]
TS0 = 1_793_491_200  # 2026-11-01 00:00:00 UTC — mốc thời gian tương tác (giây Unix)


@dataclass
class RecGenParams:
    contribution_weights: list[float] = field(default_factory=lambda: [0.15, 0.20, 0.25, 0.20, 0.12, 0.08])
    n_slots_weights: list[float] = field(default_factory=lambda: [0.15, 0.20, 0.30, 0.15, 0.12, 0.08])
    period_weights: dict[str, float] = field(default_factory=lambda: {"0.5": 0.3, "1.0": 0.7})
    status_weights: dict[str, float] = field(default_factory=lambda: {"open": 0.85, "full": 0.10, "closed": 0.05})
    n_organizer_pool: int = 100
    organizer_min_tenure: int = 12
    pref_share_of_inflow_ln: float = float(np.log(0.06))   # ln c_pref ≈ ln inflow + ln 0,06 + N(0, 0,3²)
    pref_noise_sd: float = 0.3
    pref_round_vnd: int = 50_000
    duration_mean: float = 10.0
    duration_sd: float = 4.0
    goal_probs: list[float] = field(default_factory=lambda: [0.45, 0.35, 0.20])
    horizon_mean: dict[str, float] = field(default_factory=lambda: {"tích lũy": 12.0, "cần vốn": 6.0, "linh hoạt": 18.0})
    horizon_sd: dict[str, float] = field(default_factory=lambda: {"tích lũy": 6.0, "cần vốn": 3.0, "linh hoạt": 6.0})
    max_contrib_mult: tuple[float, float] = (1.2, 2.0)
    # tiện ích ẩn U*
    b_within_pref: float = 1.2
    b_within_max: float = 0.4
    b_over_max: float = -2.5
    kappa_dur: float = 0.15
    beta_goal: float = 0.8
    beta_half: float = 0.6
    theta_sd: float = 1.0
    beta_fill: float = 0.6
    delta_sd: float = 0.4
    # phễu
    cold_start_share: float = 0.15
    sessions_extra_poisson: float = 0.8     # đã dò để tổng tương tác ≈ 30.000 (bản đầu 39.649)
    candidates_per_session: int = 15
    views_extra_poisson: float = 1.5
    max_views_per_session: int = 6
    tau_save: float = 1.5                   # bản đầu 0,5 cho 68% lượt xem được lưu — quá cao
    tau_join: float = 1.0


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _gen_groups(rng, P, users: pd.DataFrame, gp: RecGenParams) -> pd.DataFrame:
    D = P["data_sim"]
    n_groups = int(D["n_groups"])
    c_lv, n_lv = D["contribution_levels"], D["n_slots_levels"]
    p_lv = [float(x) for x in gp.period_weights]
    p_w = list(gp.period_weights.values())
    rows = []
    pool = users.loc[users["tenure_months"] >= gp.organizer_min_tenure, "user_id"].to_numpy()
    organizers = rng.choice(pool, size=gp.n_organizer_pool, replace=False)
    st_names, st_w = list(gp.status_weights), list(gp.status_weights.values())
    gid = 1
    while len(rows) < n_groups:
        c = int(rng.choice(c_lv, p=gp.contribution_weights))
        N = int(rng.choice(n_lv, p=gp.n_slots_weights))
        p = float(rng.choice(p_lv, p=p_w))
        if not can_list(c, N, p, P):          # L7: chỉ niêm yết dây có T_raw(kỳ 1) ≤ T_max
            continue
        status = str(rng.choice(st_names, p=st_w))
        filled = N if status == "full" else int(rng.integers(1, N))   # chủ hụi giữ kỳ 1 → filled ≥ 1
        start = {"open": 13 + int(rng.integers(0, 3)), "full": 13, "closed": int(rng.integers(1, 13))}[status]
        rows.append({"group_id": gid, "contribution": c, "n_slots": N, "period_m": p, "filled": filled,
                     "status": status, "organizer_id": int(rng.choice(organizers)), "start_month": start})
        gid += 1
    return pd.DataFrame(rows)


def _gen_prefs(rng, users: pd.DataFrame, gp: RecGenParams) -> pd.DataFrame:
    n = len(users)
    inflow = users["inflow_month_avg"].astype("float64")
    inflow = inflow.fillna(inflow.median()).to_numpy()            # thiếu thu nhập → trung vị (chỉ để sinh sở thích)
    ln_pref = np.log(inflow) + gp.pref_share_of_inflow_ln + rng.normal(0, gp.pref_noise_sd, n)
    pref = np.clip(np.round(np.exp(ln_pref) / gp.pref_round_vnd) * gp.pref_round_vnd, 100_000, 10_000_000).astype(np.int64)
    dur = np.clip(np.round(rng.normal(gp.duration_mean, gp.duration_sd, n) * 2) / 2, 3, 24)
    goal_idx = rng.choice(len(GOALS), size=n, p=gp.goal_probs)
    goal = np.array(GOALS)[goal_idx]
    hz = np.array([rng.normal(gp.horizon_mean[g], gp.horizon_sd[g]) for g in goal])
    hz = np.clip(np.round(hz * 2) / 2, 1, 36)
    mult = rng.uniform(*gp.max_contrib_mult, n)
    maxc = np.maximum(np.round(pref * mult / gp.pref_round_vnd) * gp.pref_round_vnd, pref + gp.pref_round_vnd).astype(np.int64)
    return pd.DataFrame({"user_id": users["user_id"].to_numpy(), "pref_contribution": pref, "pref_duration_m": dur,
                         "goal": goal, "goal_horizon_m": hz, "max_contribution": maxc})


def utility_star(prefs: pd.DataFrame, groups: pd.DataFrame, theta: np.ndarray, delta: np.ndarray, gp: RecGenParams) -> np.ndarray:
    """Ma trận U* (người × dây) KHÔNG gồm nhiễu Gumbel."""
    c = groups["contribution"].to_numpy(float)[None, :]
    M = (groups["n_slots"] * groups["period_m"]).to_numpy(float)[None, :]
    half = (groups["period_m"].to_numpy() == 0.5)[None, :]
    fill = (groups["filled"] / groups["n_slots"]).to_numpy(float)[None, :]
    cp = prefs["pref_contribution"].to_numpy(float)[:, None]
    cm = prefs["max_contribution"].to_numpy(float)[:, None]
    D = prefs["pref_duration_m"].to_numpy(float)[:, None]
    H = prefs["goal_horizon_m"].to_numpy(float)[:, None]
    budget = np.where(c <= cp, gp.b_within_pref, np.where(c <= cm, gp.b_within_max, gp.b_over_max))
    return (budget - gp.kappa_dur * np.abs(M - D) + gp.beta_goal * (M <= H)
            + gp.beta_half * theta[:, None] * half + gp.beta_fill * fill + delta[None, :])


def _gen_interactions(rng, P, prefs, groups, gp: RecGenParams):
    n = len(prefs)
    theta = rng.normal(0, gp.theta_sd, n)
    delta = rng.normal(0, gp.delta_sd, len(groups))
    U = utility_star(prefs, groups, theta, delta, gp)
    listed = np.flatnonzero(groups["status"].to_numpy() != "closed")
    gids = groups["group_id"].to_numpy()
    max_joins = int(P["eligibility"]["max_active_groups"])
    cold = rng.random(n) < gp.cold_start_share
    events = []
    for i in range(n):
        if cold[i]:
            continue
        joined: set[int] = set()
        t = TS0 + int(rng.integers(0, 86_400 * 7))
        for _ in range(1 + rng.poisson(gp.sessions_extra_poisson)):
            cand = rng.choice(listed, size=min(gp.candidates_per_session, len(listed)), replace=False)
            u = U[i, cand] + rng.gumbel(0, 1, len(cand))
            v = min(1 + rng.poisson(gp.views_extra_poisson), gp.max_views_per_session, len(cand))
            viewed = cand[np.argsort(-u)[:v]]
            saved = []
            for j in viewed:
                t += int(rng.integers(30, 600))
                events.append((i + 1, int(gids[j]), "view", t))
                if rng.random() < _sigmoid(U[i, j] - gp.tau_save):
                    t += int(rng.integers(10, 300))
                    events.append((i + 1, int(gids[j]), "save", t))
                    saved.append(j)
            if saved and len(joined) < max_joins:
                us = U[i, saved] + rng.gumbel(0, 1, len(saved))
                j = saved[int(np.argmax(us))]
                if int(gids[j]) not in joined and rng.random() < _sigmoid(U[i, j] - gp.tau_join):
                    t += int(rng.integers(60, 3_600))
                    events.append((i + 1, int(gids[j]), "join", t))
                    joined.add(int(gids[j]))
            t += int(rng.integers(3_600, 86_400 * 5))
    df = pd.DataFrame(events, columns=["user_id", "group_id", "event", "ts"])
    df = df.sort_values("ts", kind="stable").drop_duplicates(["user_id", "group_id", "event"], keep="first")
    df = df.sort_values(["user_id", "ts"], kind="stable").reset_index(drop=True)
    return df, theta, delta, cold


def generate(raw_dir: str | Path = "data/raw", seed: int | None = None, P: dict[str, Any] | None = None,
             gp: RecGenParams | None = None):
    P = P or load_policy()
    gp = gp or RecGenParams()
    seed = P["meta"]["random_state"] if seed is None else seed
    rng = np.random.default_rng(seed + 1_000)           # luồng ngẫu nhiên tách khỏi Bước 2.1
    users = pd.read_parquet(Path(raw_dir) / "users.parquet")
    groups = _gen_groups(rng, P, users, gp)
    prefs = _gen_prefs(rng, users, gp)
    inter, theta, delta, cold = _gen_interactions(rng, P, prefs, groups, gp)
    log_inflow = np.log(users["inflow_month_avg"].astype("float64"))
    ok = log_inflow.notna().to_numpy()
    counts = inter["event"].value_counts().to_dict()
    truth = {
        "step": "2.2", "seed": int(seed), "rng_stream": "seed + 1000", "policy_version": P["version"],
        "generator": "huirec.generate_data", "params": asdict(gp),
        "utility_star": {
            "form": "U* = b_budget(c; c_pref, c_max_user) − κ_dur·|M − D_pref| + β_goal·1[M ≤ H] + β_half·θ_u·1[p = 0,5] + β_fill·fill + δ_g + Gumbel",
            "differs_from_R": [
                "ngân sách: bậc thang 3 mức (R: Gaussian trong không gian log, σ_a = ln 2)",
                "thời hạn: tuyến tính |M − D| (R: Gaussian, σ_d = 4)",
                "mục tiêu: bậc thang 1[M ≤ H] (R: phạt mũ τ = 3)",
                "có khẩu vị kỳ nửa tháng θ_u và độ phổ biến riêng δ_g (R không có)",
                "không dùng điểm rủi ro / ngưỡng / Eligibility (R có f_safe, f_qual)",
            ],
            "group_popularity_delta": {int(g): float(d) for g, d in zip(groups["group_id"], delta)},
        },
        "cold_start_user_ids": [int(u) for u in users["user_id"].to_numpy()[cold]],
        "realized": {
            "n_groups": int(len(groups)), "n_interactions": int(len(inter)), "events": {k: int(v) for k, v in counts.items()},
            "cold_start_share": float(cold.mean()),
            "share_users_with_join": float(inter.loc[inter["event"] == "join", "user_id"].nunique() / len(users)),
            "corr_log_pref_log_inflow": float(np.corrcoef(np.log(prefs["pref_contribution"].to_numpy()[ok]), log_inflow[ok])[0, 1]),
            "groups_by_status": groups["status"].value_counts().to_dict(),
            "organizers_with_ge2_groups": int((groups.groupby("organizer_id").size() >= 2).sum()),
        },
        "hidden_columns_never_for_training": ["theta_u", "delta_g", "utility_star"],
        "open_issue": "L4 (S_o ≥ T_g) chưa kiểm được vì chưa có Hụi Score (Phase 3); kiểm ở Bước 3.6/3.8",
    }
    return groups, prefs, inter, truth


def main() -> None:
    ap = argparse.ArgumentParser(description="Bước 2.2: sinh hui_groups, user_prefs, interactions và choice_truth.json")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--raw", type=str, default="data/raw", help="Thư mục có users.parquet (Bước 2.1) và nơi ghi kết quả")
    args = ap.parse_args()
    groups, prefs, inter, truth = generate(args.raw, args.seed)
    out = Path(args.raw)
    groups.to_parquet(out / "hui_groups.parquet", index=False)
    prefs.to_parquet(out / "user_prefs.parquet", index=False)
    inter.to_parquet(out / "interactions.parquet", index=False)
    from huiscore.generate_data import content_hash, environment
    truth["content_hash"] = {"hui_groups": content_hash(groups), "user_prefs": content_hash(prefs), "interactions": content_hash(inter)}
    truth["environment"] = environment()
    (out / "choice_truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    rz = truth["realized"]
    print(f"[2.2] groups={rz['n_groups']} interactions={rz['n_interactions']} events={rz['events']} "
          f"cold_start={rz['cold_start_share']:.3f} corr_log={rz['corr_log_pref_log_inflow']:.3f} → {out}")


if __name__ == "__main__":
    main()
