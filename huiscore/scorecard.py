"""Thuật toán A — Hụi Score (Bước 3.1–3.3, 3.6 rút gọn cho MVP). Mô hình toán §3.

    python -m huiscore.scorecard      → artifacts/scorecard.json, artifacts/user_scores.parquet,
                                        reports/risk_report.md, reports/figures/risk_*.svg

Quy trình: chia 60/20/20 phân tầng (seed 42) → winsorize p1–p99 fit trên train → chia bin theo phân vị (≤ 5 bin) +
bin "thiếu" riêng → gộp bin kề nhau tới khi WoE đơn điệu đúng hướng nghiệp vụ → WoE (Good/Bad, làm trơn 0,5)
→ Logistic Regression (y = 1 là vỡ hụi; bỏ đặc trưng có hệ số sai dấu rồi fit lại) → hiệu chỉnh Platt trên valid
(a > 0 nên giữ tính cộng của scorecard) → thang điểm A = 60, odds0 = 20, PDO = 10 (huiscore.threshold.score_from_pd).

Điểm từng bin: points_jk = −(PDO/ln2)·a·β_j·WoE_jk; điểm nền chia đều cho các đặc trưng để tổng điểm thành phần = điểm.
Cắt cho MVP (ghi ở docs/EXTENSIONS.md): hiệu chỉnh B0 + backtest tổn thất (3.5), kiểm định độc lập đầy đủ (3.7).
"""

from __future__ import annotations

import datetime
import json
import math
import platform
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split

from huiscore import charts
from huiscore import threshold as TH
from huiscore.config import load_policy
from huiscore.features import EXPECTED_RISK_DIRECTION, FEATURES

ROOT = Path(__file__).resolve().parent.parent
SEED = 42
MAX_BINS = 5
SMOOTH = 0.5


# ---------------- chia bin + WoE ----------------
def _woe_table(x: pd.Series, y: pd.Series, edges: list[float]) -> pd.DataFrame:
    b = pd.cut(x, edges, right=False, labels=False)
    df = pd.DataFrame({"bin": b, "y": y.to_numpy()})
    rows = []
    G, B = int((y == 0).sum()), int((y == 1).sum())
    n_bins = len(edges) - 1 + 1
    for k in list(range(len(edges) - 1)) + ["missing"]:
        sel = df["bin"].isna() if k == "missing" else df["bin"] == k
        g, bad = int(((df["y"] == 0) & sel).sum()), int(((df["y"] == 1) & sel).sum())
        rows.append({"bin": k, "n": g + bad, "good": g, "bad": bad})
    t = pd.DataFrame(rows)
    t["woe"] = np.log(((t["good"] + SMOOTH) / (G + SMOOTH * n_bins)) / ((t["bad"] + SMOOTH) / (B + SMOOTH * n_bins)))
    t["iv"] = ((t["good"] / G) - (t["bad"] / B)) * t["woe"]
    return t


def fit_bins(x: pd.Series, y: pd.Series, direction: int) -> dict:
    """Biên bin theo phân vị trên train, gộp tới khi WoE đơn điệu (risk tăng theo x ⇒ WoE giảm theo x)."""
    q = np.unique(np.nanquantile(x.dropna(), np.linspace(0, 1, MAX_BINS + 1)[1:-1]))
    edges = [-np.inf, *q.tolist(), np.inf]
    while True:
        t = _woe_table(x, y, edges)
        w = t.loc[t["bin"] != "missing", "woe"].to_numpy(float)
        d = np.diff(w) * (-direction)            # phải ≥ 0
        if len(w) <= 2 or (d >= 0).all():
            break
        i = int(np.argmin(d))                    # cặp vi phạm mạnh nhất → gộp bin i và i+1
        edges.pop(i + 1)
    t = _woe_table(x, y, edges)
    if t.loc[t["bin"] == "missing", "n"].iloc[0] == 0:
        t.loc[t["bin"] == "missing", "woe"] = 0.0   # chưa gặp thiếu ở train → trung tính
    return {"edges": edges, "table": t}


def woe_transform(x: pd.Series, spec: dict) -> np.ndarray:
    b = pd.cut(x, spec["edges"], right=False, labels=False)
    w = spec["table"].set_index("bin")["woe"]
    return np.where(b.isna(), w.loc["missing"], w.reindex(range(len(spec["edges"]) - 1)).to_numpy()[b.fillna(0).astype(int)])


# ---------------- huấn luyện ----------------
def train(P: dict[str, Any], risk: Optional[pd.DataFrame] = None) -> dict:
    if risk is None:
        risk = pd.read_parquet(ROOT / "data" / "processed" / "risk_features.parquet")
    sp = P["preprocess"]["split"]
    idx_tr, idx_tmp = train_test_split(risk.index, train_size=sp["train"], stratify=risk["default"], random_state=SEED)
    rel = sp["valid"] / (sp["valid"] + sp["test"])
    idx_va, idx_te = train_test_split(idx_tmp, train_size=rel, stratify=risk.loc[idx_tmp, "default"], random_state=SEED)
    tr, va, te = risk.loc[idx_tr], risk.loc[idx_va], risk.loc[idx_te]

    lo_p, hi_p = P["preprocess"]["winsorize_pct"]
    clip = {f: (float(tr[f].quantile(lo_p / 100)), float(tr[f].quantile(hi_p / 100))) for f in FEATURES}

    def prep(df):
        return pd.DataFrame({f: df[f].clip(*clip[f]) for f in FEATURES}, index=df.index)

    Xtr = prep(tr)
    specs = {f: fit_bins(Xtr[f], tr["default"], EXPECTED_RISK_DIRECTION[f]) for f in FEATURES}

    def W(df, feats):
        X = prep(df)
        return np.column_stack([woe_transform(X[f], specs[f]) for f in feats])

    feats = [f for f in FEATURES if specs[f]["table"]["iv"].sum() >= P["preprocess"]["iv_range"][0]]
    dropped = {f: "IV < 0,02" for f in FEATURES if f not in feats}
    while True:
        lr = LogisticRegression(C=1.0, max_iter=2000).fit(W(tr, feats), tr["default"])
        wrong = [f for f, b in zip(feats, lr.coef_[0]) if b > 0]   # WoE Good/Bad ⇒ β phải âm
        if not wrong:
            break
        worst = max(wrong, key=lambda f: lr.coef_[0][feats.index(f)])
        dropped[worst] = "hệ số sai dấu (đa cộng tuyến)"
        feats.remove(worst)
    beta0, beta = float(lr.intercept_[0]), dict(zip(feats, lr.coef_[0].astype(float)))

    def logit_raw(df):
        return beta0 + W(df, feats) @ np.array([beta[f] for f in feats])

    platt = LogisticRegression(C=1e6, max_iter=2000).fit(logit_raw(va).reshape(-1, 1), va["default"])
    a, b = float(platt.coef_[0][0]), float(platt.intercept_[0])
    assert a > 0, "Platt a ≤ 0: không giữ được tính cộng của scorecard"

    factor = P["scale"]["PDO"] / math.log(2)
    base = P["scale"]["A"] + factor * (-(a * beta0 + b) - math.log(P["scale"]["odds0"]))
    card = {"version": "1.0", "trained_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "machine": platform.node(), "seed": SEED, "policy_version": P["version"],
            "features": feats, "dropped": dropped, "clip": {f: clip[f] for f in feats},
            "beta0": beta0, "beta": beta, "platt": {"a": a, "b": b}, "base_points": base, "factor": factor,
            "bins": {}}
    for f in feats:
        t = specs[f]["table"]
        pts = -factor * a * beta[f] * t["woe"].to_numpy(float)
        card["bins"][f] = {"edges": [None if not np.isfinite(e) else float(e) for e in specs[f]["edges"]],
                           "woe": t["woe"].round(6).tolist(), "points": pts.round(6).tolist(),
                           "n": t["n"].astype(int).tolist(),
                           "bad_rate": [round(bd / n, 4) if n else None for bd, n in zip(t["bad"], t["n"])],
                           "iv": float(t["iv"].sum())}
    return {"card": card, "splits": {"train": tr, "valid": va, "test": te}}


# ---------------- áp scorecard ----------------
def _bin_index(v: Optional[float], edges: list) -> int:
    """Chỉ số bin (cuối cùng = 'thiếu')."""
    n = len(edges) - 1
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return n
    for k in range(n):
        lo = -math.inf if edges[k] is None else edges[k]
        hi = math.inf if edges[k + 1] is None else edges[k + 1]
        if lo <= v < hi:
            return k
    return n - 1


def score_row(row: dict, card: dict, P: dict[str, Any]) -> dict:
    """Điểm cho một hồ sơ: points từng đặc trưng (gồm phần điểm nền chia đều), score_raw, pd, score."""
    share = card["base_points"] / len(card["features"])
    parts = {}
    for f in card["features"]:
        v = row.get(f)
        if v is not None and not (isinstance(v, float) and math.isnan(v)):
            lo, hi = card["clip"][f]
            v = min(max(float(v), lo), hi)
        parts[f] = share + card["bins"][f]["points"][_bin_index(v, card["bins"][f]["edges"])]
    raw = sum(parts.values())
    pd_ = 1 / (1 + P["scale"]["odds0"] * math.exp((raw - P["scale"]["A"]) / card["factor"]))
    return {"points": parts, "score_raw": raw, "pd_12m": pd_, "score": TH.score_int(raw, P)}


def self_report_features(me: dict, P: dict[str, Any]) -> dict:
    """Bước 3.6: ánh xạ form tự khai của /check sang đặc trưng scorecard (policy.yaml › check.self_report)."""
    sr, pre = P["check"]["self_report"], P["preprocess"]
    n = sr["assumed_periods"]
    a, b = pre["on_time_beta"]["alpha"], pre["on_time_beta"]["beta"]
    late = min(int(me["n_late_or_missed_bills_12m"]), n)
    inc = float(me["income_month"])
    return {
        "on_time_rate_s": (n - late + a) / (n + a + b),
        "max_days_late_12m": sr["days_late_levels"][me["worst_late_level"]],
        "n_missed_12m": int(me["n_missed_bills_12m"]),
        "log_inflow": math.log(inc + 1) if inc > 0 else None,
        "inflow_cv": sr["inflow_cv_levels"][me["income_stability"]],
        "burden_ratio": min((me["debt_payment_month"] + me["other_hui_month"]) / (inc + pre["eps_vnd"]), pre["burden_ratio_cap"]) if inc > 0 else None,
        "buffer_months": None,                 # form không hỏi số dư → bin "thiếu"
        "tenure_months": int(me["wallet_months"]),
    }


# ---------------- đánh giá + báo cáo ----------------
def _ece(y, p, bins=10):
    q = pd.qcut(p, bins, labels=False, duplicates="drop")
    d = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q").agg(y=("y", "mean"), p=("p", "mean"), n=("y", "size"))
    return float((d["n"] * (d["y"] - d["p"]).abs()).sum() / d["n"].sum()), d


def evaluate(card: dict, splits: dict, P: dict[str, Any]) -> dict:
    res = {}
    for name, df in splits.items():
        sc = [score_row(r, card, P) for r in df[FEATURES].to_dict(orient="records")]
        p = np.array([s["pd_12m"] for s in sc])
        y = df["default"].to_numpy()
        auc = roc_auc_score(y, p)
        fpr_tpr = pd.DataFrame({"p": p, "y": y}).sort_values("p")
        cb = np.cumsum(fpr_tpr["y"]) / y.sum()
        cg = np.cumsum(1 - fpr_tpr["y"]) / (len(y) - y.sum())
        ece, cal = _ece(y, p)
        res[name] = {"n": int(len(y)), "default_rate": float(y.mean()), "auc": float(auc), "gini": float(2 * auc - 1),
                     "ks": float(np.max(np.abs(cb - cg))), "brier": float(brier_score_loss(y, p)), "ece": ece,
                     "scores": np.array([s["score"] for s in sc]), "y": y, "cal": cal}
    return res


def main() -> None:
    P = load_policy()
    out = train(P)
    card, splits = out["card"], out["splits"]
    ev = evaluate(card, splits, P)
    truth = json.loads((ROOT / "data" / "raw" / "truth.json").read_text(encoding="utf-8"))

    (ROOT / "artifacts").mkdir(exist_ok=True)
    (ROOT / "artifacts" / "scorecard.json").write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
    risk = pd.read_parquet(ROOT / "data" / "processed" / "risk_features.parquet")
    rows = [score_row(r, card, P) for r in risk[FEATURES].to_dict(orient="records")]
    split_of = {i: n for n, df in splits.items() for i in df.index}
    us = pd.DataFrame({"user_id": risk["user_id"], "score": [r["score"] for r in rows],
                       "pd_12m": [r["pd_12m"] for r in rows], "split": [split_of[i] for i in risk.index]})
    us.to_parquet(ROOT / "artifacts" / "user_scores.parquet", index=False)

    te = ev["test"]
    bands = [0, 40, 50, 60, 70, 80, 101]
    lab = ["<40", "40–49", "50–59", "60–69", "70–79", "≥80"]
    bt = pd.DataFrame({"s": te["scores"], "y": te["y"]}).assign(b=lambda d: pd.cut(d["s"], bands, right=False, labels=lab))
    band = bt.groupby("b", observed=False).agg(n=("y", "size"), rate=("y", "mean")).reindex(lab)
    mono = bool(np.all(np.diff(band["rate"].dropna().to_numpy()) <= 0))

    fig = ROOT / "reports" / "figures"
    fig.mkdir(parents=True, exist_ok=True)
    charts.bar_chart(fig / "risk_1_default_by_score_band.svg", lab, [0 if np.isnan(v) else float(v) for v in band["rate"]],
                     "Tỷ lệ vỡ hụi thực tế theo dải Hụi Score (tập test)", f"{te['n']} người chưa dùng khi huấn luyện; điểm cao → vỡ hụi thấp",
                     "Tỷ lệ vỡ hụi", "Dải điểm", fmt=lambda v: f"{v * 100:.1f}%".replace(".", ","))
    cal = te["cal"]
    charts.bar_chart(fig / "risk_2_calibration.svg", [f"{p * 100:.1f}%".replace(".", ",") for p in cal["p"]], list(cal["y"].astype(float)),
                     "Hiệu chỉnh: tỷ lệ vỡ hụi thực tế theo nhóm PD dự báo (tập test)",
                     f"10 nhóm theo PD dự báo (nhãn trục x); ECE = {te['ece']:.4f}", "Tỷ lệ thực tế", "PD dự báo trung bình",
                     fmt=lambda v: f"{v * 100:.1f}%".replace(".", ","))
    cs, ns = [100_000, 200_000, 500_000, 1_000_000, 2_000_000, 5_000_000], [6, 10, 12, 15, 20, 24]

    def f2(x):
        return f"{x:.3f}".replace(".", ",")

    now = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    md = [
        "# Báo cáo mô hình rủi ro — Hụi Score (Thuật toán A)", "",
        f"- **Sinh lúc:** {now}, chạy thật trên máy {platform.node()} (Python {platform.python_version()}).",
        f"- **Dữ liệu:** 5.000 người mô phỏng (seed {truth['seed']}); nhãn L8 từ tháng 13–24; đặc trưng từ tháng 1–12.",
        f"- **Chia tập:** train {ev['train']['n']} / valid {ev['valid']['n']} / test {ev['test']['n']}, phân tầng, seed {SEED}.",
        "- **Mô hình:** WoE (bin đơn điệu) + Logistic Regression + hiệu chỉnh Platt; thang A = 60, odds0 = 20, PDO = 10.",
        "- Kết quả trên **dữ liệu mô phỏng có kiểm soát**; pipeline sẵn sàng cho dữ liệu thật.", "",
        "## 1. Chỉ số", "",
        "| Tập | n | Tỷ lệ vỡ hụi | AUC | Gini | KS | Brier | ECE |", "|---|---|---|---|---|---|---|---|",
        *[f"| {k} | {v['n']} | {v['default_rate'] * 100:.1f}% | {f2(v['auc'])} | {f2(v['gini'])} | {f2(v['ks'])} | {v['brier']:.4f} | {v['ece']:.4f} |"
          for k, v in ev.items()],
        "", f"Trần AUC của bộ sinh (dùng xác suất thật, không mô hình nào vượt được): **{f2(truth['realized']['auc_ceiling'])}**. "
            f"Mô hình đạt **{ev['test']['auc'] / truth['realized']['auc_ceiling'] * 100:.0f}%** trần trên tập test.", "",
        "## 2. Tỷ lệ vỡ hụi theo dải điểm (test)", "",
        "| Dải | n | Tỷ lệ vỡ hụi |", "|---|---|---|",
        *[f"| {i} | {int(r.n)} | {'—' if np.isnan(r.rate) else f'{r.rate * 100:.1f}%'} |" for i, r in band.iterrows()],
        "", f"Giảm đơn điệu theo điểm: **{'có' if mono else 'KHÔNG'}**.", "",
        "![](figures/risk_1_default_by_score_band.svg)", "", "![](figures/risk_2_calibration.svg)", "",
        "## 3. Đặc trưng trong scorecard", "",
        "| Đặc trưng | IV | β (LR) | Hướng dự kiến | Dấu γ thật của bộ sinh |", "|---|---|---|---|---|",
        *[f"| `{f}` | {f2(card['bins'][f]['iv'])} | {card['beta'][f]:+.3f} | {'+' if EXPECTED_RISK_DIRECTION[f] > 0 else '−'} | "
          f"{'+' if truth['gamma'][f] > 0 else '−'} |" for f in card["features"]],
        "", "Đặc trưng bị loại: " + (", ".join(f"`{k}` ({v})" for k, v in card["dropped"].items()) or "không có") + ".",
        f"Platt: a = {card['platt']['a']:.3f} (> 0), b = {card['platt']['b']:+.3f}.", "",
        "## 4. Điểm tối thiểu của dây $T_g$ (kỳ 1) theo mức góp × số kỳ (kỳ 1 tháng)", "",
        "| c \\ N | " + " | ".join(str(n) for n in ns) + " |", "|---" * (len(ns) + 1) + "|",
        *[f"| {c // 1000:,}k | ".replace(",", ".") + " | ".join(
            (str(TH.threshold(c, n, 1.0, 1, P)) if TH.can_list(c, n, 1.0, P) else f"{TH.threshold(c, n, 1.0, 1, P)}*") for n in ns) + " |"
          for c in cs],
        "", "`*` = không niêm yết được (L7: T_raw > 90). Tham số B0 = 300.000 đ, LGD = 0,6, PD_cap = 0,30 là **tham số giả định**.",
    ]
    (ROOT / "reports" / "risk_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    metrics = {k: {m: v[m] for m in ("n", "default_rate", "auc", "gini", "ks", "brier", "ece")} for k, v in ev.items()}
    metrics |= {"auc_ceiling": truth["realized"]["auc_ceiling"], "band_monotone": mono,
                "bands": [{"band": i, "n": int(r["n"]), "rate": None if np.isnan(r["rate"]) else float(r["rate"])} for i, r in band.iterrows()],
                "generated_at": now, "machine": platform.node()}
    (ROOT / "artifacts" / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: {m: round(v[m], 4) for m in ("auc", "ks", "brier", "ece")} for k, v in ev.items()} |
                     {"features": card["features"], "dropped": card["dropped"], "band_monotone": mono,
                      "auc_ceiling": truth["realized"]["auc_ceiling"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
