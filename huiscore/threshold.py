"""Hợp đồng công thức ngưỡng A3 (Mô hình toán §4.1–4.8; quyết định D-10). [AB-mới]

    EAD_{g,k} = c(N − k)
    PD_max    = min(PD_cap, B0 / (EAD·LGD));  kỳ cuối k = N (EAD = 0) → PD_cap   (nhánh giải tích, không chia 0)
    h         = 1 − (1 − PD_max)^(1/M),  M = N·p
    PD_12     = 1 − (1 − h)^12
    T_raw     = S(PD_12)                           — liên tục; CHỈ dùng cho can_list và trường t_raw
    T         = clip(round_half_up(T_raw), T_min, T_max)   — nguyên; dùng cho Eligibility, gap, T_by_slot, f_safe, UI

Tên biến theo chân trời (Mô hình toán §13.2): pd_max_lifetime, hazard_monthly, pd_max_12m.
Bước 3.4 (Phase 3) giữ nguyên chữ ký các hàm này và thêm build_group_thresholds().
"""

from __future__ import annotations

import math
from typing import Any

from huiscore.rounding import round_half_up
from models import ThresholdResult

Policy = dict[str, Any]


def _factor(P: Policy) -> float:
    return P["scale"]["PDO"] / math.log(2)


def score_from_pd(pd: float, P: Policy) -> float:
    """A1, giá trị liên tục (chưa làm tròn)."""
    eps = P["scale"]["pd_clamp"]
    pd = min(max(float(pd), eps), 1 - eps)
    return P["scale"]["A"] + _factor(P) * math.log(((1 - pd) / pd) / P["scale"]["odds0"])


def pd_from_score(s: float, P: Policy) -> float:
    return 1 / (1 + P["scale"]["odds0"] * math.exp((float(s) - P["scale"]["A"]) / _factor(P)))


def score_int(score_raw: float, P: Policy) -> int:
    lo, hi = P["scale"]["clip"]
    return int(min(hi, max(lo, round_half_up(score_raw))))


def _validate(c: int, N: int, p: float, slot: int) -> None:
    if N < 2 or p <= 0 or c <= 0 or not (1 <= slot <= N):
        raise ValueError(f"Tham số dây không hợp lệ: c={c}, N={N}, p={p}, slot={slot}")


def threshold_detail(c: int, N: int, p: float = 1.0, slot: int = 1, P: Policy | None = None) -> ThresholdResult:
    _validate(c, N, p, slot)
    T = P["threshold"]
    ead = int(c) * (int(N) - int(slot))
    pd_max_lifetime = T["PD_cap"] if ead == 0 else min(T["PD_cap"], T["B0"] / (ead * T["LGD"]))
    months = N * p
    hazard_monthly = 1 - (1 - pd_max_lifetime) ** (1 / months)
    pd_max_12m = 1 - (1 - hazard_monthly) ** 12
    t_raw = score_from_pd(pd_max_12m, P)
    t_int = int(min(T["T_max"], max(T["T_min"], round_half_up(t_raw))))
    return ThresholdResult(
        c=c, n_slots=N, period_m=p, slot=slot, ead=ead, pd_max_lifetime=pd_max_lifetime,
        hazard_monthly=hazard_monthly, pd_max_12m=pd_max_12m, t_raw=t_raw, threshold=t_int,
    )


def threshold_raw(c: int, N: int, p: float = 1.0, slot: int = 1, P: Policy | None = None) -> float:
    return threshold_detail(c, N, p, slot, P).t_raw


def threshold(c: int, N: int, p: float = 1.0, slot: int = 1, P: Policy | None = None) -> int:
    return threshold_detail(c, N, p, slot, P).threshold


def threshold_curve(c: int, N: int, p: float = 1.0, P: Policy | None = None) -> list[int]:
    """T_{g,k} cho k = 1..N (không tăng theo k)."""
    return [threshold(c, N, p, k, P) for k in range(1, N + 1)]


def can_list(c: int, N: int, p: float, P: Policy) -> bool:
    """L7: niêm yết được khi T_raw kỳ 1 ≤ T_max (kiểm trên giá trị CHƯA làm tròn, CHƯA kẹp)."""
    return threshold_raw(c, N, p, 1, P) <= P["threshold"]["T_max"]


def notify_required(c: int, N: int, organizer_groups: int, P: Policy) -> bool:
    """P2: bát ≥ notify_pot_vnd hoặc chủ hụi tổ chức ≥ notify_organizer_groups_ge dây (tính cả dây này). Không chặn niêm yết."""
    R = P["rules"]
    return N * c >= R["notify_pot_vnd"] or organizer_groups >= R["notify_organizer_groups_ge"]


def max_contribution(S: float, N: int, p: float = 1.0, slot: int = 1, P: Policy | None = None) -> int:
    """Hàm ngược c_max (Mô hình toán §4.8, D-10). VNĐ nguyên, làm tròn xuống.

    Trả 0 khi N ≤ 1, p ≤ 0, slot ∉ [1, N), S < T_min, PD_M ≤ 0 hoặc PD_M > PD_cap.
    Bất biến (đã test): can_list(c_max) và threshold(c_max) ≤ min(S, T_max).
    CHỈ dùng để gợi ý (/threshold/preview, /check); KHÔNG dùng làm bộ lọc cứng (policy › recommend.use_cmax_as_filter = false).
    """
    T = P["threshold"]
    if N <= 1 or p <= 0 or not (1 <= slot < N) or S < T["T_min"]:
        return 0
    s_eff = min(float(S), float(T["T_max"]))
    pd_M = 1 - (1 - pd_from_score(s_eff, P)) ** (N * p / 12)
    if pd_M <= 0 or pd_M > T["PD_cap"]:
        return 0
    return int(math.floor(T["B0"] / (pd_M * T["LGD"] * (N - slot))))
