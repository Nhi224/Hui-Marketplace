"""16 kịch bản E2E của bản MVP — cùng danh sách với tab "Kịch bản kiểm thử" của web/index.html.

E1–E9 chạy qua API (FastAPI TestClient), E10–E13 qua hợp đồng ngưỡng, E14–E16 qua scorecard thật + cờ đỏ.
Mỗi kịch bản có kết quả mong đợi cụ thể (PRD §4, luật D-10).
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import app
from huiscore import threshold as TH
from huiscore.red_flags import red_flags
from huiscore.scorecard import score_row, self_report_features
from models import CheckGroupInput

ROOT = Path(__file__).resolve().parent.parent
CARD = ROOT / "artifacts" / "scorecard.json"


@pytest.fixture()
def c(P):
    with TestClient(app) as cl:
        cl.post("/demo/reset")
        yield cl


def el(c, u, g, slot=None):
    q = {"user_id": u, "group_id": g} | ({"slot": slot} if slot else {})
    return c.get("/eligibility", params=q).json()


def join(c, P, g, u, slot):
    r = c.post(f"/groups/{g}/join", json={"user_id": u, "slot_k": slot, "agreement_version": P["agreement_version"],
                                          "accepted_agreement": True})
    return "OK" if r.status_code == 201 else r.json()["detail"]["code"]


def test_E1_E2_E3_minh_near_miss_then_joins_slot_4(c, P):
    r = el(c, 2, 104)
    assert (r["reasons"], r["gap"]) == (["SCORE_BELOW"], 4)
    assert r["eligible_late_slots"][0] == 4 and TH.threshold(2_000_000, 12, 1.0, 4, P) == 66
    assert join(c, P, 104, 2, 4) == "OK"


def test_E4_E5_E6_ha_rule_order(c):
    r = el(c, 3, 104)
    assert (r["reasons"], r["gap"]) == (["SCORE_BELOW"], 9)
    assert el(c, 3, 103)["status"] == "REVIEW_REQUIRED"
    assert el(c, 3, 102)["status"] == "ELIGIBLE"


def test_E7_E8_affordability_and_organizer(c):
    assert el(c, 4, 102)["reasons"] == ["AFFORDABILITY"]
    assert el(c, 5, 104)["reasons"] == ["ALREADY_JOINED"]


def test_E9_max_three_groups(c, P):
    assert [join(c, P, 101, 1, 4), join(c, P, 102, 1, 8), el(c, 1, 104)["reasons"][0]] == ["OK", "OK", "MAX_GROUPS"]


def test_E10_to_E13_threshold_rules(P):
    assert round(TH.threshold_raw(2_000_000, 24, 1.0, 1, P), 2) == 91.90 and not TH.can_list(2_000_000, 24, 1.0, P)
    assert (TH.threshold(5_000_000, 20, 0.5, 1, P), TH.can_list(5_000_000, 20, 0.5, P),
            TH.notify_required(5_000_000, 20, 1, P)) == (90, True, True)
    assert TH.threshold(5_000_000, 12, 1.0, 1, P) == 84 > 82          # Lan không đủ làm chủ dây này (L4)
    assert TH.threshold(1_000_000, 24, 1.0, 24, P) == 40               # kỳ cuối, D-10


@pytest.mark.skipif(not CARD.exists(), reason="chưa chạy python -m huiscore.scorecard")
def test_E14_E15_E16_check_flow_with_real_scorecard(P):
    card = json.loads(CARD.read_text(encoding="utf-8"))
    samples = json.loads((ROOT / "api" / "fixtures" / "check_samples.json").read_text(encoding="utf-8"))["samples"]
    s1 = score_row(self_report_features(samples[0]["me"], P), card, P)["score"]
    g1 = CheckGroupInput(contribution=2_000_000, n_slots=12, period_m=1.0, slot=1, hui_type="khong_lai",
                         promised_interest_pct_year=30, has_written_agreement=False, can_view_ledger=True, organizer_groups=1)
    codes1 = [f.code.value for f in red_flags(g1, s1, P)]
    assert {"INTEREST_ABOVE_CAP", "NO_WRITTEN_AGREEMENT"} <= set(codes1) and s1 < 71
    s3 = score_row(self_report_features(samples[2]["me"], P), card, P)["score"]
    g3 = CheckGroupInput(contribution=2_000_000, n_slots=24, period_m=1.0, slot=1, hui_type="khong_lai",
                         promised_interest_pct_year=None, has_written_agreement=True, can_view_ledger=False, organizer_groups=2)
    assert len(red_flags(g3, s3, P)) == 4
    good = dict(income_month=30_000_000, debt_payment_month=3_000_000, other_hui_month=0, n_late_or_missed_bills_12m=0,
                n_missed_bills_12m=0, worst_late_level="none", n_loans_12m=0, income_stability="stable", wallet_months=48)
    bad = dict(good, income_month=7_000_000, n_late_or_missed_bills_12m=6, n_missed_bills_12m=3, worst_late_level="gt60",
               income_stability="volatile", wallet_months=2)
    assert score_row(self_report_features(good, P), card, P)["score"] - score_row(self_report_features(bad, P), card, P)["score"] >= 15
