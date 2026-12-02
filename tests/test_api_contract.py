"""C — kiểm tra 12 endpoint, các kịch bản demo (Bước 5.6) và parity fixtures ↔ công thức/policy.

Cập nhật ảnh chụp đề xuất sau khi đổi fixtures có chủ đích:
    UPDATE_SNAPSHOT=1 pytest tests/test_api_contract.py -k snapshot
"""

import json
import os

import pytest
from fastapi.testclient import TestClient

from api.build_fixtures import build
from api.contracts import RecEngineProtocol, RiskEngineProtocol  # noqa: F401  (import = hợp đồng tồn tại)
from api.main import FIXTURES_DIR, GROUPS_MAP, POLICY, USERS_MAP, app, score_from_pd

AGREE = {"agreement_version": POLICY["agreement_version"], "accepted_agreement": True}


@pytest.fixture()
def client():
    with TestClient(app) as c:
        c.post("/demo/reset")
        yield c


def elig(client, uid, gid, slot=None):
    params = {"user_id": uid, "group_id": gid}
    if slot is not None:
        params["slot"] = slot
    return client.get("/eligibility", params=params).json()


# ---------------- Hợp đồng từng endpoint ----------------
def test_health_and_reset(client):
    body = client.get("/health").json()
    assert body == {"status": "ok", "engine_mode": "fixtures", "policy_version": POLICY["version"]}
    assert client.post("/demo/reset").json()["success"] is True


def test_score_all_personas(client):
    for uid in USERS_MAP:
        body = client.get(f"/users/{uid}/score").json()
        assert 0 <= body["score"] <= 100 and len(body["reason_codes"]) <= 3
    assert client.get("/users/1/score").json()["active_groups"] == 1  # Lan đang ở dây 107
    assert client.get("/users/999/score").status_code == 404


def test_groups_list_filters_and_detail(client):
    assert len(client.get("/groups").json()) == 7
    cheap = client.get("/groups", params={"max_contribution": 500000}).json()
    assert {g["group_id"] for g in cheap} == {101, 102, 107}
    only = client.get("/groups", params={"user_id": 4, "only_eligible": True}).json()
    assert [g["group_id"] for g in only] == [101]  # Tuấn chỉ đủ điều kiện dây 200k

    d = client.get("/groups/104", params={"user_id": 2}).json()
    assert [s["threshold"] for s in d["slot_thresholds"]] == [71, 70, 68, 66, 64, 62, 59, 56, 51, 45, 35, 35]
    slot4 = d["slot_thresholds"][3]
    assert slot4["is_taken"] is False and slot4["is_eligible_for_user"] is True
    assert client.get("/groups/999").status_code == 404


def test_agreement_has_p1_p3_p4_terms(client):
    body = client.get("/groups/104/agreement").json()
    assert body["agreement_version"] == POLICY["agreement_version"]
    assert "P3" in body["default_handling_clause"] and "P4" in body["withdrawal_clause"]
    assert "không bồi hoàn" in body["platform_disclaimer"]


def test_ledger_seed_balanced_and_full_pot(client):
    body = client.get("/groups/107/ledger").json()
    assert body["is_balanced"] is True
    payouts = [e["amount"] for e in body["entries"] if e["type"] == "payout"]
    assert payouts == [body["pot_per_period"]]  # L2/L3: bát = N·c


# ---------------- Kịch bản 5 persona (Bước 5.6) ----------------
def test_minh_near_miss_and_late_slot_unlock(client):
    r1 = elig(client, 2, 104)
    assert r1["status"] == "NOT_ELIGIBLE" and r1["gap"] == 4 and 4 in r1["eligible_late_slots"]
    assert elig(client, 2, 104, slot=4)["status"] == "ELIGIBLE"
    near = client.get("/users/2/recommendations").json()["near_miss"]
    assert any(n["group"]["group_id"] == 104 and n["earliest_eligible_slot"] == 4 for n in near)


def test_ha_thin_file_and_tuan_affordability(client):
    assert elig(client, 3, 102)["status"] == "ELIGIBLE"          # T=50 không > 50
    r_big = elig(client, 3, 103)
    assert r_big["status"] == "REVIEW_REQUIRED" and "THIN_FILE" in r_big["reasons"]
    r_tuan = elig(client, 4, 102)
    assert r_tuan["status"] == "NOT_ELIGIBLE" and "AFFORDABILITY" in r_tuan["reasons"]


def test_affordability_counts_groups_joined_in_app(client):
    # Minh: (2,5tr + 0,2tr + 2tr + 1tr) / 18tr = 31,7% > 30% → phải bị chặn ở dây thứ ba
    # (nếu chỉ tính nghĩa vụ gốc: (2,5 + 1) / 18 = 19% → lọt luật)
    assert client.post("/groups/101/join", json={"user_id": 2, **AGREE}).status_code == 200
    assert client.post("/groups/104/join", json={"user_id": 2, "slot_k": 4, **AGREE}).status_code == 200
    r = elig(client, 2, 103)
    assert r["status"] == "NOT_ELIGIBLE" and r["reasons"] == ["AFFORDABILITY"]


def test_max_three_active_groups(client):
    for gid in (101, 102):
        assert client.post(f"/groups/{gid}/join", json={"user_id": 1, **AGREE}).status_code == 200
    # Lan đã ở 107 + 101 + 102 = 3 dây
    assert elig(client, 1, 104)["reasons"] == ["MAX_GROUPS"]


def test_organizer_cannot_join_own_group(client):
    r = elig(client, 5, 104)
    assert r["reasons"] == ["ALREADY_JOINED"]


def test_join_requires_agreement_and_prevents_duplicate(client):
    bad = client.post("/groups/101/join", json={**AGREE, "user_id": 2, "accepted_agreement": False})
    assert bad.status_code == 400
    wrong_version = client.post("/groups/101/join", json={**AGREE, "user_id": 2, "agreement_version": "v0"})
    assert wrong_version.status_code == 400
    ok = client.post("/groups/101/join", json={"user_id": 2, **AGREE})
    assert ok.status_code == 200 and ok.json()["slot_k"] == 4
    assert client.post("/groups/101/join", json={"user_id": 2, **AGREE}).status_code == 403
    taken = client.post("/groups/102/join", json={"user_id": 3, "slot_k": 1, **AGREE})
    assert taken.status_code == 403  # kỳ 1 đã có người → FULL


def test_threshold_preview_l7_l4_and_p2(client):
    r_block = client.post("/threshold/preview",
                          json={"contribution": 2000000, "n_slots": 24, "period_m": 1.0, "organizer_id": 5}).json()
    assert r_block["can_list"] is False and r_block["t_raw"] > 90 and "L7" in r_block["block_reason_vi"]

    r_p2 = client.post("/threshold/preview",
                       json={"contribution": 5000000, "n_slots": 20, "period_m": 0.5, "organizer_id": 5}).json()
    assert r_p2["threshold"] == 90 and r_p2["can_list"] is True and r_p2["notify_required"] is True

    # L4: Lan (82 điểm) không đủ làm chủ hụi dây cần 84 điểm
    r_l4 = client.post("/threshold/preview",
                       json={"contribution": 5000000, "n_slots": 12, "period_m": 1.0, "organizer_id": 1}).json()
    assert r_l4["can_list"] is False and "L4" in r_l4["block_reason_vi"]
    assert r_l4["max_contribution_suggested"] < 5000000

    assert client.post("/threshold/preview",
                       json={"contribution": 1000000, "n_slots": 12, "period_m": 2.0}).status_code == 400


def test_recommendations_zero_eligibility_violation(client):
    for uid in USERS_MAP:
        rec = client.get(f"/users/{uid}/recommendations", params={"k": 5}).json()
        for item in rec["recommendations"]:
            assert item["group"]["eligibility"]["status"] == "ELIGIBLE"
            assert item["group"]["organizer_id"] != uid
        for nm in rec["near_miss"]:
            assert nm["group"]["eligibility"]["reasons"] == ["SCORE_BELOW"]
            assert 0 < nm["gap"] <= POLICY["eligibility"]["near_miss_max_gap"]


def test_simulate_default_p3(client):
    sim = client.post("/demo/simulate-default", json={"group_id": 107, "defaulting_user_id": 99, "period": 2})
    assert sim.status_code == 200
    body = sim.json()
    assert body["ledger"]["is_balanced"] is True
    period2 = [e for e in body["ledger"]["entries"] if e["period"] == 2]
    assert [e["user_name"] for e in period2 if e["type"] == "cover_by_organizer"] == ["Chị Tư"]
    assert [(e["user_name"], e["amount"]) for e in period2 if e["type"] == "payout"] == [("Lan", 3000000)]
    assert all(e["user_id"] != 99 for e in period2 if e["type"] == "contribute")

    again = client.post("/demo/simulate-default", json={"group_id": 107, "defaulting_user_id": 98, "period": 2})
    assert again.status_code == 409  # không ghi trùng kỳ
    not_running = client.post("/demo/simulate-default", json={"group_id": 103, "defaulting_user_id": 1, "period": 2})
    assert not_running.status_code == 409  # dây chưa đủ người
    outsider = client.post("/demo/simulate-default", json={"group_id": 107, "defaulting_user_id": 2, "period": 3})
    assert outsider.status_code == 404


# ---------------- Parity: fixtures ↔ công thức trong policy.yaml ----------------
def test_users_fixture_matches_scale():
    for u in USERS_MAP.values():
        assert round(score_from_pd(u["pd_12m"])) == u["score"], u["name"]
        assert sum(f["points"] for f in u["feature_breakdown"]) == u["score"], u["name"]


def test_groups_fixture_matches_formulas():
    """Nếu đổi policy.yaml hoặc cấu trúc dây: chạy `python -m api.build_fixtures`."""
    groups = list(GROUPS_MAP.values())
    assert build(groups) == groups


def test_resources_reference_table():
    """Bảng §4.7 của mô hình toán (đã kiểm chứng bằng công thức đóng)."""
    expect = {101: (16.20, 35), 102: (50.00, 50), 103: (60.70, 61), 104: (71.04, 71), 105: (84.46, 84)}
    for gid, (t_raw, t) in expect.items():
        assert (GROUPS_MAP[gid]["t_raw"], GROUPS_MAP[gid]["threshold"]) == (t_raw, t)


def test_recommendations_snapshot(client):
    """api/fixtures/recommendations.json = ảnh chụp dự phòng cho frontend (Bước 5.6), phải khớp API."""
    path = FIXTURES_DIR / "recommendations.json"
    live = [client.get(f"/users/{uid}/recommendations").json() for uid in sorted(USERS_MAP)]
    if os.environ.get("UPDATE_SNAPSHOT"):
        path.write_text(json.dumps(live, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert json.loads(path.read_text(encoding="utf-8")) == live
