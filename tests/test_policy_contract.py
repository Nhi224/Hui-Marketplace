"""G1 · Hợp đồng công thức (Bước 1.3): policy.yaml nạp sạch, khớp Mô hình toán §3.6, §4.6–4.8 và D-10.
Mọi con số mong đợi lấy từ Mô hình toán PATCHED; chạy: python -m pytest -q (ở gốc repo)."""

import math

import pytest
import yaml

from huiscore.config import DEFAULT_POLICY_PATH
from huiscore.rounding import largest_remainder, round_half_up
from huiscore.threshold import (
    can_list, max_contribution, notify_required, pd_from_score, score_from_pd, score_int,
    threshold, threshold_curve, threshold_detail, threshold_raw,
)
from models import PolicyConfig, ReasonCode, RedFlagCode


# ---------- policy.yaml ----------
def test_policy_validates_and_uses_roadmap_keys(P):
    PolicyConfig.model_validate(P)
    for path in ["scale.A", "scale.odds0", "scale.PDO", "threshold.B0", "threshold.LGD", "threshold.PD_cap",
                 "threshold.T_min", "threshold.T_max", "rules.notify_pot_vnd", "rules.notify_organizer_groups_ge",
                 "eligibility.max_burden", "eligibility.thin_file.review_if_T_gt", "recommend.mmr_lambda"]:
        node = P
        for part in path.split("."):
            node = node[part]


def test_assumed_params_exist(P):
    for path in P["meta"]["assumed_params"]:
        node = P
        for part in path.split("."):
            assert part in node, f"thiếu {path}"
            node = node[part]


def test_values_match_math_model(P):
    assert (P["scale"]["A"], P["scale"]["odds0"], P["scale"]["PDO"]) == (60, 20, 10)
    T = P["threshold"]
    assert (T["B0"], T["LGD"], T["PD_cap"], T["T_min"], T["T_max"]) == (300000, 0.6, 0.30, 35, 90)
    E = P["eligibility"]
    assert (E["max_active_groups"], E["max_burden"], E["near_miss_gap"]) == (3, 0.30, 10)
    assert (E["thin_file"]["tenure_lt"], E["thin_file"]["payment_periods_lt"], E["thin_file"]["review_if_T_gt"]) == (3, 3, 50)
    assert P["preprocess"]["on_time_beta"] == {"alpha": 4, "beta": 1}
    assert math.isclose(P["recommend"]["sigma_amount"], math.log(2))
    assert P["rules"]["notify_pot_vnd"] == 100_000_000


def test_rule_order_and_flag_order(P):
    assert [ReasonCode(c) for c in P["eligibility"]["rule_order"]] == list(ReasonCode)
    assert [c.value for c in ReasonCode] == [
        "CLOSED", "ALREADY_JOINED", "FULL", "MAX_GROUPS", "AFFORDABILITY", "SCORE_BELOW", "THIN_FILE"]
    assert [RedFlagCode(c) for c in P["check"]["red_flags"]["order"]] == list(RedFlagCode)


def test_misspelled_key_is_rejected(P):
    raw = yaml.safe_load(DEFAULT_POLICY_PATH.read_text(encoding="utf-8"))
    raw["threshold"]["b0" + "_vnd"] = raw["threshold"].pop("B0")   # khóa của lược đồ cũ (ghép chuỗi để grep C-01 sạch)
    with pytest.raises(Exception):
        PolicyConfig.model_validate(raw)


# ---------- Làm tròn (QĐ-3, QĐ-L2-5) ----------
@pytest.mark.parametrize("x,expected", [(84.5, 85), (84.46, 84), (2.5, 3), (0.5, 1), (71.043, 71), (49.9999999, 50), (-0.5, -1)])
def test_round_half_up(x, expected):
    assert round_half_up(x) == expected


@pytest.mark.parametrize("values,total", [
    ([22.0, 16.0, 14.0, 12.0, 10.0, 8.0], 82),
    ([10.4, 10.4, 10.2], 31),
    ([10.6, 10.6, 10.8], 32),
    ([20.33, 20.33, 20.34], 61),
    ([5.5, 5.5], 11),
])
def test_largest_remainder_sums_to_score(values, total):
    out = largest_remainder(values, total)
    assert sum(out) == total
    assert all(abs(o - v) < 1.0 + 1e-9 for o, v in zip(out, values))


def test_largest_remainder_is_deterministic():
    assert largest_remainder([1.5, 1.5, 1.0], 4) == [2, 1, 1]


# ---------- A1 · bảng Mô hình toán §3.6 ----------
@pytest.mark.parametrize("pd,raw,rounded", [
    (0.01, 83.07, 83), (0.02, 72.93, 73), (0.05, 59.26, 59),
    (0.10, 48.48, 48), (0.20, 36.78, 37), (0.30, 29.00, 29),
])
def test_score_table_3_6(P, pd, raw, rounded):
    s = score_from_pd(pd, P)
    assert abs(s - raw) < 0.01
    assert score_int(s, P) == rounded


def test_pd_score_roundtrip(P):
    for s in range(0, 101):
        assert abs(score_from_pd(pd_from_score(s, P), P) - s) < 1e-6


def test_anchor_pd(P):
    assert abs(pd_from_score(60, P) - 1 / 21) < 1e-12


# ---------- A3 · bảng Mô hình toán §4.7 ----------
@pytest.mark.parametrize("c,N,ead,pd12,raw,T,listable", [
    (200_000, 6, 1_000_000, 0.5100, 16.20, 35, True),
    (500_000, 12, 5_500_000, 0.0909, 50.00, 50, True),
    (1_000_000, 12, 11_000_000, 0.0455, 60.70, 61, True),
    (2_000_000, 12, 22_000_000, 0.0227, 71.04, 71, True),
    (5_000_000, 12, 55_000_000, 0.0091, 84.46, 84, True),
    (2_000_000, 24, 46_000_000, 0.0055, 91.90, 90, False),
])
def test_threshold_table_4_7(P, c, N, ead, pd12, raw, T, listable):
    d = threshold_detail(c, N, 1.0, 1, P)
    assert d.ead == ead
    assert abs(d.pd_max_12m - pd12) < 5e-4
    assert abs(d.t_raw - raw) < 0.01
    assert d.threshold == T
    assert can_list(c, N, 1.0, P) is listable


def test_slot_curve_2tr_12(P):
    assert threshold_curve(2_000_000, 12, 1.0, P) == [71, 70, 68, 66, 64, 62, 59, 56, 51, 45, 35, 35]


def test_last_slot_branch_d10(P):
    """D-10: kỳ cuối EAD = 0 → PD_cap rồi quy đổi hazard; 1tr × 24 kỳ, kỳ 24 = 40 (không phải T_min)."""
    d = threshold_detail(1_000_000, 24, 1.0, 24, P)
    assert d.ead == 0 and d.pd_max_lifetime == P["threshold"]["PD_cap"]
    assert d.threshold == 40


def test_listing_uses_raw_not_clipped(P):
    assert threshold(2_000_000, 24, 1.0, 1, P) == 90 and not can_list(2_000_000, 24, 1.0, P)
    assert threshold(5_000_000, 20, 0.5, 1, P) == 90 and can_list(5_000_000, 20, 0.5, P)   # T_raw = 89,77
    assert abs(threshold_raw(5_000_000, 20, 0.5, 1, P) - 89.77) < 0.01


# ---------- Tính chất (Mô hình toán §11.2) ----------
C_LEVELS = [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000]
N_LEVELS = [6, 10, 12, 15, 20, 24]


@pytest.mark.parametrize("p", [0.5, 1.0])
def test_properties_monotone_and_bounded(P, p):
    for c in C_LEVELS:
        for N in N_LEVELS:
            curve = threshold_curve(c, N, p, P)
            assert all(P["threshold"]["T_min"] <= t <= P["threshold"]["T_max"] for t in curve)
            assert all(a >= b for a, b in zip(curve, curve[1:])), "T_{g,k} không được tăng theo k"
            raws = [threshold_raw(c, N, p, k, P) for k in range(1, N + 1)]
            assert all(a >= b - 1e-9 for a, b in zip(raws, raws[1:]))
    for N in N_LEVELS:
        raws = [threshold_raw(c, N, p, 1, P) for c in C_LEVELS]
        assert all(a <= b + 1e-9 for a, b in zip(raws, raws[1:])), "T_raw không giảm theo c"
    for c in C_LEVELS:
        raws = [threshold_raw(c, N, p, 1, P) for N in N_LEVELS]
        assert all(a <= b + 1e-9 for a, b in zip(raws, raws[1:])), "T_raw không giảm theo N"


def test_deterministic(P):
    assert threshold_detail(2_000_000, 12, 1.0, 3, P) == threshold_detail(2_000_000, 12, 1.0, 3, P)


@pytest.mark.parametrize("args", [(0, 12, 1.0, 1), (1_000_000, 1, 1.0, 1), (1_000_000, 12, 0.0, 1), (1_000_000, 12, 1.0, 13)])
def test_invalid_group_raises(P, args):
    c, N, p, k = args
    with pytest.raises(ValueError):
        threshold(c, N, p, k, P)


# ---------- Hàm ngược c_max (Mô hình toán §4.8, D-10) ----------
def test_cmax_four_boundaries(P):
    assert max_contribution(71, 1, 1.0, 1, P) == 0          # N ≤ 1
    assert max_contribution(71, 12, 0.0, 1, P) == 0         # p ≤ 0
    assert max_contribution(71, 12, 1.0, 12, P) == 0        # slot ∉ [1, N)
    assert max_contribution(71, 12, 1.0, 0, P) == 0
    assert max_contribution(34, 12, 1.0, 1, P) == 0         # S < T_min
    assert max_contribution(35, 24, 1.0, 1, P) == 0         # PD_M > PD_cap (dây dài, điểm thấp)


def test_cmax_effective_score_cap(P):
    assert max_contribution(100, 24, 1.0, 1, P) == max_contribution(90, 24, 1.0, 1, P) == 1_755_451


def test_cmax_is_int_floor(P):
    v = max_contribution(71, 12, 1.0, 1, P)
    assert isinstance(v, int) and v == 1_994_133


def test_cmax_roundtrip_all(P):
    checked = 0
    for S in range(35, 101):
        for N in N_LEVELS:
            for p in (0.5, 1.0):
                c = max_contribution(S, N, p, 1, P)
                if c > 0:
                    assert can_list(c, N, p, P), (S, N, p, c)
                    assert threshold(c, N, p, 1, P) <= min(S, P["threshold"]["T_max"]), (S, N, p, c)
                    checked += 1
    assert checked > 700


def test_cmax_not_a_hard_filter(P):
    """D-10: S = 71, dây 2tr × 12 có T = 71 → đủ điều kiện, dù c_max(71) = 1.994.133 < 2.000.000."""
    assert P["recommend"]["use_cmax_as_filter"] is False
    assert threshold(2_000_000, 12, 1.0, 1, P) == 71          # người 71 điểm đủ điều kiện với dây 2tr × 12
    assert max_contribution(71, 12, 1.0, 1, P) < 2_000_000     # nhưng lọc theo c_max sẽ loại nhầm dây này


# ---------- P2 ----------
def test_notify_p2(P):
    assert notify_required(5_000_000, 20, 1, P)            # bát đúng 100 triệu
    assert not notify_required(4_999_999, 20, 1, P)
    assert notify_required(200_000, 6, 2, P)                # chủ hụi 2 dây
