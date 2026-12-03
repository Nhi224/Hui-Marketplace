"""Xuất dữ liệu cho web app tĩnh `web/index.html` → `web/data.js` (Bước 5.5 rút gọn cho MVP).

    python -m huiscore.export_web      (chạy sau python -m huiscore.scorecard)

Gồm: tham số policy cần cho giao diện, scorecard đã huấn luyện, hồ sơ demo và dây (api/fixtures), chỉ số mô hình,
và **bộ ca đối chiếu** do Python tính (ngưỡng, c_max, điểm tự khai, Eligibility). Trang web tự chạy lại các ca này
khi mở và hiển thị "khớp Python x/x" — bảo đảm công thức JS trùng công thức huiscore.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from huiscore import threshold as TH
from huiscore.config import load_policy
from huiscore.eligibility_rules import decide
from huiscore.scorecard import score_row, self_report_features
from models import EligibilityInput, GroupStatus

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    P = load_policy()
    card = json.loads((ROOT / "artifacts" / "scorecard.json").read_text(encoding="utf-8"))
    metrics = json.loads((ROOT / "artifacts" / "metrics.json").read_text(encoding="utf-8"))
    fx = ROOT / "api" / "fixtures"
    personas = json.loads((fx / "users_scores.json").read_text(encoding="utf-8"))
    groups = json.loads((fx / "groups.json").read_text(encoding="utf-8"))
    samples = json.loads((fx / "check_samples.json").read_text(encoding="utf-8"))["samples"]

    rng = random.Random(42)
    th_cases = []
    for _ in range(300):
        c = rng.choice([100_000, 200_000, 300_000, 500_000, 1_000_000, 1_500_000, 2_000_000, 3_000_000, 5_000_000, 10_000_000])
        N, p = rng.randint(2, 36), rng.choice([0.5, 1.0])
        k = rng.randint(1, N)
        d = TH.threshold_detail(c, N, p, k, P)
        th_cases.append({"c": c, "N": N, "p": p, "k": k, "T": d.threshold, "t_raw": d.t_raw, "can_list": TH.can_list(c, N, p, P),
                         "cmax": TH.max_contribution(rng.randint(30, 95), N, p, k if k < N else 1, P)})
    # c_max dùng điểm ngẫu nhiên → lưu kèm điểm để JS tính lại
    rng2 = random.Random(7)
    cmax_cases = []
    for _ in range(100):
        S, N, p = rng2.randint(30, 95), rng2.randint(2, 36), rng2.choice([0.5, 1.0])
        k = rng2.randint(1, N - 1)
        cmax_cases.append({"S": S, "N": N, "p": p, "k": k, "cmax": TH.max_contribution(S, N, p, k, P)})
    for t in th_cases:
        t.pop("cmax")

    sr_cases = []
    for s in samples:
        feats = self_report_features(s["me"], P)
        sr_cases.append({"me": s["me"], "score": score_row(feats, card, P)["score"]})

    el_cases = []
    for u in personas:
        for g in groups:
            inp = EligibilityInput(score=u["score"], group_status=GroupStatus(g["status"]), contribution=g["contribution"],
                                   n_slots=g["n_slots"], period_m=g["period_m"], slot=None, taken_slots=g["taken_slots"],
                                   is_member=u["user_id"] == g["organizer_id"], active_groups=u["active_groups"],
                                   obligations_month=u["obligations_month"],
                                   # trạng thái demo ban đầu: chỉ Lan đang ở dây 107 (500k/tháng) — khớp api/fixtures/ledger
                                   active_hui_monthly=500_000 if u["user_id"] == 1 else 0,
                                   inflow_month_avg=u.get("inflow_month_avg"), tenure_months=u["tenure_months"],
                                   n_payment_periods=u.get("n_payment_periods"))
            r = decide(inp, P)
            el_cases.append({"user_id": u["user_id"], "group_id": g["group_id"], "status": r.status.value,
                             "reasons": [x.value for x in r.reasons], "gap": r.gap, "t_eff": r.t_eff})

    keep = {k: P[k] for k in ("version", "agreement_version", "scale", "threshold", "eligibility", "rules", "check")}
    keep["preprocess"] = {k: P["preprocess"][k] for k in ("on_time_beta", "eps_vnd", "burden_ratio_cap", "buffer_months_cap")}
    keep["recommend"] = {k: P["recommend"][k] for k in ("K", "reasons_per_item", "profile", "safe_sigmoid_scale")}
    data = {"policy": keep, "scorecard": card, "metrics": metrics, "personas": personas, "groups": groups,
            "parity": {"threshold": th_cases, "cmax": cmax_cases, "self_report": sr_cases, "eligibility": el_cases}}
    out = ROOT / "web" / "data.js"
    out.write_text("// Sinh tự động bởi python -m huiscore.export_web — KHÔNG sửa tay.\nwindow.HUI_DATA = "
                   + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"[web] {out} ({out.stat().st_size // 1024} KB): {len(th_cases)} ca ngưỡng, {len(cmax_cases)} ca c_max, "
          f"{len(sr_cases)} ca tự khai {[c['score'] for c in sr_cases]}, {len(el_cases)} ca Eligibility")


if __name__ == "__main__":
    main()
