"""Phase 3 (MVP) — Hụi Score: tiêu chí "Xong khi" có ngưỡng rõ ràng (PX-01 §6.3, Mô hình toán §3).

Chạy sau `python -m huiscore.scorecard` (đọc artifacts/). Không có artifacts → bỏ qua.
"""

import json
import math
from pathlib import Path

import pandas as pd
import pytest

from huiscore import threshold as TH
from huiscore.features import EXPECTED_RISK_DIRECTION
from huiscore.scorecard import score_row, self_report_features

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "artifacts"
pytestmark = pytest.mark.skipif(not (ART / "scorecard.json").exists(), reason="chưa chạy python -m huiscore.scorecard")


@pytest.fixture(scope="module")
def card():
    return json.loads((ART / "scorecard.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def metrics():
    return json.loads((ART / "metrics.json").read_text(encoding="utf-8"))


def test_auc_in_target_and_below_ceiling(metrics):
    """AUC test ≥ 0,75 và không vượt trần của bộ sinh (vượt trần = dấu hiệu rò rỉ)."""
    t = metrics["test"]
    assert 0.75 <= t["auc"] <= metrics["auc_ceiling"] + 0.02
    assert t["ks"] >= 0.30


def test_calibration_and_brier(metrics):
    t = metrics["test"]
    assert t["ece"] <= 0.03                     # sai số hiệu chỉnh nhỏ
    base = t["default_rate"] * (1 - t["default_rate"])
    assert t["brier"] < base                    # tốt hơn dự báo hằng số


def test_default_rate_decreases_with_score_band(metrics):
    """Xu hướng giảm rõ theo dải điểm: tương quan hạng ≤ −0,85 và dải cao nhất < 1/10 dải thấp nhất.
    (Không đòi đơn điệu tuyệt đối: mỗi dải test chỉ có vài chục ca vỡ hụi nên có thể đảo nhẹ do nhiễu mẫu.)"""
    rates = [b["rate"] for b in metrics["bands"] if b["rate"] is not None and b["n"] >= 30]
    rho = pd.Series(range(len(rates))).corr(pd.Series(rates), method="spearman")
    assert rho <= -0.85 and rates[-1] < rates[0] / 10, (rho, rates)


def test_scorecard_structure_and_signs(card):
    assert card["platt"]["a"] > 0               # giữ tính cộng
    assert len(card["features"]) >= 5
    for f in card["features"]:
        assert card["beta"][f] < 0              # WoE Good/Bad ⇒ β âm
        b = card["bins"][f]
        assert len(b["points"]) == len(b["edges"])          # (số bin) + 1 bin "thiếu"
        pts = b["points"][:-1]
        diffs = [y - x for x, y in zip(pts, pts[1:])]
        # đặc trưng làm tăng rủi ro ⇒ điểm giảm khi giá trị tăng (và ngược lại)
        assert all(d * EXPECTED_RISK_DIRECTION[f] <= 1e-9 for d in diffs), f


def test_points_add_up_and_match_pd(card, P):
    risk = pd.read_parquet(ROOT / "data" / "processed" / "risk_features.parquet").head(300)
    for row in risk.to_dict(orient="records"):
        s = score_row(row, card, P)
        assert math.isclose(sum(s["points"].values()), s["score_raw"], abs_tol=1e-9)
        assert math.isclose(TH.score_from_pd(s["pd_12m"], P), s["score_raw"], abs_tol=1e-6)
        assert 0 <= s["score"] <= 100


def test_user_scores_artifact(P):
    us = pd.read_parquet(ART / "user_scores.parquet")
    assert len(us) == P["data_sim"]["n_users"] and us["user_id"].is_unique
    assert set(us["split"]) == {"train", "valid", "test"}
    assert us["score"].between(0, 100).all()


def test_self_report_scenarios_are_ordered(card, P):
    """Kịch bản tự khai: hồ sơ tốt > trung bình > xấu (điểm phải tách biệt rõ)."""
    good = dict(income_month=30_000_000, debt_payment_month=3_000_000, other_hui_month=0, n_late_or_missed_bills_12m=0,
                n_missed_bills_12m=0, worst_late_level="none", n_loans_12m=0, income_stability="stable", wallet_months=48)
    mid = dict(good, income_month=12_000_000, n_late_or_missed_bills_12m=2, worst_late_level="lt30",
               income_stability="medium", wallet_months=12)
    bad = dict(good, income_month=7_000_000, debt_payment_month=3_000_000, n_late_or_missed_bills_12m=6,
               n_missed_bills_12m=3, worst_late_level="gt60", income_stability="volatile", wallet_months=2)
    sg, sm, sb = (score_row(self_report_features(x, P), card, P)["score"] for x in (good, mid, bad))
    assert sg > sm > sb and sg - sb >= 15, (sg, sm, sb)
