"""Lớp API (vai trò C): 13 endpoint, kịch bản persona (Bước 5.6), parity fixtures ↔ hợp đồng công thức huiscore,
và tiêu chí "Xong khi" của PHASE_LOGS/PHASE_1/HANDOVER_AB_TO_C.md (C-01 … C-14).

Cập nhật ảnh chụp đề xuất sau khi đổi fixtures có chủ đích:
    UPDATE_SNAPSHOT=1 pytest tests/test_api_contract.py -k snapshot
"""

import json
import logging
import os
import re
from pathlib import Path

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from api.build_fixtures import build
from api.contracts import RecEngineProtocol, RiskEngineProtocol  # noqa: F401  (import = hợp đồng tồn tại)
from api.db import get_conn
from api.main import FIXTURES_DIR, GROUPS_MAP, P, USERS_MAP, app
from huiscore import threshold as TH
from huiscore.eligibility_rules import is_thin_file

ROOT = Path(__file__).resolve().parent.parent
AGREE = {"agreement_version": P["agreement_version"], "accepted_agreement": True}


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


def join(client, gid, uid, slot=None, **kw):
    body = {"user_id": uid, **AGREE, **kw}
    if slot is not None:
        body["slot_k"] = slot
    return client.post(f"/groups/{gid}/join", json=body)


def assert_error(resp, status, code, reasons=None):
    """Khuôn lỗi thống nhất (QĐ-L3-1 = A; C-07)."""
    assert resp.status_code == status, resp.text
    body = resp.json()
    assert set(body) == {"detail", "request_id"}
    assert set(body["detail"]) == {"code", "message_vi", "reasons"}
    assert body["detail"]["code"] == code and body["detail"]["message_vi"]
    assert body["detail"]["reasons"] == (reasons or [])
    assert resp.headers["X-Request-ID"] == body["request_id"]


# ---------------- Hợp đồng từng endpoint ----------------
def test_thirteen_endpoints():
    routes = {(m, r.path) for r in app.routes if isinstance(r, APIRoute) for m in r.methods}
    assert len(routes) == 13
    assert ("POST", "/check") in routes


def test_health_and_reset(client):
    body = client.get("/health").json()
    assert body == {"status": "ok", "engine_mode": "fixtures", "policy_version": P["version"]}
    assert client.post("/demo/reset").json()["success"] is True
    assert client.get("/health").headers["X-Request-ID"]


def test_score_all_personas_points_display_sum(client):
    """C-09: tổng points_display = score; reason_codes là mã đặc trưng."""
    features = {f["feature"] for u in USERS_MAP.values() for f in u["feature_breakdown"]}
    for uid, u in USERS_MAP.items():
        body = client.get(f"/users/{uid}/score").json()
        assert 0 <= body["score"] <= 100 and len(body["reason_codes"]) <= 3
        assert sum(f["points_display"] for f in body["feature_breakdown"]) == body["score"] == u["score"]
        assert set(body["reason_codes"]) <= features
    assert client.get("/users/1/score").json()["active_groups"] == 1  # Lan đang ở dây 107
    assert_error(client.get("/users/999/score"), 404, "NOT_FOUND")


def test_groups_list_filters_and_detail(client):
    assert len(client.get("/groups").json()) == 7
    cheap = client.get("/groups", params={"max_c": 500000}).json()
    assert {g["group_id"] for g in cheap} == {101, 102, 107}
    assert {g["group_id"] for g in client.get("/groups", params={"min_c": 2000000}).json()} == {104, 105, 106}
    assert {g["group_id"] for g in client.get("/groups", params={"max_months": 6}).json()} == {101, 107}
    only = client.get("/groups", params={"user_id": 4, "only_eligible": True}).json()
    assert [g["group_id"] for g in only] == [101]  # Tuấn chỉ đủ điều kiện dây 200k

    d = client.get("/groups/104", params={"user_id": 2}).json()
    assert [s["threshold"] for s in d["slot_thresholds"]] == [71, 70, 68, 66, 64, 62, 59, 56, 51, 45, 35, 35]
    slot4 = d["slot_thresholds"][3]
    assert slot4["is_taken"] is False and slot4["is_eligible_for_user"] is True and slot4["ead"] == 2000000 * 8
    assert_error(client.get("/groups/999"), 404, "NOT_FOUND")


def test_agreement_has_p1_p3_p4_terms(client):
    body = client.get("/groups/104/agreement").json()
    assert body["agreement_version"] == P["agreement_version"]
    assert "P3" in body["default_handling_clause"] and "P4" in body["withdrawal_clause"]
    assert "không bồi hoàn" in body["platform_disclaimer"]


def test_ledger_seed_balanced_and_full_pot(client):
    body = client.get("/groups/107/ledger").json()
    assert body["is_balanced"] is True
    payouts = [e["amount"] for e in body["entries"] if e["type"] == "payout"]
    assert payouts == [body["pot_per_period"]]  # L2/L3: bát = N·c


# ---------------- Kịch bản persona (Bước 5.6; D-10; C-04) ----------------
def test_minh_near_miss_and_late_slot_unlock(client):
    r1 = elig(client, 2, 104)
    assert r1["status"] == "NOT_ELIGIBLE" and r1["reasons"] == ["SCORE_BELOW"] and r1["gap"] == 4
    assert 4 in r1["eligible_late_slots"]
    r4 = elig(client, 2, 104, slot=4)
    assert r4["status"] == "ELIGIBLE" and r4["gap"] is None and r4["threshold"] == 66
    near = client.get("/users/2/recommendations").json()["near_miss"]
    assert any(n["group"]["group_id"] == 104 and n["earliest_eligible_slot"] == 4 for n in near)


def test_ha_score_below_before_thin_file_and_tuan_affordability(client):
    """C-04, kết quả bắt buộc theo D-10."""
    r104 = elig(client, 3, 104)
    assert (r104["status"], r104["reasons"], r104["gap"]) == ("NOT_ELIGIBLE", ["SCORE_BELOW"], 9)
    r103 = elig(client, 3, 103)
    assert (r103["status"], r103["reasons"], r103["gap"]) == ("REVIEW_REQUIRED", ["THIN_FILE"], None)
    r102 = elig(client, 3, 102)
    assert (r102["status"], r102["reasons"]) == ("ELIGIBLE", [])  # T = 50 không > 50
    r_tuan = elig(client, 4, 102)
    assert r_tuan["status"] == "NOT_ELIGIBLE" and r_tuan["reasons"] == ["AFFORDABILITY"]


def test_missing_inflow_is_affordability_not_crash(client, monkeypatch):
    monkeypatch.setitem(USERS_MAP[4], "inflow_month_avg", None)
    r = elig(client, 4, 101)
    assert r["status"] == "NOT_ELIGIBLE" and r["reasons"] == ["AFFORDABILITY"]


def test_closed_and_full_at_api_layer(client, monkeypatch):
    assert elig(client, 2, 107)["reasons"] == ["FULL"]          # dây 107 đủ người
    assert elig(client, 2, 104, slot=2)["reasons"] == ["FULL"]  # kỳ 2 đã có người
    monkeypatch.setitem(GROUPS_MAP[101], "status", "closed")
    assert elig(client, 2, 101)["reasons"] == ["CLOSED"]
    assert_error(join(client, 101, 2), 422, "CLOSED", ["CLOSED"])


def test_affordability_counts_groups_joined_in_app(client):
    # Minh: (2,5tr + 0,2tr + 2tr + 1tr) / 18tr = 31,7% > 30% → phải bị chặn ở dây thứ ba
    assert join(client, 101, 2).status_code == 201
    assert join(client, 104, 2, slot=4).status_code == 201
    r = elig(client, 2, 103)
    assert r["status"] == "NOT_ELIGIBLE" and r["reasons"] == ["AFFORDABILITY"]


def test_max_three_active_groups(client):
    for gid in (101, 102):
        assert join(client, gid, 1).status_code == 201
    assert elig(client, 1, 104)["reasons"] == ["MAX_GROUPS"]  # Lan đã ở 107 + 101 + 102


def test_organizer_cannot_join_own_group(client):
    assert elig(client, 5, 104)["reasons"] == ["ALREADY_JOINED"]
    assert_error(join(client, 104, 5, slot=5), 409, "ALREADY_JOINED", ["ALREADY_JOINED"])


def test_join_http_codes(client):
    """C-05: 201 / 409 / 422 (mã đọc từ policy.yaml › eligibility.http_status)."""
    assert_error(join(client, 101, 2, accepted_agreement=False), 422, "AGREEMENT_REQUIRED")
    assert_error(join(client, 101, 2, agreement_version="v0"), 422, "AGREEMENT_REQUIRED")
    ok = join(client, 101, 2)
    assert ok.status_code == P["eligibility"]["http_status"]["success"] == 201 and ok.json()["slot_k"] == 4
    assert_error(join(client, 101, 2), 409, "ALREADY_JOINED", ["ALREADY_JOINED"])
    assert_error(join(client, 102, 3, slot=1), 422, "FULL", ["FULL"])
    assert_error(join(client, 104, 3), 422, "SCORE_BELOW", ["SCORE_BELOW"])
    assert_error(join(client, 103, 3, slot=6), 422, "THIN_FILE", ["THIN_FILE"])


def test_join_without_slot_uses_first_free_slot_for_eligibility(client):
    """C-12 (L5): Minh × 104 không chọn kỳ → kỳ trống đầu tiên là 4 (T = 66 ≤ 67) → vào được, dù T_g = 71."""
    r = join(client, 104, 2)
    assert r.status_code == 201 and r.json()["slot_k"] == 4


def test_error_format_four_samples(client):
    """C-07: 404, 409, 422 Eligibility, 422 validate cùng một khuôn."""
    assert_error(client.get("/groups/999"), 404, "NOT_FOUND")
    assert join(client, 101, 2).status_code == 201
    assert_error(join(client, 101, 2), 409, "ALREADY_JOINED", ["ALREADY_JOINED"])
    assert_error(join(client, 102, 4), 422, "AFFORDABILITY", ["AFFORDABILITY"])
    assert_error(client.post("/threshold/preview", json={"contribution": -1, "n_slots": 12, "period_m": 1.0}),
                 422, "VALIDATION_ERROR")
    assert_error(client.get("/eligibility", params={"user_id": 2}), 422, "VALIDATION_ERROR")
    assert_error(client.get("/khong-co"), 404, "NOT_FOUND")


def test_threshold_preview_l7_l4_and_p2(client):
    r_block = client.post("/threshold/preview",
                          json={"contribution": 2000000, "n_slots": 24, "period_m": 1.0, "organizer_id": 5}).json()
    assert r_block["can_list"] is False and r_block["t_raw"] == 91.90 and r_block["threshold"] == 90
    assert "L7" in r_block["block_reason_vi"]

    r_p2 = client.post("/threshold/preview",
                       json={"contribution": 5000000, "n_slots": 20, "period_m": 0.5, "organizer_id": 5}).json()
    assert r_p2["threshold"] == 90 and r_p2["can_list"] is True and r_p2["notify_required"] is True

    # L4: Lan (82 điểm) không đủ làm chủ hụi dây cần 84 điểm; c_max chỉ là gợi ý
    r_l4 = client.post("/threshold/preview",
                       json={"contribution": 5000000, "n_slots": 12, "period_m": 1.0, "organizer_id": 1}).json()
    assert r_l4["can_list"] is False and "L4" in r_l4["block_reason_vi"]
    assert r_l4["max_contribution_suggested"] == TH.max_contribution(82, 12, 1.0, 1, P) < 5000000

    # D-10: kỳ cuối EAD = 0 → PD_cap rồi quy đổi hazard (1tr × 24, kỳ 24 = 40)
    r_last = client.post("/threshold/preview", json={"contribution": 1000000, "n_slots": 24, "period_m": 1.0}).json()
    assert r_last["slot_thresholds"][-1] == {"slot_k": 24, "ead": 0, "threshold": 40, "is_taken": False,
                                            "is_eligible_for_user": None}

    assert_error(client.post("/threshold/preview", json={"contribution": 1000000, "n_slots": 12, "period_m": 2.0}),
                 422, "VALIDATION_ERROR")


def test_recommendations_zero_eligibility_violation(client):
    for uid in USERS_MAP:
        rec = client.get(f"/users/{uid}/recommendations", params={"k": 5}).json()
        assert len(rec["recommendations"]) <= 5
        for item in rec["recommendations"]:
            assert item["group"]["eligibility"]["status"] == "ELIGIBLE"
            assert item["group"]["organizer_id"] != uid
            assert len(item["reasons_vi"]) == P["recommend"]["reasons_per_item"] == 2  # C-10
        for nm in rec["near_miss"]:
            assert nm["group"]["eligibility"]["reasons"] == ["SCORE_BELOW"]
            assert 0 < nm["gap"] <= P["eligibility"]["near_miss_gap"]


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
    assert_error(again, 409, "DEMO_STATE_CONFLICT")  # không ghi trùng kỳ
    not_running = client.post("/demo/simulate-default", json={"group_id": 103, "defaulting_user_id": 1, "period": 2})
    assert_error(not_running, 409, "DEMO_STATE_CONFLICT")  # dây chưa đủ người
    outsider = client.post("/demo/simulate-default", json={"group_id": 107, "defaulting_user_id": 2, "period": 3})
    assert_error(outsider, 404, "NOT_FOUND")


# ---------------- POST /check (C-06) ----------------
S1 = {"group": {"contribution": 2000000, "n_slots": 12, "period_m": 1.0, "slot": 1, "hui_type": "khong_lai",
                "promised_interest_pct_year": 30, "has_written_agreement": False, "can_view_ledger": True,
                "organizer_groups": 1}}
S2 = {"group": {"contribution": 500000, "n_slots": 10, "period_m": 1.0, "slot": None, "hui_type": "khong_lai",
                "promised_interest_pct_year": None, "has_written_agreement": True, "can_view_ledger": True,
                "organizer_groups": 1}}
S3 = {"group": {"contribution": 2000000, "n_slots": 24, "period_m": 1.0, "slot": 1, "hui_type": "khong_lai",
                "promised_interest_pct_year": None, "has_written_agreement": True, "can_view_ledger": False,
                "organizer_groups": 2}}
_SAMPLES = {s["id"]: s for s in json.loads((FIXTURES_DIR / "check_samples.json").read_text(encoding="utf-8"))["samples"]}
for _k, _req in (("S1", S1), ("S2", S2), ("S3", S3)):
    _req["me"] = dict(_SAMPLES[_k]["me"])

EXPECT = {  # HANDOVER C-06, bảng "Ba form mẫu" (đã chạy bằng huiscore, khớp tuyệt đối)
    "S1": dict(threshold=71, t_raw=71.04, ead=22_000_000, can_list=True, self_score=64, gap=7, burden_ratio=0.2667,
               c_max=1_245_007, flags=["INTEREST_ABOVE_CAP", "NO_WRITTEN_AGREEMENT", "SLOT_SCORE_GAP"],
               t_by_slot=[71, 70, 68, 66, 64, 62, 59, 56, 51, 45, 35, 35]),
    "S2": dict(threshold=44, t_raw=43.98, ead=4_500_000, can_list=True, self_score=55, gap=None, burden_ratio=0.25,
               c_max=1_003_804, flags=[], t_by_slot=[44, 42, 40, 37, 35, 35, 35, 35, 35, 35]),
    "S3": dict(threshold=90, t_raw=91.90, ead=46_000_000, can_list=False, self_score=80, gap=10, burden_ratio=0.3333,
               c_max=885_903, flags=["NO_LEDGER_ACCESS", "UBND_NOTICE_REQUIRED", "ABOVE_T_MAX", "SLOT_SCORE_GAP"],
               t_by_slot=[90, 90, 90, 90, 89, 88, 87, 87, 86, 85, 84, 82, 81, 80, 78, 76, 74, 72, 69, 66, 62, 55, 44, 40]),
}


@pytest.mark.parametrize("sid,req", [("S1", S1), ("S2", S2), ("S3", S3)])
def test_check_three_samples_exact(client, sid, req):
    r = client.post("/check", json=req)
    assert r.status_code == 200, r.text
    b, e = r.json(), EXPECT[sid]
    for key in ("threshold", "t_raw", "ead", "can_list", "self_score", "gap", "burden_ratio", "c_max"):
        assert b[key] == e[key], (sid, key, b[key], e[key])
    assert [s["threshold"] for s in b["t_by_slot"]] == e["t_by_slot"]
    assert b["threshold_g"] == e["t_by_slot"][0]
    assert [f["code"] for f in b["flags"]] == e["flags"]
    assert b["burden_cap"] == P["eligibility"]["max_burden"]
    assert b["self_score_label_vi"] == P["check"]["self_report"]["label_vi"]
    assert b["stored"] is False and b["disclaimer_vi"]
    assert len(b["safer_groups"]) <= 3
    for sg in b["safer_groups"]:
        assert len(sg["reasons_vi"]) == 2


def test_check_thin_profile_only_gets_small_groups(client):
    b = client.post("/check", json=S2).json()
    assert b["safer_groups"], "S2 phải có dây an toàn hơn để gợi ý"
    assert all(sg["group"]["threshold"] <= P["recommend"]["profile"]["thin_profile_max_T"] for sg in b["safer_groups"])


def test_check_unknown_form_uses_nearest_sample_with_label(client):
    req = json.loads(json.dumps(S1))
    req["me"]["income_month"] = 16000000
    b = client.post("/check", json=req).json()
    assert b["self_score"] == 64 and b["self_score_label_vi"].endswith("(dữ liệu mẫu)")


def test_check_rejects_co_lai(client):
    """QĐ-L2-7: tạm khóa hụi có lãi."""
    req = json.loads(json.dumps(S1))
    req["group"]["hui_type"] = "co_lai"
    r = client.post("/check", json=req)
    assert_error(r, P["check"]["unsupported_hui_type_status"], "UNSUPPORTED_HUI_TYPE")
    assert "không lãi" in r.json()["detail"]["message_vi"]


def test_check_is_private_no_store_no_log(client, caplog):
    """Riêng tư: /check không thêm dòng SQLite và log không chứa giá trị income_month."""
    def counts():
        with get_conn() as conn:
            return tuple(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("memberships", "ledger"))

    before = counts()
    with caplog.at_level(logging.DEBUG):
        assert client.post("/check", json=S1).status_code == 200
        bad = json.loads(json.dumps(S1))
        bad["group"]["n_slots"] = 1
        assert client.post("/check", json=bad).status_code == 422
    assert counts() == before
    income = str(S1["me"]["income_month"])
    assert income not in caplog.text and f"{int(income):,}" not in caplog.text


# ---------------- Kiểm tra mã nguồn (C-01, C-02, C-03, C-08, C-14) ----------------
def _src(*dirs):
    for d in dirs:
        for f in (ROOT / d).rglob("*.py"):
            if f.name != Path(__file__).name:
                yield f, f.read_text(encoding="utf-8")


def test_no_old_policy_keys():
    old = ["anchor" + "_score", "anchor" + "_odds", "b0" + "_vnd", "max_affordability" + "_ratio",
           "thin_file_review" + "_threshold", "near_miss_max" + "_gap", "ubnd" + "_notify", "compli" + "ance"]
    pat = re.compile("|".join(old))
    hits = [f"{f.relative_to(ROOT)}: {m.group(0)}" for f, s in _src("api", "tests") for m in pat.finditer(s)]
    assert hits == []


def test_api_does_not_reimplement_formulas():
    pat = re.compile(r"math\.log|math\.exp|\bround\(|class ReasonCode|allow_origins=\[\"\*\"\]")
    hits = [f"{f.relative_to(ROOT)}: {m.group(0)}" for f, s in _src("api") for m in pat.finditer(s)]
    assert hits == []


def test_c_trial_code_removed_from_package_paths():
    # scorecard.py của C (số liệu thử) đã bỏ; huiscore/scorecard.py hiện hành là mô hình của AB (Phase 3, 21:00 03/12)
    trial = {"calibrate_policy.py", "data_quality.py", "eligibility.py", "validate_risk.py"}
    assert not trial & {f.name for f in (ROOT / "huiscore").glob("*.py")}
    assert not any("c_sandbox" in s for _, s in _src("api", "tests", "huiscore", "huirec"))


# ---------------- Parity: fixtures ↔ hợp đồng công thức (C-02) ----------------
def test_users_fixture_matches_scale_and_thin_file(P):
    for u in USERS_MAP.values():
        assert TH.score_int(TH.score_from_pd(u["pd_12m"], P), P) == u["score"], u["name"]
        assert sum(f["points"] for f in u["feature_breakdown"]) == u["score"], u["name"]
        assert u["thin_file"] == is_thin_file(u["tenure_months"], u["n_payment_periods"], P), u["name"]


def test_groups_fixture_parity_with_huiscore(P):
    for g in GROUPS_MAP.values():
        c, n, p = g["contribution"], g["n_slots"], g["period_m"]
        assert g["slot_thresholds"] == TH.threshold_curve(c, n, p, P), g["group_id"]
        assert abs(g["t_raw"] - TH.threshold_raw(c, n, p, 1, P)) <= 0.01, g["group_id"]
        assert g["threshold"] == TH.threshold(c, n, p, 1, P)


def test_groups_fixture_matches_build():
    """Nếu đổi policy.yaml hoặc cấu trúc dây: chạy `python -m api.build_fixtures`."""
    groups = list(GROUPS_MAP.values())
    assert build(groups) == groups


def test_reference_table_math_model_4_7():
    """Bảng §4.7 của Mô hình toán PATCHED (đã kiểm chứng bằng công thức đóng)."""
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
