"""
Phase 3 · Bước 3.4 (Người A): Hàm điểm tối thiểu T_g, T_{g,k} và hàm ngược c^{max}(S, N, p).

Đặc điểm:
- Hàm thuần, công thức đóng, tất định, đọc tham số từ policy.yaml.
- Xử lý nhánh biên k = N_g (EAD = 0): PD^{max}_{g,N} = PD_{cap}, không chia cho 0.
- Luật chặn niêm yết kiểm tra trên giá trị thô T^{raw} > T_{max} (trước round/clip).
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from huiscore.config import load_policy


def pd_to_score_raw(pd_val: float, policy: dict[str, Any] | None = None) -> float:
    """Ánh xạ ngược từ PD 12 tháng sang điểm liên tục trước round/clip (A1)."""
    cfg = policy if policy is not None else load_policy()
    scale = cfg["scale"]
    A = float(scale["A"])
    odds0 = float(scale["odds0"])
    PDO = float(scale["PDO"])

    pd_clamped = min(max(float(pd_val), 1e-12), 1.0 - 1e-12)
    odds = (1.0 - pd_clamped) / pd_clamped
    return A + (PDO / math.log(2.0)) * math.log(odds / odds0)


def score_to_pd(score_val: float, policy: dict[str, Any] | None = None) -> float:
    """Ánh xạ từ Hụi Score S sang PD 12 tháng (A1)."""
    cfg = policy if policy is not None else load_policy()
    scale = cfg["scale"]
    A = float(scale["A"])
    odds0 = float(scale["odds0"])
    PDO = float(scale["PDO"])

    exponent = (float(score_val) - A) * math.log(2.0) / PDO
    return 1.0 / (1.0 + odds0 * math.exp(exponent))


def threshold(
    c: int,
    N: int,
    p: float,
    slot: int | None = None,
    policy: dict[str, Any] | None = None,
    b0_override: float | None = None,
) -> dict[str, Any]:
    """
    Tính điểm tối thiểu T_g (hoặc T_{g,k} tại kỳ nhận slot) theo tổn thất kỳ vọng (A3).
    """
    cfg = policy if policy is not None else load_policy()
    th_cfg = cfg["threshold"]
    rules_cfg = cfg["rules"]

    B0 = float(b0_override if b0_override is not None else th_cfg["B0"])
    LGD = float(th_cfg["LGD"])
    PD_cap = float(th_cfg["PD_cap"])
    T_min = int(th_cfg["T_min"])
    T_max = int(th_cfg["T_max"])
    notify_pot = int(rules_cfg["notify_pot_vnd"])

    k = 1 if slot is None else int(slot)
    if N < 2:
        raise ValueError(f"Số phần N phải >= 2, nhận N={N}")
    if c <= 0 or p <= 0:
        raise ValueError(f"Mức góp c và kỳ p phải > 0, nhận c={c}, p={p}")
    if not (1 <= k <= N):
        raise ValueError(f"Kỳ nhận slot={k} phải nằm trong [1, {N}]")

    ead = int(c) * (int(N) - k)
    if k < N and ead > 0:
        pd_max_lifetime = min(PD_cap, B0 / (float(ead) * LGD))
    else:
        # Nhánh giải tích tại kỳ cuối k = N (EAD = 0)
        pd_max_lifetime = PD_cap

    M_g = float(N) * float(p)
    hazard_monthly = 1.0 - (1.0 - pd_max_lifetime) ** (1.0 / M_g)
    pd_max_12m = 1.0 - (1.0 - hazard_monthly) ** 12.0

    t_raw = pd_to_score_raw(pd_max_12m, cfg)
    t_clipped = int(min(max(round(t_raw), T_min), T_max))

    return {
        "ead": ead,
        "pd_max_lifetime": float(pd_max_lifetime),
        "hazard_monthly": float(hazard_monthly),
        "pd_max_12m": float(pd_max_12m),
        "threshold_raw": float(t_raw),
        "threshold": t_clipped,
        "can_list": bool(t_raw <= float(T_max)),
        "notify_required": bool(int(N) * int(c) >= notify_pot),
    }


def max_contribution(
    S: int | float,
    N: int,
    p: float,
    slot: int = 1,
    policy: dict[str, Any] | None = None,
    b0_override: float | None = None,
) -> int:
    """
    Hàm ngược c^{max}(S, N, p): mức góp tối đa (VNĐ) để dây đạt ngưỡng niêm yết với điểm S.
    """
    cfg = policy if policy is not None else load_policy()
    th_cfg = cfg["threshold"]

    B0 = float(b0_override if b0_override is not None else th_cfg["B0"])
    LGD = float(th_cfg["LGD"])
    PD_cap = float(th_cfg["PD_cap"])
    T_min = float(th_cfg["T_min"])
    T_max = float(th_cfg["T_max"])

    if float(S) < T_min or N <= int(slot) or N <= 1 or LGD <= 0.0 or p <= 0.0:
        return 0

    s_eff = min(float(S), T_max)
    M_g = float(N) * float(p)
    pd_12 = score_to_pd(s_eff, cfg)
    pd_m = 1.0 - (1.0 - pd_12) ** (M_g / 12.0)

    if pd_m <= 0.0 or pd_m > PD_cap:
        return 0

    c_max = B0 / (pd_m * LGD * float(N - int(slot)))
    return int(math.floor(c_max))


def build_reference_group_grid() -> pd.DataFrame:
    """Tạo lưới cấu hình dây chuẩn (dùng khi chưa có hui_groups.parquet từ B)."""
    c_vals = [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000]
    n_vals = [6, 10, 12, 15, 20, 24]
    p_vals = [0.5, 1.0]
    rows = []
    gid = 1
    for c in c_vals:
        for n in n_vals:
            for p in p_vals:
                rows.append({"group_id": gid, "contribution": c, "n_slots": n, "period_m": p})
                gid += 1
    return pd.DataFrame(rows)


def build_group_thresholds(
    groups_path: str | Path = "data/raw/hui_groups.parquet",
    output_path: str | Path = "artifacts/group_thresholds.parquet",
    policy_path: str | Path | None = None,
) -> pd.DataFrame:
    """Tính bảng ngưỡng cho toàn bộ dây hụi (hoặc lưới chuẩn nếu chưa có file từ B)."""
    cfg = load_policy(policy_path)
    g_path = Path(groups_path)
    groups_df = pd.read_parquet(g_path) if g_path.exists() else build_reference_group_grid()

    records: list[dict[str, Any]] = []
    for row in groups_df.itertuples(index=False):
        c = int(row.contribution)
        N = int(row.n_slots)
        p = float(row.period_m)
        res = threshold(c, N, p, slot=1, policy=cfg)
        records.append(
            {
                "group_id": int(row.group_id),
                "contribution": c,
                "n_slots": N,
                "period_m": p,
                **res,
            }
        )

    out_df = pd.DataFrame(records)
    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_parquet(out_file, index=False)
    return out_df


def main() -> None:
    parser = argparse.ArgumentParser(description="Tính bảng ngưỡng T_g cho dây hụi (Bước 3.4).")
    parser.add_argument("--groups", type=str, default="data/raw/hui_groups.parquet")
    parser.add_argument("--output", type=str, default="artifacts/group_thresholds.parquet")
    args = parser.parse_args()

    df = build_group_thresholds(groups_path=args.groups, output_path=args.output)
    print(
        f"[3.4] Đã xuất {args.output}: {len(df)} cấu hình dây, "
        f"can_list={int(df['can_list'].sum())}/{len(df)}."
    )


if __name__ == "__main__":
    main()
