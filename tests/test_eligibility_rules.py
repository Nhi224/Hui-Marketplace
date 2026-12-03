"""G1 · Bảng quyết định Eligibility (D-10): thứ tự 7 luật, biên, persona. Số liệu persona từ fixtures của C (đã kiểm khớp)."""

import pytest

from huiscore.eligibility_rules import decide, is_thin_file
from models import EligibilityInput, EligibilityStatus as St, GroupStatus, ReasonCode as R

G102 = dict(contribution=500_000, n_slots=12, period_m=1.0, taken_slots=[1, 2, 3, 4, 5, 6, 7], group_status=GroupStatus.OPEN)
G103 = dict(contribution=1_000_000, n_slots=12, period_m=1.0, taken_slots=[1, 2, 3, 4, 5], group_status=GroupStatus.OPEN)
G104 = dict(contribution=2_000_000, n_slots=12, period_m=1.0, taken_slots=[1, 2, 3], group_status=GroupStatus.OPEN)

HA = dict(score=62, is_member=False, active_groups=0, obligations_month=1_000_000, inflow_month_avg=12_000_000,
          tenure_months=2, n_payment_periods=2)
MINH = dict(score=67, is_member=False, active_groups=0, obligations_month=2_500_000, inflow_month_avg=18_000_000,
            tenure_months=24, n_payment_periods=12)
TUAN = dict(score=74, is_member=False, active_groups=0, obligations_month=1_800_000, inflow_month_avg=7_000_000,
            tenure_months=24, n_payment_periods=12)


def run(P, user, group, **kw):
    return decide(EligibilityInput(**{**group, **user, **kw}), P)


# ---------- Persona (PRD §2) ----------
def test_ha_104_score_below_before_thin_file(P):
    """Bắt buộc theo D-10: Hà (thin, 62) × dây 104 (T = 71) → SCORE_BELOW, gap 9 — không phải REVIEW."""
    r = run(P, HA, G104)
    assert (r.status, r.reasons, r.gap) == (St.NOT_ELIGIBLE, [R.SCORE_BELOW], 9)


def test_ha_103_review(P):
    r = run(P, HA, G103)
    assert (r.status, r.reasons, r.t_eff) == (St.REVIEW_REQUIRED, [R.THIN_FILE], 61)


def test_ha_102_eligible_because_T_not_above_50(P):
    assert run(P, HA, G102).status == St.ELIGIBLE


def test_minh_104_gap_4_and_late_slot(P):
    r = run(P, MINH, G104)
    assert (r.reasons, r.gap) == ([R.SCORE_BELOW], 4)
    assert r.eligible_late_slots[0] == 4
    r4 = run(P, MINH, G104, slot=4)
    assert (r4.status, r4.t_eff) == (St.ELIGIBLE, 66)


def test_tuan_affordability(P):
    r = run(P, TUAN, G102)
    assert r.reasons == [R.AFFORDABILITY]


# ---------- Thứ tự và biên ----------
def test_closed_first(P):
    r = run(P, MINH, {**G104, "group_status": GroupStatus.CLOSED}, is_member=True, active_groups=3)
    assert r.reasons == [R.CLOSED]


def test_already_joined_before_full(P):
    r = run(P, MINH, {**G104, "taken_slots": list(range(1, 13))}, is_member=True)
    assert r.reasons == [R.ALREADY_JOINED]


def test_full_when_slot_taken(P):
    assert run(P, MINH, G104, slot=2).reasons == [R.FULL]


def test_max_groups_before_affordability(P):
    assert run(P, TUAN, G102, active_groups=3).reasons == [R.MAX_GROUPS]


def test_missing_or_zero_inflow_is_affordability(P):
    assert run(P, MINH, G102, inflow_month_avg=None).reasons == [R.AFFORDABILITY]
    assert run(P, MINH, G102, inflow_month_avg=0).reasons == [R.AFFORDABILITY]


def test_burden_exactly_30_percent_passes(P):
    # (2.500.000 + 0 + 500.000) / 10.000.000 = 0,30
    r = run(P, {**MINH, "obligations_month": 2_500_000, "inflow_month_avg": 10_000_000}, G102)
    assert r.status == St.ELIGIBLE


def test_active_hui_counts_in_burden(P):
    r = run(P, {**MINH, "obligations_month": 2_500_000, "inflow_month_avg": 10_000_000}, G102, active_hui_monthly=1)
    assert r.reasons == [R.AFFORDABILITY]


def test_half_month_period_doubles_monthly_cost(P):
    """p = 0,5 tháng → góp/tháng = c/p = 1.000.000: (2tr + 1tr)/10tr = 30% đạt; thêm 1 đồng nghĩa vụ thì trượt."""
    g = {**G102, "period_m": 0.5}
    ok = run(P, {**MINH, "obligations_month": 2_000_000, "inflow_month_avg": 10_000_000}, g)
    bad = run(P, {**MINH, "obligations_month": 2_000_001, "inflow_month_avg": 10_000_000}, g)
    assert ok.status == St.ELIGIBLE
    assert bad.reasons == [R.AFFORDABILITY]


def test_score_equal_threshold_passes_minus_one_fails(P):
    ok = run(P, {**MINH, "score": 71}, G104)
    bad = run(P, {**MINH, "score": 70}, G104)
    assert ok.status == St.ELIGIBLE
    assert (bad.reasons, bad.gap) == ([R.SCORE_BELOW], 1)


def test_thin_file_definition(P):
    assert is_thin_file(2, 12, P) and is_thin_file(24, 2, P)
    assert not is_thin_file(3, 3, P)
    assert is_thin_file(2, None, P) and not is_thin_file(5, None, P)   # fallback tự khai


def test_thin_file_uses_slot_threshold(P):
    """Hồ sơ mỏng so với T_eff của kỳ đã chọn: Hà × 104 kỳ 9 (T = 51 > 50) → REVIEW; kỳ 10 (T = 45) → ELIGIBLE."""
    assert run(P, {**HA, "score": 70}, G104, slot=9).reasons == [R.THIN_FILE]
    assert run(P, HA, G104, slot=10).status == St.ELIGIBLE


def test_result_has_at_most_one_reason_and_gap_only_for_score(P):
    for user in (HA, MINH, TUAN):
        for g in (G102, G103, G104):
            r = run(P, user, g)
            assert len(r.reasons) <= 1
            assert (r.gap is not None) == (r.reasons == [R.SCORE_BELOW])
