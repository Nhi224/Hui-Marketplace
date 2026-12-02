"""
Bộ kiểm định tự động cho Thuật toán A (Bước 3.7 — pytest + hypothesis):
- Property-based tests: miền điểm [0, 100], tính đơn điệu PD(S), EAD_{g,k}, T_{g,k}, T_g(c, N), tính tất định.
- Boundary tests: 5 luật Eligibility bảng A4, thiếu inflow không NaN, nhánh biên k=N (EAD=0), chặn niêm yết T^{raw} > T_max.
"""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from huiscore.config import load_policy
from huiscore.eligibility import check_organizer_listing, evaluate_eligibility
from huiscore.threshold import max_contribution, score_to_pd, threshold


# ==============================================================================
# 1. Property-based tests (Hypothesis)
# ==============================================================================


@given(s=st.integers(min_value=0, max_value=99))
@settings(max_examples=50)
def test_pd_strictly_decreases_with_score(s: int) -> None:
    policy = load_policy()
    assert score_to_pd(s + 1, policy) < score_to_pd(s, policy)


@given(
    c=st.integers(min_value=100_000, max_value=5_000_000),
    n=st.integers(min_value=4, max_value=24),
    p=st.sampled_from([0.5, 1.0]),
)
@settings(max_examples=60)
def test_threshold_monotonic_in_slot_and_deterministic(c: int, n: int, p: float) -> None:
    policy = load_policy()
    res_1 = threshold(c, n, p, slot=1, policy=policy)
    res_1_again = threshold(c, n, p, slot=1, policy=policy)
    assert res_1 == res_1_again  # Tất định

    prev_t = res_1["threshold"]
    prev_ead = res_1["ead"]
    for k in range(2, n + 1):
        res_k = threshold(c, n, p, slot=k, policy=policy)
        assert res_k["ead"] < prev_ead
        assert res_k["threshold"] <= prev_t
        assert 35 <= res_k["threshold"] <= 90
        prev_t = res_k["threshold"]
        prev_ead = res_k["ead"]


@given(
    c=st.integers(min_value=100_000, max_value=3_000_000),
    n=st.integers(min_value=6, max_value=20),
)
@settings(max_examples=50)
def test_threshold_increases_with_c_and_n(c: int, n: int) -> None:
    policy = load_policy()
    t_base = threshold(c, n, 1.0, slot=1, policy=policy)["threshold"]
    t_higher_c = threshold(c + 500_000, n, 1.0, slot=1, policy=policy)["threshold"]
    t_higher_n = threshold(c, n + 4, 1.0, slot=1, policy=policy)["threshold"]
    assert t_higher_c >= t_base
    assert t_higher_n >= t_base


# ==============================================================================
# 2. Kiểm thử biên & công thức mẫu (Mục 11.2 & 11.3)
# ==============================================================================


def test_last_slot_ead_zero_boundary() -> None:
    policy = load_policy()
    res = threshold(2_000_000, 12, 1.0, slot=12, policy=policy)
    assert res["ead"] == 0
    assert res["pd_max_lifetime"] == policy["threshold"]["PD_cap"]
    assert res["threshold"] == policy["threshold"]["T_min"]


def test_spec_example_thresholds_and_raw_listing_block() -> None:
    policy = load_policy()
    assert threshold(1_000_000, 12, 1.0, slot=1, policy=policy, b0_override=300_000)["threshold"] == 61
    assert threshold(2_000_000, 12, 1.0, slot=1, policy=policy, b0_override=300_000)["threshold"] == 71
    # Dây 2tr x 24 kỳ có T_raw > 90 -> bị chặn niêm yết dù threshold bị kẹp về 90
    over = threshold(2_000_000, 24, 1.0, slot=1, policy=policy, b0_override=300_000)
    assert over["threshold"] == 90
    assert over["threshold_raw"] > 90.0
    assert over["can_list"] is False


def test_max_contribution_inverse_consistency() -> None:
    policy = load_policy()
    c_max = max_contribution(70, 12, 1.0, slot=1, policy=policy)
    assert c_max > 0
    t_at_cmax = threshold(c_max, 12, 1.0, slot=1, policy=policy)["threshold_raw"]
    assert t_at_cmax <= 70.0 + 1e-6


def _sample_user(inflow: int | None = 20_000_000, oblig: int = 2_000_000) -> dict:
    return {
        "user_id": 1,
        "inflow_month_avg": inflow,
        "obligations_month": oblig,
        "tenure_months": 12,
    }


def _sample_group(status: str = "open", filled: int = 3, n_slots: int = 12, c: int = 1_000_000) -> dict:
    return {
        "group_id": 10,
        "status": status,
        "filled": filled,
        "n_slots": n_slots,
        "contribution": c,
        "period_m": 1.0,
    }


def test_eligibility_boundaries() -> None:
    policy = load_policy()
    g_open = _sample_group()
    t_req = threshold(1_000_000, 12, 1.0, slot=1, policy=policy)["threshold"]

    # 1. Dây đóng / đầy / đã tham gia
    assert evaluate_eligibility(_sample_user(), _sample_group(status="closed"), 80, False, policy=policy)["reasons"] == ["CLOSED"]
    assert evaluate_eligibility(_sample_user(), _sample_group(filled=12, n_slots=12), 80, False, policy=policy)["reasons"] == ["FULL"]
    assert evaluate_eligibility(_sample_user(), g_open, 80, False, already_joined=True, policy=policy)["reasons"] == ["ALREADY_JOINED"]

    # 2. Tối đa 3 dây
    assert evaluate_eligibility(_sample_user(), g_open, 80, False, active_groups=3, policy=policy)["reasons"] == ["MAX_GROUPS"]

    # 3. Affordability đúng biên 30% vs vượt 30%
    # Inflow 10tr, oblig 2tr + dây mới 1tr = 3tr (đúng 30%) -> ELIGIBLE nếu đủ điểm
    ok_30 = evaluate_eligibility(_sample_user(inflow=10_000_000, oblig=2_000_000), g_open, t_req, False, policy=policy)
    assert ok_30["status"] == "ELIGIBLE"
    # Vượt 30% -> AFFORDABILITY
    over_30 = evaluate_eligibility(_sample_user(inflow=10_000_000, oblig=2_100_000), g_open, t_req, False, policy=policy)
    assert over_30["reasons"] == ["AFFORDABILITY"]

    # Thiếu inflow -> không crash NaN, trả về NOT_ELIGIBLE / AFFORDABILITY
    miss_inf = evaluate_eligibility(_sample_user(inflow=None), g_open, 80, False, policy=policy)
    assert miss_inf["status"] == "NOT_ELIGIBLE" and miss_inf["reasons"] == ["AFFORDABILITY"]

    # 4. Hồ sơ mỏng & T > 50 -> REVIEW_REQUIRED
    thin_rev = evaluate_eligibility(_sample_user(), _sample_group(c=2_000_000), 85, True, policy=policy)
    assert thin_rev["status"] == "REVIEW_REQUIRED" and thin_rev["reasons"] == ["THIN_FILE"]

    # 5. Biên điểm S == T vs S == T - 1
    assert evaluate_eligibility(_sample_user(), g_open, t_req, False, policy=policy)["status"] == "ELIGIBLE"
    below = evaluate_eligibility(_sample_user(), g_open, t_req - 1, False, policy=policy)
    assert below["status"] == "NOT_ELIGIBLE" and below["reasons"] == ["SCORE_BELOW"] and below["gap"] == 1


def test_organizer_listing_and_p2_flag() -> None:
    policy = load_policy()
    # 5tr x 20 kỳ = 100 triệu -> kích hoạt cờ P2
    res = check_organizer_listing(organizer_score=90, c=5_000_000, N=20, p=1.0, policy=policy)
    assert res["notify_required"] is True
    # Chủ hụi có >= 2 dây -> kích hoạt cờ P2 dù bát < 100 triệu
    res2 = check_organizer_listing(organizer_score=80, c=500_000, N=12, p=1.0, organizer_active_groups=1, policy=policy)
    assert res2["notify_required"] is True
