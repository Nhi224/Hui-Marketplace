"""Phase 2 · Bước 2.1, 2.2: tiêu chí "Xong khi" của PX-01 §6.1, §6.2 và hợp đồng models.py.

Kiểm tra chất lượng đầy đủ (data_quality.md, 6 biểu đồ) là Bước 2.3, không làm ở đây.
Chạy: pytest -q tests/test_data_generation.py   (≈ 15 giây: sinh dữ liệu 2 lần để kiểm tính tất định)
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from huiscore import generate_data as g21
from huiscore.features import default_label, risk_features
from huiscore.threshold import can_list
from huirec import generate_data as g22
from models import (
    HuiGroupRecord, InteractionRecord, PaymentMonthlyRecord, UserPrefRecord, UserRecord,
)

ROOT = Path(__file__).resolve().parent.parent


def _records(df: pd.DataFrame):
    for row in df.to_dict(orient="records"):
        yield {k: (None if (v is pd.NA or (isinstance(v, float) and np.isnan(v))) else v) for k, v in row.items()}


@pytest.fixture(scope="session")
def data(tmp_path_factory, P):
    out = tmp_path_factory.mktemp("raw")
    users, payments, truth = g21.generate(P=P)
    users.to_parquet(out / "users.parquet", index=False)
    groups, prefs, inter, ctruth = g22.generate(out, P=P)
    return dict(users=users, payments=payments, truth=truth, groups=groups, prefs=prefs, inter=inter, ctruth=ctruth, out=out)


# ---------------- Bước 2.1 ----------------
def test_21_sizes_and_contract(data, P):
    u, pm = data["users"], data["payments"]
    assert len(u) == P["data_sim"]["n_users"] and u["user_id"].is_unique
    assert pm["month"].between(1, P["data_sim"]["n_months"]).all()
    assert not pm.duplicated(["user_id", "month"]).any()
    for r in _records(u):
        UserRecord(**r)
    for r in _records(pm.sample(20_000, random_state=0)):
        PaymentMonthlyRecord(**r)


def test_21_default_rate_and_auc_ceiling(data, P):
    rz = data["truth"]["realized"]
    tgt, tol = P["validation"]["default_rate_target"], P["validation"]["default_rate_tolerance"]
    assert abs(rz["default_rate"] - tgt) <= tol                      # 8% ± 1 (PX-01 §6.1)
    assert 0.78 <= rz["auc_ceiling"] <= 0.90                          # AUC trần (PX-01 §6.1)


def test_21_edge_scenarios(data, P):
    u = data["users"]
    assert abs((u["tenure_months"] < 3).mean() - P["data_sim"]["thin_file_share"]) <= 0.015
    assert abs(u["inflow_month_avg"].isna().mean() - P["data_sim"]["missing_inflow_share"]) <= 0.01
    assert abs(data["truth"]["realized"]["outlier_share"] - P["data_sim"]["outlier_share"]) <= 0.006


def test_21_default_monotone_by_archetype(data):
    rates = list(data["truth"]["realized"]["default_rate_by_archetype"].values())   # theo thứ tự μ tăng dần
    assert all(a < b for a, b in zip(rates, rates[1:]))


def test_21_label_only_from_outcome_window(data, P):
    """Nhãn tính lại CHỈ từ tháng 13–24 khớp tuyệt đối với nhãn sinh ra (generate() đã assert); kiểm thêm:
    người không vỡ hụi không có dấu hiệu vỡ hụi nào trong cửa sổ kết quả, và đặc trưng chỉ dùng tháng 1–12."""
    y = default_label(data["payments"], P)
    assert abs(y.mean() - data["truth"]["realized"]["default_rate"]) < 1e-12
    pm = data["payments"]
    shifted = pm.assign(month=pm["month"].where(pm["month"] <= 12, pm["month"] + 100))   # đẩy tháng 13–24 ra xa
    f1 = risk_features(data["users"], pm, P).set_index("user_id")
    f2 = risk_features(data["users"], shifted, P).set_index("user_id")
    pd.testing.assert_frame_equal(f1, f2)                              # đặc trưng không đổi → không đọc tháng ≥ 13


def test_21_thin_file_has_few_periods(data, P):
    f = risk_features(data["users"], data["payments"], P)
    thin = data["users"]["tenure_months"].to_numpy() < 3
    assert (f["n_payment_periods"].to_numpy()[thin] < 3).all()


def test_21_truth_json_complete(data):
    t = data["truth"]
    for key in ("seed", "gamma0", "gamma", "gamma_r", "feature_standardization", "realized", "params"):
        assert key in t
    assert set(t["gamma"]) == set(g21.FEATURES)


def test_21_deterministic(data, P):
    u2, p2, _ = g21.generate(P=P)
    assert g21.content_hash(u2) == g21.content_hash(data["users"])
    assert g21.content_hash(p2) == g21.content_hash(data["payments"])


def test_21_committed_files_match_generator(data):
    raw = ROOT / "data" / "raw"
    if not (raw / "truth.json").exists():
        pytest.skip("chưa có data/raw (chạy make data)")
    t = json.loads((raw / "truth.json").read_text(encoding="utf-8"))
    if t.get("environment") != g21.environment():
        pytest.skip(f"Dữ liệu sinh ở môi trường khác ({t.get('environment')}); chạy `make data` để tái tạo trên máy này")
    assert t["content_hash"]["users"] == g21.content_hash(data["users"])
    assert t["content_hash"]["payments_monthly"] == g21.content_hash(data["payments"])


# ---------------- Bước 2.2 ----------------
def test_22_groups_contract_and_listing(data, P):
    gr = data["groups"]
    assert len(gr) == P["data_sim"]["n_groups"] and gr["group_id"].is_unique
    for r in _records(gr):
        HuiGroupRecord(**r)
    assert all(can_list(int(c), int(n), float(p), P) for c, n, p in gr[["contribution", "n_slots", "period_m"]].itertuples(index=False))
    assert (gr.loc[gr["status"] == "full", "filled"] == gr.loc[gr["status"] == "full", "n_slots"]).all()
    assert (gr["filled"] >= 1).all()                                   # chủ hụi giữ kỳ 1
    assert gr["organizer_id"].isin(data["users"]["user_id"]).all()
    assert (gr.groupby("organizer_id").size() >= 2).any()              # có ca P2 (chủ hụi ≥ 2 dây)


def test_22_prefs_contract_and_loglog(data):
    pr = data["prefs"]
    assert len(pr) == len(data["users"])
    for r in _records(pr):
        UserPrefRecord(**r)
    assert (pr["max_contribution"] > pr["pref_contribution"]).all()
    assert data["ctruth"]["realized"]["corr_log_pref_log_inflow"] > 0.6


def test_22_interactions_volume_funnel_and_limits(data, P):
    it = data["inter"]
    assert 24_000 <= len(it) <= 36_000                                  # ≈ 30.000 (Lộ trình Phase 2)
    assert not it.duplicated(["user_id", "group_id", "event"]).any()
    for r in _records(it.sample(5_000, random_state=0)):
        InteractionRecord(**r)
    first = it.pivot_table(index=["user_id", "group_id"], columns="event", values="ts", aggfunc="min")
    if "save" in first:
        s = first.dropna(subset=["save"])
        assert s["view"].notna().all() and (s["view"] <= s["save"]).all()
    if "join" in first:
        j = first.dropna(subset=["join"])
        assert j["save"].notna().all() and (j["save"] <= j["join"]).all()
    assert it[it["event"] == "join"].groupby("user_id").size().max() <= P["eligibility"]["max_active_groups"]
    closed = set(data["groups"].loc[data["groups"]["status"] == "closed", "group_id"])
    assert not it["group_id"].isin(closed).any()


def test_22_cold_start_marked(data):
    ct = data["ctruth"]
    cold = set(ct["cold_start_user_ids"])
    assert 0.12 <= len(cold) / len(data["users"]) <= 0.18
    assert not data["inter"]["user_id"].isin(cold).any()


def test_22_utility_differs_from_R(data):
    assert len(data["ctruth"]["utility_star"]["differs_from_R"]) >= 4


def test_22_deterministic(data, P):
    g2, p2, i2, _ = g22.generate(data["out"], P=P)
    for a, b in ((g2, data["groups"]), (p2, data["prefs"]), (i2, data["inter"])):
        assert g21.content_hash(a) == g21.content_hash(b)
