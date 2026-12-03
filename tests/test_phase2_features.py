"""Phase 2 · Bước 2.3–2.5: tiêu chí "Xong khi" (Lộ trình 2.3–2.5, PX-01 §6) trên dữ liệu chính thức `data/raw/`.

Không sinh lại dữ liệu (đã kiểm ở test_data_generation.py). Chạy: python -m pytest -q tests/test_phase2_features.py
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from huiscore import build_features as bf_risk
from huiscore import threshold as TH
from huiscore.features import EXPECTED_RISK_DIRECTION, FEATURES, risk_features
from huiscore.quality import risk_checks
from huirec import build_features as bf_rec
from huirec.quality import rec_checks

ROOT = Path(__file__).resolve().parent.parent
RAW, PROC = ROOT / "data" / "raw", ROOT / "data" / "processed"


@pytest.fixture(scope="module")
def raw():
    t = {n: pd.read_parquet(RAW / f"{n}.parquet") for n in ("users", "payments_monthly", "hui_groups", "user_prefs", "interactions")}
    t["truth"] = json.loads((RAW / "truth.json").read_text(encoding="utf-8"))
    t["ctruth"] = json.loads((RAW / "choice_truth.json").read_text(encoding="utf-8"))
    return t


@pytest.fixture(scope="module")
def risk(P):
    return bf_risk.build(P, RAW)


@pytest.fixture(scope="module")
def recf(P):
    return bf_rec.build(P, RAW)


# ---------------- 2.3 ----------------
def test_23_no_blocking_quality_failure(raw, P):
    checks = risk_checks(raw["users"], raw["payments_monthly"], raw["truth"], P) + \
        rec_checks(raw["users"], raw["hui_groups"], raw["user_prefs"], raw["interactions"], raw["ctruth"], P)
    failed = [f"{c['id']}: {c['desc']} — {c['detail']}" for c in checks if c["blocking"] and not c["passed"]]
    assert failed == []
    assert len({c["id"] for c in checks}) == len(checks) >= 20


def test_23_report_and_six_figures_exist():
    """Bước 2.3 xuất đủ báo cáo và 6 biểu đồ (sinh bằng `python -m huiscore.dq_report`)."""
    md = ROOT / "reports" / "data_quality.md"
    if not md.exists():
        pytest.skip("chưa chạy huiscore.dq_report")
    figs = sorted((ROOT / "reports" / "figures").glob("dq_*.svg"))
    assert len(figs) == 6
    assert "không còn lỗi chặn G2" in md.read_text(encoding="utf-8")
    assert (ROOT / "docs" / "feature_dictionary.md").exists()


# ---------------- 2.4 ----------------
def test_24_risk_features_schema(risk, P):
    assert list(risk.columns) == bf_risk.COLUMNS
    assert len(risk) == P["data_sim"]["n_users"] and risk["user_id"].is_unique
    assert set(risk["default"].unique()) <= {0, 1}
    assert not (set(P["preprocess"]["excluded_features"]) | {"archetype", "r_u", "p_true"}) & set(risk.columns)
    # chỉ 3 đặc trưng được phép thiếu (thiếu thu nhập / < 2 tháng thu nhập) → bin missing ở 3.2
    nan_cols = set(risk.columns[risk.isna().any()])
    assert nan_cols <= {"log_inflow", "inflow_cv", "burden_ratio"}
    assert risk["on_time_rate_s"].between(0, 1, inclusive="neither").all()
    assert risk["burden_ratio"].dropna().le(P["preprocess"]["burden_ratio_cap"]).all()
    assert risk["buffer_months"].le(P["preprocess"]["buffer_months_cap"]).all()


def test_24_label_matches_truth(risk, raw):
    assert risk["default"].mean() == pytest.approx(raw["truth"]["realized"]["default_rate"], abs=1e-12)


def test_24_no_leakage_from_outcome_window(raw, P):
    """Đặc trưng không đổi khi xóa toàn bộ tháng 13–24 (point-in-time)."""
    pay = raw["payments_monthly"]
    full = risk_features(raw["users"], pay, P)
    obs_only = risk_features(raw["users"], pay[pay["month"] <= P["label"]["obs_window"][1]], P)
    pd.testing.assert_frame_equal(full, obs_only)


def test_24_univariate_direction_matches_model(risk):
    rho = risk[FEATURES + ["default"]].corr(method="spearman")["default"]
    wrong = {f: round(float(rho[f]), 3) for f in FEATURES if np.sign(rho[f]) != EXPECTED_RISK_DIRECTION[f]}
    assert wrong == {}


def test_24_committed_parquet_matches_builder(risk):
    path = PROC / "risk_features.parquet"
    if not path.exists():
        pytest.skip("chưa chạy python -m huiscore.build_features")
    pd.testing.assert_frame_equal(pd.read_parquet(path), risk)


# ---------------- 2.5 ----------------
def test_25_pref_features(recf, raw, P):
    pf, _ = recf
    assert list(pf.columns) == bf_rec.PREF_COLUMNS
    assert len(pf) == P["data_sim"]["n_users"] and pf["user_id"].is_unique
    assert not pf.isna().any().any()
    goal_cols = list(bf_rec.GOALS.values())
    assert (pf[goal_cols].sum(axis=1) == 1).all()               # one-hot đúng 1 mục tiêu
    assert pf["save_rate"].between(0, 1, inclusive="neither").all()
    cold = pf["is_cold_start"] == 1
    assert (pf.loc[cold, "save_rate"] == 0.5).all()              # làm trơn khi chưa có tương tác
    assert (pf.loc[cold, "avg_c_viewed_log"] == pf.loc[cold, "log_pref_c"]).all()
    assert set(raw["ctruth"]["cold_start_user_ids"]) <= set(pf.loc[cold, "user_id"])
    assert "n_joins" not in pf.columns                            # join là nhãn của 4.6


def test_25_pref_features_respect_time_cutoff(raw):
    inter = raw["interactions"]
    cut = int(inter["ts"].quantile(0.5))
    pf_cut = bf_rec.pref_features(raw["user_prefs"], inter, raw["hui_groups"], until_ts=cut)
    pf_manual = bf_rec.pref_features(raw["user_prefs"], inter[inter["ts"] < cut], raw["hui_groups"])
    pd.testing.assert_frame_equal(pf_cut, pf_manual)
    assert pf_cut["n_views"].sum() < bf_rec.pref_features(raw["user_prefs"], inter, raw["hui_groups"])["n_views"].sum()


def test_25_group_features(recf, raw, P):
    _, gf = recf
    assert list(gf.columns) == bf_rec.GROUP_COLUMNS
    assert len(gf) == P["data_sim"]["n_groups"] and gf["group_id"].is_unique
    assert (gf["M"] == gf["N"] * gf["p"]).all() and (gf["EAD"] == gf["pot"] - gf["pot"] / gf["N"]).all()
    assert gf["fill_rate"].between(0, 1).all() and gf["can_list"].all()
    for r in gf.itertuples():
        c = int(round(np.exp(r.log_c)))
        assert r.T_g == TH.threshold(c, int(r.N), float(r.p), 1, P)
        assert P["threshold"]["T_min"] <= r.T_g <= P["threshold"]["T_max"]


def test_25_committed_parquets_match_builder(recf):
    for name, df in zip(("pref_features", "group_features"), recf):
        path = PROC / f"{name}.parquet"
        if not path.exists():
            pytest.skip(f"chưa chạy python -m huirec.build_features ({name})")
        pd.testing.assert_frame_equal(pd.read_parquet(path), df)
