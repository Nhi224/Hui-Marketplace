"""Bảng quyết định Eligibility dạng hàm thuần (Bước 1.3 → dùng lại ở 3.6). [AB-mới]

Thứ tự (D-10, policy.yaml › eligibility.rule_order), dừng ở luật đầu tiên không đạt:
    1 CLOSED  2 ALREADY_JOINED  3 FULL  4 MAX_GROUPS  5 AFFORDABILITY  6 SCORE_BELOW  7 THIN_FILE (REVIEW_REQUIRED)
Chặn cứng trước, xem xét mềm sau. Hàm không đọc dữ liệu: lớp gọi tra cứu rồi điền EligibilityInput.
"""

from __future__ import annotations

from typing import Any

from huiscore.threshold import threshold
from models import EligibilityInput, EligibilityResult, EligibilityStatus, GroupStatus, ReasonCode

Policy = dict[str, Any]


def is_thin_file(tenure_months: int, n_payment_periods: int | None, P: Policy) -> bool:
    tf = P["eligibility"]["thin_file"]
    if n_payment_periods is None:  # luồng tự khai: chỉ xét tuổi tài khoản
        return tenure_months < tf["tenure_lt"]
    return tenure_months < tf["tenure_lt"] or n_payment_periods < tf["payment_periods_lt"]


def burden_ratio_after_join(inp: EligibilityInput) -> float | None:
    """(nghĩa vụ + Σ góp hụi/tháng + c/p) / thu nhập; None khi thu nhập thiếu hoặc ≤ 0."""
    if inp.inflow_month_avg is None or inp.inflow_month_avg <= 0:
        return None
    return (inp.obligations_month + inp.active_hui_monthly + inp.contribution / inp.period_m) / inp.inflow_month_avg


def decide(inp: EligibilityInput, P: Policy) -> EligibilityResult:
    E = P["eligibility"]
    slot = inp.slot or 1
    if slot > inp.n_slots:
        raise ValueError("slot vượt số kỳ")
    t_eff = threshold(inp.contribution, inp.n_slots, inp.period_m, slot, P)
    taken = set(inp.taken_slots)
    late_ok = [
        k for k in range(1, inp.n_slots + 1)
        if k not in taken and inp.score >= threshold(inp.contribution, inp.n_slots, inp.period_m, k, P)
    ]

    def out(status: EligibilityStatus, reason: ReasonCode | None = None, gap: int | None = None) -> EligibilityResult:
        return EligibilityResult(
            status=status, reasons=[reason] if reason else [], gap=gap,
            eligible_late_slots=late_ok, score=inp.score, t_eff=t_eff, slot=slot,
        )

    NOT, REVIEW = EligibilityStatus.NOT_ELIGIBLE, EligibilityStatus.REVIEW_REQUIRED

    for code in E["rule_order"]:
        code = ReasonCode(code)
        if code is ReasonCode.CLOSED and inp.group_status == GroupStatus.CLOSED:
            return out(NOT, code)
        if code is ReasonCode.ALREADY_JOINED and inp.is_member:
            return out(NOT, code)
        if code is ReasonCode.FULL and (
            inp.group_status == GroupStatus.FULL or len(taken) >= inp.n_slots or (inp.slot is not None and inp.slot in taken)
        ):
            return out(NOT, code)
        if code is ReasonCode.MAX_GROUPS and inp.active_groups >= E["max_active_groups"]:
            return out(NOT, code)
        if code is ReasonCode.AFFORDABILITY:
            ratio = burden_ratio_after_join(inp)
            over = ratio is None or (ratio > E["max_burden"] if E["burden_boundary_inclusive"] else ratio >= E["max_burden"])
            if over:
                return out(NOT, code)
        if code is ReasonCode.SCORE_BELOW and inp.score < t_eff:
            return out(NOT, code, gap=t_eff - inp.score)
        if code is ReasonCode.THIN_FILE and is_thin_file(inp.tenure_months, inp.n_payment_periods, P) \
                and t_eff > E["thin_file"]["review_if_T_gt"]:
            return out(REVIEW, code)
    return out(EligibilityStatus.ELIGIBLE)
