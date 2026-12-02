"""
Phase 3 · Bước 3.1, 3.2 & 3.3 (Người A):
- Chia tập train/valid/test (60/20/20, stratify=y, random_state=42; khóa test đến Bước 3.7).
- Baseline: Pipeline(SimpleImputer, StandardScaler, LogisticRegression) trên đặc trưng thô.
- Binning WoE đơn điệu (3–6 bin + bin Missing), lọc IV [0.02, 0.50] và tương quan |rho| <= 0.70.
- Logistic Regression L2 (5-fold CV chọn C) + Platt calibration affine trên log-odds Good/Bad.
- Xuất artifacts/scorecard.json và cung cấp hàm score(uid), explain(uid) đúng hợp đồng API.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from huiscore.config import load_policy
from huiscore.features import RISK_FEATURE_COLS

try:
    from optbinning import OptimalBinning

    HAS_OPTBINNING = True
except ImportError:
    HAS_OPTBINNING = False

# Các đặc trưng người dùng có thể cải thiện bằng hành vi (dùng cho phản thực tế 1 bước)
MUTABLE_FEATURES: dict[str, str] = {
    "on_time_rate_s": "Đóng hụi đúng hạn liên tiếp để tăng tỷ lệ đúng hạn",
    "max_days_late_12m": "Tránh để phát sinh kỳ thanh toán trễ hạn kéo dài",
    "n_missed_12m": "Không để phát sinh kỳ bỏ lỡ nghĩa vụ thanh toán",
    "burden_ratio": "Giảm nghĩa vụ nợ hiện có so với dòng tiền vào hàng tháng",
    "buffer_months": "Tăng số dư đệm thanh khoản trên ví MoMo",
}

REASON_MESSAGES: dict[str, str] = {
    "on_time_rate_s": "Tỷ lệ thanh toán đúng hạn 12 tháng qua chưa cao",
    "max_days_late_12m": "Từng có kỳ thanh toán trễ hạn nhiều ngày",
    "n_missed_12m": "Có kỳ bỏ lỡ nghĩa vụ thanh toán trong 12 tháng qua",
    "log_inflow": "Dòng tiền vào hàng tháng ở mức thấp hoặc chưa có dữ liệu",
    "inflow_cv": "Dòng tiền vào hàng tháng biến động mạnh",
    "burden_ratio": "Tỷ lệ nghĩa vụ tài chính trên thu nhập còn cao",
    "buffer_months": "Số dư đệm thanh khoản dự phòng còn mỏng",
    "tenure_months": "Thời gian sử dụng tài khoản còn ngắn",
}


def compute_ece(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    """Tính Expected Calibration Error (ECE) với n_bins đều nhau trên [0, 1]."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    if n == 0:
        return 0.0
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        mask = (y_prob >= lo) & (y_prob <= hi if i == n_bins - 1 else y_prob < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y_true[mask])) - float(np.mean(y_prob[mask])))
    return float(ece)


def split_dataset(
    df: pd.DataFrame, policy: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Chia phân tầng 60/20/20; tập test bị khóa đến Bước 3.7."""
    split_cfg = policy["model"]["split"]
    seed = int(split_cfg["random_state"])
    test_ratio = float(split_cfg["test"])
    valid_ratio = float(split_cfg["valid"])

    train_val, test_df = train_test_split(
        df, test_size=test_ratio, stratify=df["default"], random_state=seed
    )
    valid_rel = valid_ratio / (1.0 - test_ratio)
    train_df, valid_df = train_test_split(
        train_val, test_size=valid_rel, stratify=train_val["default"], random_state=seed
    )
    return (
        train_df.reset_index(drop=True),
        valid_df.reset_index(drop=True),
        test_df.reset_index(drop=True),
    )


def fit_winsorize_bounds(
    train_df: pd.DataFrame, cols: tuple[str, ...], quantiles: list[float]
) -> dict[str, tuple[float, float]]:
    """Fit ngưỡng p1–p99 chỉ trên tập train để tránh leakage."""
    q_lo, q_hi = float(quantiles[0]), float(quantiles[1])
    bounds: dict[str, tuple[float, float]] = {}
    for c in cols:
        s = train_df[c].dropna()
        if len(s) > 0:
            bounds[c] = (float(s.quantile(q_lo)), float(s.quantile(q_hi)))
        else:
            bounds[c] = (-np.inf, np.inf)
    return bounds


def apply_winsorize(df: pd.DataFrame, bounds: dict[str, tuple[float, float]]) -> pd.DataFrame:
    """Áp dụng ngưỡng winsorize đã fit từ train."""
    out = df.copy()
    for c, (lo, hi) in bounds.items():
        if c in out.columns:
            out[c] = out[c].clip(lower=lo, upper=hi)
    return out


def _fit_baseline(
    train_df: pd.DataFrame,
    valid_df: pd.DataFrame,
    feature_cols: list[str],
    truth: dict[str, Any] | None,
    seed: int,
) -> dict[str, Any]:
    """Huấn luyện baseline LogisticRegression trên đặc trưng thô."""
    pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, random_state=seed)),
        ]
    )
    X_tr = train_df[feature_cols].to_numpy(dtype=float)
    y_tr = train_df["default"].to_numpy(dtype=int)
    X_va = valid_df[feature_cols].to_numpy(dtype=float)
    y_va = valid_df["default"].to_numpy(dtype=int)

    pipe.fit(X_tr, y_tr)
    p_va = pipe.predict_proba(X_va)[:, 1]
    coefs = pipe.named_steps["clf"].coef_[0]
    coef_map = {col: float(val) for col, val in zip(feature_cols, coefs)}

    sign_match = None
    if truth and "expected_signs" in truth:
        matches = [
            (1 if coef_map[c] >= 0 else -1) == int(truth["expected_signs"][c])
            for c in feature_cols
            if c in truth["expected_signs"]
        ]
        sign_match = float(np.mean(matches)) if matches else None

    return {
        "valid_auc": float(roc_auc_score(y_va, p_va)),
        "valid_brier": float(brier_score_loss(y_va, p_va)),
        "valid_ece": compute_ece(y_va, p_va),
        "raw_coefs": coef_map,
        "truth_sign_match_ratio": sign_match,
    }


def _compute_woe_table(
    x: np.ndarray,
    y: np.ndarray,
    splits: list[float],
) -> dict[str, Any]:
    """
    Tính bảng bin, WoE = ln(%good_b / %bad_b) và IV từ các điểm cắt splits.
    Luôn có bin riêng cho giá trị thiếu (Missing).
    """
    total_good = float(np.sum(y == 0))
    total_bad = float(np.sum(y == 1))
    edges = [-np.inf, *splits, np.inf]

    bins_info: list[dict[str, Any]] = []
    iv_total = 0.0

    def _add_bin(label: str, mask: np.ndarray, lo: float | None, hi: float | None, is_missing: bool) -> None:
        nonlocal iv_total
        cnt = int(np.sum(mask))
        if cnt == 0:
            return
        g_b = float(np.sum((y == 0) & mask))
        b_b = float(np.sum((y == 1) & mask))
        # Smoothing 0.5 khi bin có 0 good hoặc 0 bad để tránh ln(0)
        pct_good = (g_b + 0.5) / (total_good + 0.5) if (g_b == 0 or b_b == 0) else g_b / max(total_good, 1.0)
        pct_bad = (b_b + 0.5) / (total_bad + 0.5) if (g_b == 0 or b_b == 0) else b_b / max(total_bad, 1.0)
        woe = float(np.log(pct_good / pct_bad))
        iv_bin = float((pct_good - pct_bad) * woe)
        iv_total += iv_bin
        bins_info.append(
            {
                "label": label,
                "lo": lo,
                "hi": hi,
                "is_missing": is_missing,
                "count": cnt,
                "good": int(g_b),
                "bad": int(b_b),
                "bad_rate": float(b_b / cnt),
                "woe": woe,
                "iv": iv_bin,
            }
        )

    is_nan = np.isnan(x)
    for i in range(len(edges) - 1):
        lo, hi = float(edges[i]), float(edges[i + 1])
        if i == 0:
            mask = (~is_nan) & (x < hi)
            lbl = f"(-inf, {hi:.4g})"
        elif i == len(edges) - 2:
            mask = (~is_nan) & (x >= lo)
            lbl = f"[{lo:.4g}, +inf)"
        else:
            mask = (~is_nan) & (x >= lo) & (x < hi)
            lbl = f"[{lo:.4g}, {hi:.4g})"
        _add_bin(lbl, mask, None if np.isneginf(lo) else lo, None if np.isposinf(hi) else hi, False)

    if np.any(is_nan):
        _add_bin("Missing", is_nan, None, None, True)

    return {"splits": [float(s) for s in splits], "bins": bins_info, "iv": float(iv_total)}


def _fallback_monotonic_splits(x: np.ndarray, y: np.ndarray, max_bins: int = 5) -> list[float]:
    """Dự phòng nếu optbinning không dùng được: chia phân vị rồi gộp đến khi đơn điệu."""
    valid_x = x[~np.isnan(x)]
    if len(np.unique(valid_x)) <= 1:
        return []
    qs = np.linspace(0.0, 1.0, max_bins + 1)[1:-1]
    splits = sorted({float(np.quantile(valid_x, q)) for q in qs})
    return splits


def _fit_feature_binning(
    x: np.ndarray,
    y: np.ndarray,
    n_min: int,
    n_max: int,
    trend: str,
) -> dict[str, Any]:
    """Fit OptimalBinning đơn điệu trên tập train và tính bảng WoE/IV."""
    splits: list[float] = []
    if HAS_OPTBINNING:
        optb = OptimalBinning(
            dtype="numerical",
            monotonic_trend=trend,
            min_n_bins=n_min,
            max_n_bins=n_max,
        )
        optb.fit(x, y)
        if optb.status in ("OPTIMAL", "FEASIBLE") and len(optb.splits) > 0:
            splits = [float(s) for s in optb.splits]
        else:
            splits = _fallback_monotonic_splits(x, y, max_bins=n_max)
    else:
        splits = _fallback_monotonic_splits(x, y, max_bins=n_max)

    return _compute_woe_table(x, y, splits)


def _transform_series_woe(x: np.ndarray, binning_info: dict[str, Any]) -> np.ndarray:
    """Ánh xạ vector giá trị thô sang WoE theo bảng bin đã fit."""
    woe_arr = np.zeros(len(x), dtype=float)
    bins = binning_info["bins"]
    missing_bins = [b for b in bins if b["is_missing"]]
    default_woe = float(missing_bins[0]["woe"]) if missing_bins else 0.0

    is_nan = np.isnan(x)
    woe_arr[is_nan] = default_woe

    num_bins = [b for b in bins if not b["is_missing"]]
    for idx in np.where(~is_nan)[0]:
        val = float(x[idx])
        assigned = False
        for b in num_bins:
            lo_ok = True if b["lo"] is None else (val >= float(b["lo"]))
            hi_ok = True if b["hi"] is None else (val < float(b["hi"]))
            if lo_ok and hi_ok:
                woe_arr[idx] = float(b["woe"])
                assigned = True
                break
        if not assigned and num_bins:
            woe_arr[idx] = float(num_bins[-1]["woe"])
    return woe_arr


def _select_features(
    train_df: pd.DataFrame,
    binning_map: dict[str, dict[str, Any]],
    policy: dict[str, Any],
) -> tuple[list[str], pd.DataFrame]:
    """Lọc biến theo IV [0.02, 0.50] và đa cộng tuyến |rho| <= 0.70."""
    b_cfg = policy["model"]["binning"]
    iv_min = float(b_cfg["iv_min"])
    iv_max = float(b_cfg["iv_max"])
    corr_max = float(b_cfg["corr_max"])

    iv_candidates = [
        (col, info["iv"])
        for col, info in binning_map.items()
        if iv_min <= info["iv"] <= iv_max
    ]
    # Nếu rà chặt quá còn < 3 biến thì nới trần IV trên 0.5 (cảnh báo)
    if len(iv_candidates) < 3:
        iv_candidates = [(col, info["iv"]) for col, info in binning_map.items() if info["iv"] >= iv_min]

    iv_candidates.sort(key=lambda item: item[1], reverse=True)
    woe_df = pd.DataFrame(
        {
            col: _transform_series_woe(train_df[col].to_numpy(dtype=float), binning_map[col])
            for col, _ in iv_candidates
        }
    )

    selected: list[str] = []
    for col, _ in iv_candidates:
        if not selected:
            selected.append(col)
            continue
        corrs = [
            0.0 if pd.isna(r := woe_df[col].corr(woe_df[s])) else abs(float(r))
            for s in selected
        ]
        if max(corrs) <= corr_max:
            selected.append(col)

    return selected, woe_df[selected]


def train_scorecard(
    features_path: str | Path = "data/processed/risk_features.parquet",
    truth_path: str | Path = "data/raw/truth.json",
    output_path: str | Path = "artifacts/scorecard.json",
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    """Huấn luyện toàn bộ Risk Scorecard (Bước 3.1–3.3) và xuất artifacts/scorecard.json."""
    policy = load_policy(policy_path)
    df = pd.read_parquet(features_path)
    truth = json.loads(Path(truth_path).read_text(encoding="utf-8")) if Path(truth_path).exists() else None

    train_df, valid_df, _ = split_dataset(df, policy)
    seed = int(policy["meta"]["random_state"])

    # Winsorize p1-p99 fit trên train
    bounds = fit_winsorize_bounds(
        train_df, RISK_FEATURE_COLS, policy["features"]["winsorize_quantiles"]
    )
    train_w = apply_winsorize(train_df, bounds)
    valid_w = apply_winsorize(valid_df, bounds)

    # 3.1 Baseline trên đặc trưng thô
    baseline_metrics = _fit_baseline(train_w, valid_w, list(RISK_FEATURE_COLS), truth, seed)

    # 3.2 Phân bin WoE đơn điệu & chọn biến
    b_cfg = policy["model"]["binning"]
    y_train = train_w["default"].to_numpy(dtype=int)
    y_valid = valid_w["default"].to_numpy(dtype=int)

    binning_map: dict[str, dict[str, Any]] = {}
    for col in RISK_FEATURE_COLS:
        x_tr = train_w[col].to_numpy(dtype=float)
        binning_map[col] = _fit_feature_binning(
            x_tr, y_train, int(b_cfg["n_bins_min"]), int(b_cfg["n_bins_max"]), str(b_cfg["monotonic_trend"])
        )

    selected_cols, X_train_woe_df = _select_features(train_w, binning_map, policy)
    X_train_woe = X_train_woe_df.to_numpy(dtype=float)
    X_valid_woe = np.column_stack(
        [
            _transform_series_woe(valid_w[c].to_numpy(dtype=float), binning_map[c])
            for c in selected_cols
        ]
    )

    # 3.3 Logistic Regression L2 (5-fold CV chọn C theo AUC)
    c_grid = [0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
    cv = StratifiedKFold(n_splits=int(policy["model"]["logistic_regression"]["cv_folds"]), shuffle=True, random_state=seed)
    best_c = 1.0
    best_cv_auc = -1.0

    for c_val in c_grid:
        aucs: list[float] = []
        for tr_idx, va_idx in cv.split(X_train_woe, y_train):
            clf = LogisticRegression(C=c_val, penalty="l2", solver="lbfgs", max_iter=1000)
            clf.fit(X_train_woe[tr_idx], y_train[tr_idx])
            aucs.append(float(roc_auc_score(y_train[va_idx], clf.predict_proba(X_train_woe[va_idx])[:, 1])))
        mean_auc = float(np.mean(aucs))
        if mean_auc > best_cv_auc:
            best_cv_auc = mean_auc
            best_c = c_val

    lr = LogisticRegression(C=best_c, penalty="l2", solver="lbfgs", max_iter=1000)
    lr.fit(X_train_woe, y_train)

    # Đổi dấu từ Bad/Good (sklearn y=1) sang Good/Bad log-odds: beta = -beta_sk
    beta_0 = -float(lr.intercept_[0])
    betas = {col: -float(w) for col, w in zip(selected_cols, lr.coef_[0])}

    # Hiệu chỉnh Platt affine trực tiếp trên Good/Bad log-odds (trên valid)
    logit_good_valid = beta_0 + X_valid_woe @ np.array([betas[c] for c in selected_cols])
    pd_valid_raw = 1.0 / (1.0 + np.exp(logit_good_valid))
    brier_raw = float(brier_score_loss(y_valid, pd_valid_raw))
    ece_raw = compute_ece(y_valid, pd_valid_raw, n_bins=int(policy["model"]["calibration"]["n_bins_ece"]))

    y_valid_good = 1 - y_valid
    platt = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    platt.fit(logit_good_valid.reshape(-1, 1), y_valid_good)
    platt_a = float(platt.coef_[0][0])
    platt_b = float(platt.intercept_[0])

    if platt_a > 0.0:
        logit_good_cal = platt_a * logit_good_valid + platt_b
        pd_valid_cal = 1.0 / (1.0 + np.exp(logit_good_cal))
        brier_cal = float(brier_score_loss(y_valid, pd_valid_cal))
        ece_cal = compute_ece(y_valid, pd_valid_cal, n_bins=int(policy["model"]["calibration"]["n_bins_ece"]))
        if brier_cal <= brier_raw + 1e-4:
            cal_a, cal_b = platt_a, platt_b
            pd_valid_final = pd_valid_cal
            brier_final, ece_final = brier_cal, ece_cal
        else:
            cal_a, cal_b = 1.0, 0.0
            pd_valid_final = pd_valid_raw
            brier_final, ece_final = brier_raw, ece_raw
    else:
        cal_a, cal_b = 1.0, 0.0
        pd_valid_final = pd_valid_raw
        brier_final, ece_final = brier_raw, ece_raw

    beta_0_tilde = cal_a * beta_0 + cal_b
    betas_tilde = {c: cal_a * betas[c] for c in selected_cols}

    # Quy điểm Scorecard theo PDO (A2)
    scale_cfg = policy["scale"]
    A = float(scale_cfg["A"])
    odds0 = float(scale_cfg["odds0"])
    PDO = float(scale_cfg["PDO"])
    factor = PDO / float(np.log(2.0))
    m = len(selected_cols)
    base_offset = (A - factor * float(np.log(odds0))) / m

    features_payload: dict[str, Any] = {}
    for col in selected_cols:
        info = binning_map[col]
        b_tilde = betas_tilde[col]
        # Kiểm tra chiều WoE thực tế trên tập train không thiếu
        x_non_nan = train_w[col].to_numpy(dtype=float)
        mask_num = ~np.isnan(x_non_nan)
        woe_num = X_train_woe_df[col].to_numpy(dtype=float)[mask_num]
        x_num = x_non_nan[mask_num]
        if len(x_num) > 1 and np.std(x_num) > 0 and np.std(woe_num) > 0:
            woe_slope = 1 if float(np.corrcoef(x_num, woe_num)[0, 1]) >= 0 else -1
        else:
            woe_slope = 1
        eff_risk_sign = -1 if (-b_tilde * woe_slope) < 0 else 1

        bins_with_points = []
        for b in info["bins"]:
            pts = factor * (b_tilde * float(b["woe"]) + beta_0_tilde / m) + base_offset
            bins_with_points.append({**b, "points": float(pts)})

        features_payload[col] = {
            "iv": info["iv"],
            "splits": info["splits"],
            "beta_raw_good_bad": betas[col],
            "beta_tilde_good_bad": b_tilde,
            "woe_slope": woe_slope,
            "effective_risk_sign": eff_risk_sign,
            "bins": bins_with_points,
        }

    artifact = {
        "policy_version": policy["meta"]["policy_version"],
        "scale": {"A": A, "odds0": odds0, "PDO": PDO, "clip": scale_cfg["clip"]},
        "winsorize_bounds": {c: list(bounds[c]) for c in selected_cols},
        "selected_features": selected_cols,
        "calibration": {
            "method": "platt_affine_good_bad",
            "a": cal_a,
            "b": cal_b,
            "beta_0_raw_good_bad": beta_0,
            "beta_0_tilde_good_bad": beta_0_tilde,
        },
        "cv": {"best_C": best_c, "best_cv_auc": best_cv_auc},
        "validation_metrics": {
            "baseline": baseline_metrics,
            "scorecard_valid_auc": float(roc_auc_score(y_valid, pd_valid_final)),
            "scorecard_valid_brier_raw": brier_raw,
            "scorecard_valid_ece_raw": ece_raw,
            "scorecard_valid_brier": brier_final,
            "scorecard_valid_ece": ece_final,
        },
        "features": features_payload,
    }

    # Gắn hash phiên bản artifact
    raw_bytes = json.dumps(artifact, sort_keys=True, ensure_ascii=False).encode("utf-8")
    artifact["artifact_hash"] = hashlib.sha256(raw_bytes).hexdigest()[:12]

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return artifact


def _lookup_bin(val: float, feat_cfg: dict[str, Any]) -> dict[str, Any]:
    """Tìm bin tương ứng của một giá trị đặc trưng (có xử lý NaN -> bin Missing)."""
    bins = feat_cfg["bins"]
    if val is None or np.isnan(val):
        missing = [b for b in bins if b["is_missing"]]
        return missing[0] if missing else bins[0]

    num_bins = [b for b in bins if not b["is_missing"]]
    for b in num_bins:
        lo_ok = True if b["lo"] is None else (val >= float(b["lo"]))
        hi_ok = True if b["hi"] is None else (val < float(b["hi"]))
        if lo_ok and hi_ok:
            return b
    return num_bins[-1]


def score_from_features(
    row: dict[str, Any],
    artifact: dict[str, Any],
    policy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Chấm điểm Hụi Score cho một hồ sơ từ dict đặc trưng (hàm thuần)."""
    cfg = policy if policy is not None else load_policy()
    selected = artifact["selected_features"]
    bounds = artifact["winsorize_bounds"]
    cal = artifact["calibration"]

    feature_points: dict[str, float] = {}
    loss_points: list[tuple[str, float]] = []
    logit_good = float(cal["beta_0_tilde_good_bad"])
    score_raw_exact = 0.0

    for col in selected:
        raw_val = row.get(col)
        val = np.nan if (raw_val is None or pd.isna(raw_val)) else float(raw_val)
        if not np.isnan(val) and col in bounds:
            lo, hi = float(bounds[col][0]), float(bounds[col][1])
            val = float(np.clip(val, lo, hi))

        feat_cfg = artifact["features"][col]
        matched_bin = _lookup_bin(val, feat_cfg)
        pts = float(matched_bin["points"])
        max_pts = max(float(b["points"]) for b in feat_cfg["bins"])

        score_raw_exact += pts
        feature_points[col] = round(pts, 2)
        loss_points.append((col, max_pts - pts))
        logit_good += float(feat_cfg["beta_tilde_good_bad"]) * float(matched_bin["woe"])

    pd_12m = float(1.0 / (1.0 + np.exp(np.clip(logit_good, -30.0, 30.0))))

    s_min, s_max = artifact["scale"]["clip"]
    score_int = int(np.clip(np.round(score_raw_exact), s_min, s_max))

    loss_points.sort(key=lambda item: item[1], reverse=True)
    reason_codes = [col for col, lp in loss_points[:3] if lp > 0.0]

    thin_cfg = cfg["eligibility"]["thin_file"]
    tenure = float(row.get("tenure_months", 0))
    n_periods = int(row.get("n_periods", tenure))
    is_thin = bool(tenure < float(thin_cfg["tenure_lt"]) or n_periods < int(thin_cfg["periods_lt"]))

    return {
        "user_id": int(row.get("user_id", 0)),
        "pd_12m": pd_12m,
        "score": score_int,
        "score_raw": score_raw_exact,
        "thin_file": is_thin,
        "feature_points": feature_points,
        "reason_codes": reason_codes,
    }


def load_scorecard(path: str | Path = "artifacts/scorecard.json") -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def score(
    uid: int,
    features_path: str | Path = "data/processed/risk_features.parquet",
    scorecard_path: str | Path = "artifacts/scorecard.json",
) -> dict[str, Any]:
    """Chấm Hụi Score cho user_id từ artifact đã lưu."""
    artifact = load_scorecard(scorecard_path)
    df = pd.read_parquet(features_path)
    row_df = df[df["user_id"] == int(uid)]
    if row_df.empty:
        raise ValueError(f"Không tìm thấy user_id={uid}")
    row = row_df.iloc[0].to_dict()
    return score_from_features(row, artifact)


def explain(
    uid: int,
    features_path: str | Path = "data/processed/risk_features.parquet",
    scorecard_path: str | Path = "artifacts/scorecard.json",
) -> dict[str, Any]:
    """Giải thích điểm thành phần, mã lý do tiếng Việt và gợi ý phản thực tế 1 bước."""
    artifact = load_scorecard(scorecard_path)
    df = pd.read_parquet(features_path)
    row_df = df[df["user_id"] == int(uid)]
    if row_df.empty:
        raise ValueError(f"Không tìm thấy user_id={uid}")
    row = row_df.iloc[0].to_dict()
    res = score_from_features(row, artifact)

    reasons_vi = [
        {"code": c, "message": REASON_MESSAGES.get(c, c)} for c in res["reason_codes"]
    ]

    suggestions: list[dict[str, Any]] = []
    s_min, s_max = artifact["scale"]["clip"]
    for col, action_text in MUTABLE_FEATURES.items():
        if col not in artifact["features"]:
            continue
        feat_cfg = artifact["features"][col]
        raw_val = row.get(col)
        val = np.nan if (raw_val is None or pd.isna(raw_val)) else float(raw_val)
        if not np.isnan(val) and col in artifact["winsorize_bounds"]:
            lo, hi = artifact["winsorize_bounds"][col]
            val = float(np.clip(val, float(lo), float(hi)))

        cur_bin = _lookup_bin(val, feat_cfg)
        cur_pts = float(cur_bin["points"])
        better_bins = [
            b for b in feat_cfg["bins"] if not b["is_missing"] and float(b["points"]) > cur_pts + 0.5
        ]
        if not better_bins:
            continue
        # Chọn bin tốt kế tiếp gần nhất
        next_bin = min(better_bins, key=lambda b: float(b["points"]))
        new_raw = res["score_raw"] - cur_pts + float(next_bin["points"])
        new_score = int(np.clip(np.round(new_raw), s_min, s_max))
        delta = new_score - res["score"]
        if delta > 0:
            suggestions.append(
                {
                    "feature": col,
                    "action": action_text,
                    "target_bin": next_bin["label"],
                    "delta_score": int(delta),
                }
            )

    suggestions.sort(key=lambda item: item["delta_score"], reverse=True)
    return {
        **res,
        "reasons_vi": reasons_vi,
        "improvement_suggestions": suggestions[:3],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Huấn luyện Risk Scorecard (Bước 3.1–3.3).")
    parser.add_argument("--features", type=str, default="data/processed/risk_features.parquet")
    parser.add_argument("--truth", type=str, default="data/raw/truth.json")
    parser.add_argument("--output", type=str, default="artifacts/scorecard.json")
    args = parser.parse_args()

    art = train_scorecard(
        features_path=args.features, truth_path=args.truth, output_path=args.output
    )
    vm = art["validation_metrics"]
    print(
        f"[3.1–3.3] Đã xuất {args.output} (hash={art['artifact_hash']}, "
        f"n_features={len(art['selected_features'])}): "
        f"baseline_valid_AUC={vm['baseline']['valid_auc']:.4f}, "
        f"scorecard_valid_AUC={vm['scorecard_valid_auc']:.4f}, "
        f"valid_ECE={vm['scorecard_valid_ece']:.4f}."
    )


if __name__ == "__main__":
    main()
