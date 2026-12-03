"""Bước 2.5 — Đặc trưng sở thích và đặc trưng dây hụi (B). Xuất `data/processed/{pref_features, group_features}.parquet`.

    python -m huirec.build_features

pref_features (1 dòng / người): log_pref_c, pref_duration_m, goal_tich_luy / goal_can_von / goal_linh_hoat (one-hot),
    goal_horizon_m, n_views, n_saves, save_rate, avg_c_viewed_log, is_cold_start.
    - save_rate = (n_saves + 1) / (n_views + 2): luật kế tiếp Laplace, người chưa xem dây nào nhận 0,5 thay vì 0/0.
    - avg_c_viewed_log = trung bình ln(c) các dây đã xem; chưa xem dây nào → lấy log_pref_c (làm trơn về sở thích khai báo).
    - KHÔNG dùng lượt `join` làm đặc trưng: `join` là nhãn chấm đề xuất ở Bước 4.6.
    - `until_ts`: chỉ đếm tương tác trước mốc này. Bước 4.1/4.6 PHẢI gọi lại với mốc cắt train để không rò rỉ.
group_features (1 dòng / dây): log_c, N, p, M = N·p, pot = N·c, EAD = c(N−1) (kỳ 1, D-10), fill_rate, organizer_id,
    status, cùng t_raw_g, T_g, can_list tính bằng huiscore.threshold (một nguồn công thức) cho Bước 3.4, 4.3.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

from huiscore import threshold as TH
from huiscore.config import load_policy

ROOT = Path(__file__).resolve().parent.parent
GOALS = {"tích lũy": "goal_tich_luy", "cần vốn": "goal_can_von", "linh hoạt": "goal_linh_hoat"}
PREF_COLUMNS = ["user_id", "log_pref_c", "pref_duration_m", *GOALS.values(), "goal_horizon_m",
                "n_views", "n_saves", "save_rate", "avg_c_viewed_log", "is_cold_start"]
GROUP_COLUMNS = ["group_id", "log_c", "N", "p", "M", "pot", "EAD", "fill_rate", "organizer_id", "status",
                 "t_raw_g", "T_g", "can_list"]


def pref_features(prefs: pd.DataFrame, inter: pd.DataFrame, groups: pd.DataFrame,
                  until_ts: Optional[int] = None) -> pd.DataFrame:
    if until_ts is not None:
        inter = inter[inter["ts"] < until_ts]
    views = inter[inter["event"] == "view"]
    n_views = views.groupby("user_id").size()
    n_saves = inter[inter["event"] == "save"].groupby("user_id").size()
    logc = np.log(groups.set_index("group_id")["contribution"].astype(float))
    avg_c = views.assign(lc=views["group_id"].map(logc)).groupby("user_id")["lc"].mean()

    out = pd.DataFrame({"user_id": prefs["user_id"].to_numpy()})
    out["log_pref_c"] = np.log(prefs["pref_contribution"].to_numpy(float))
    out["pref_duration_m"] = prefs["pref_duration_m"].to_numpy(float)
    for goal, col in GOALS.items():
        out[col] = (prefs["goal"].to_numpy() == goal).astype(int)
    out["goal_horizon_m"] = prefs["goal_horizon_m"].to_numpy(float)
    out["n_views"] = out["user_id"].map(n_views).fillna(0).astype(int)
    out["n_saves"] = out["user_id"].map(n_saves).fillna(0).astype(int)
    out["save_rate"] = (out["n_saves"] + 1) / (out["n_views"] + 2)
    out["avg_c_viewed_log"] = out["user_id"].map(avg_c).fillna(out["log_pref_c"])
    out["is_cold_start"] = (out["n_views"] == 0).astype(int)
    return out[PREF_COLUMNS].sort_values("user_id").reset_index(drop=True)


def group_features(groups: pd.DataFrame, P: dict[str, Any]) -> pd.DataFrame:
    g = groups.sort_values("group_id").reset_index(drop=True)
    c, N, p = g["contribution"].astype(int), g["n_slots"].astype(int), g["period_m"].astype(float)
    out = pd.DataFrame({
        "group_id": g["group_id"], "log_c": np.log(c.astype(float)), "N": N, "p": p, "M": N * p,
        "pot": c * N, "EAD": c * (N - 1), "fill_rate": g["filled"] / N, "organizer_id": g["organizer_id"],
        "status": g["status"],
    })
    out["t_raw_g"] = [TH.threshold_raw(int(ci), int(ni), float(pi), 1, P) for ci, ni, pi in zip(c, N, p)]
    out["T_g"] = [TH.threshold(int(ci), int(ni), float(pi), 1, P) for ci, ni, pi in zip(c, N, p)]
    out["can_list"] = [TH.can_list(int(ci), int(ni), float(pi), P) for ci, ni, pi in zip(c, N, p)]
    return out[GROUP_COLUMNS]


def build(P: dict[str, Any], raw: Path = ROOT / "data" / "raw") -> tuple[pd.DataFrame, pd.DataFrame]:
    groups = pd.read_parquet(raw / "hui_groups.parquet")
    prefs = pd.read_parquet(raw / "user_prefs.parquet")
    inter = pd.read_parquet(raw / "interactions.parquet")
    return pref_features(prefs, inter, groups), group_features(groups, P)


if __name__ == "__main__":
    P = load_policy()
    pf, gf = build(P)
    dst = ROOT / "data" / "processed"
    dst.mkdir(parents=True, exist_ok=True)
    pf.to_parquet(dst / "pref_features.parquet", index=False)
    gf.to_parquet(dst / "group_features.parquet", index=False)
    print(f"[2.5] pref_features: {len(pf)} dòng (người mới {pf['is_cold_start'].mean():.1%}); "
          f"group_features: {len(gf)} dòng, T_g {gf['T_g'].min()}–{gf['T_g'].max()} → {dst}")
