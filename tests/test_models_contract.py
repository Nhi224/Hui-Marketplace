"""G1 · Hợp đồng dữ liệu (Bước 1.2): ví dụ hợp lệ cho mọi model, và các ràng buộc đã vá so với bản của C."""

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from models import (
    CheckRequest, EligibilityResult, EligibilityStatus, FeaturePoint, HuiGroupRecord, HuiType, InteractionRecord,
    LedgerRecord, MembershipRecord, PaymentMonthlyRecord, ReasonCode, ScoreResult, UserPrefRecord, UserRecord,
)

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def test_valid_examples():
    UserRecord(user_id=1, tenure_months=36, ekyc_level=2, inflow_month_avg=25_000_000, obligations_month=3_000_000,
               balance_avg=19_500_000, archetype="on_dinh")
    UserRecord(user_id=3, tenure_months=2, ekyc_level=0, inflow_month_avg=None, obligations_month=0, balance_avg=0,
               archetype="moi")
    PaymentMonthlyRecord(user_id=1, month=1, due_amount=1_000_000, paid_amount=1_000_000, days_late=0, status="on_time")
    PaymentMonthlyRecord(user_id=1, month=2, due_amount=1_000_000, paid_amount=0, days_late=31, status="missed")
    UserPrefRecord(user_id=1, pref_contribution=500_000, pref_duration_m=12, goal="tích lũy", goal_horizon_m=12.5,
                   max_contribution=1_000_000)
    HuiGroupRecord(group_id=104, contribution=2_000_000, n_slots=12, period_m=1.0, filled=3, status="open",
                   organizer_id=5, start_month=1)
    InteractionRecord(user_id=1, group_id=104, event="save", ts=1_796_000_000)
    MembershipRecord(user_id=2, user_name="Minh", group_id=104, slot_k=4, agreement_version="v1.0-2026-12",
                     joined_at=NOW, status="active")
    LedgerRecord(group_id=107, period=2, user_id=5, user_name="Chị Tư", type="cover_by_organizer", amount=500_000,
                 date=NOW, note="Chủ hụi nộp thay")


@pytest.mark.parametrize("bad", [
    dict(ekyc_level=3),                 # bản C models cho 1–3, schema 0–2 → chốt 0–2
    dict(user_id=5001),
    dict(inflow_month_avg=-1),
    dict(extra_col=1),                  # extra="forbid"
])
def test_user_record_rejects(bad):
    base = dict(user_id=1, tenure_months=1, ekyc_level=1, inflow_month_avg=1, obligations_month=0, balance_avg=0,
                archetype="x")
    with pytest.raises(ValidationError):
        UserRecord(**{**base, **bad})


@pytest.mark.parametrize("bad", [dict(period_m=0.7), dict(filled=13), dict(n_slots=1), dict(status="draft")])
def test_group_record_rejects(bad):
    base = dict(group_id=1, contribution=500_000, n_slots=12, period_m=1.0, filled=0, status="open", organizer_id=1,
                start_month=1)
    with pytest.raises(ValidationError):
        HuiGroupRecord(**{**base, **bad})


@pytest.mark.parametrize("bad", [
    dict(status="on_time", days_late=3),
    dict(status="late", days_late=0),
    dict(status="missed", paid_amount=1_000_000),
])
def test_payment_status_consistency(bad):
    base = dict(user_id=1, month=1, due_amount=1_000_000, paid_amount=0, days_late=10, status="late")
    with pytest.raises(ValidationError):
        PaymentMonthlyRecord(**{**base, **bad})


def test_ledger_amount_positive():
    with pytest.raises(ValidationError):
        LedgerRecord(group_id=1, period=1, user_id=1, user_name="a", type="payout", amount=0, date=NOW)


def test_score_result_display_must_sum_to_score():
    pts = [FeaturePoint(feature="a", points=40.6, points_display=41, max_points=50),
           FeaturePoint(feature="b", points=41.4, points_display=41, max_points=50)]
    ScoreResult(score=82, score_raw=82.0, pd_12m=0.0108, points=pts, thin_file=False, version="t")
    with pytest.raises(ValidationError):
        ScoreResult(score=83, score_raw=82.6, pd_12m=0.01, points=pts, thin_file=False, version="t")


def test_eligibility_result_invariants():
    EligibilityResult(status="ELIGIBLE", score=80, t_eff=71, slot=1)
    EligibilityResult(status="NOT_ELIGIBLE", reasons=["SCORE_BELOW"], gap=4, score=67, t_eff=71, slot=1)
    with pytest.raises(ValidationError):
        EligibilityResult(status="NOT_ELIGIBLE", reasons=["SCORE_BELOW"], score=67, t_eff=71, slot=1)   # thiếu gap
    with pytest.raises(ValidationError):
        EligibilityResult(status="ELIGIBLE", reasons=["FULL"], score=80, t_eff=71, slot=1)
    with pytest.raises(ValidationError):
        EligibilityResult(status="REVIEW_REQUIRED", reasons=["THIN_FILE"], gap=2, score=60, t_eff=61, slot=1)


def test_check_request_e2e16_example(P):
    """Kịch bản E2E #16: hụi không lãi 2tr × 12, kỳ 1, chủ hụi hứa lãi 30%/năm, không có văn bản."""
    req = CheckRequest.model_validate({
        "group": {"contribution": 2_000_000, "n_slots": 12, "period_m": 1.0, "slot": 1,
                  "promised_interest_pct_year": 30, "has_written_agreement": False, "can_view_ledger": True,
                  "organizer_groups": 1},
        "me": {"income_month": 15_000_000, "debt_payment_month": 2_000_000, "n_late_or_missed_bills_12m": 1,
               "income_stability": "medium", "wallet_months": 18},
    })
    assert req.group.hui_type == HuiType.KHONG_LAI
    assert req.group.hui_type.value in P["check"]["supported_hui_types"]


def test_co_lai_is_parsed_but_not_supported_by_policy(P):
    """QĐ-L2-7: enum giữ co_lai để mở rộng; policy hiện chỉ hỗ trợ khong_lai → API trả 422 kèm thông báo."""
    g = CheckRequest.model_validate({
        "group": {"contribution": 1_000_000, "n_slots": 10, "period_m": 1.0, "hui_type": "co_lai",
                  "has_written_agreement": True, "can_view_ledger": True, "organizer_groups": 1},
        "me": {"income_month": 1, "debt_payment_month": 0, "n_late_or_missed_bills_12m": 0,
               "income_stability": "stable", "wallet_months": 1},
    }).group
    assert g.hui_type.value not in P["check"]["supported_hui_types"]
    assert P["check"]["unsupported_hui_type_status"] == 422


def test_check_request_rejects_bad_slot():
    with pytest.raises(ValidationError):
        CheckRequest.model_validate({
            "group": {"contribution": 1_000_000, "n_slots": 10, "period_m": 1.0, "slot": 11,
                      "has_written_agreement": True, "can_view_ledger": True, "organizer_groups": 1},
            "me": {"income_month": 1, "debt_payment_month": 0, "n_late_or_missed_bills_12m": 0,
                   "income_stability": "stable", "wallet_months": 1},
        })


def test_reason_code_has_seven():
    assert len(ReasonCode) == 7 and EligibilityStatus("REVIEW_REQUIRED")
