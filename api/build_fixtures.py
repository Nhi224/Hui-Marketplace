"""Tính lại các cột suy ra của api/fixtures/groups.json từ policy.yaml bằng hợp đồng công thức huiscore.threshold.

Chạy lại mỗi khi policy.yaml hoặc cấu trúc dây (c, N, p, chủ hụi) thay đổi:

    python -m api.build_fixtures

Cột nhập tay: group_id, name, contribution, n_slots, period_m, taken_slots, status, organizer_id, organizer_name.
Cột suy ra: duration_m, pot, ead, filled, organizer_score, t_raw, threshold, can_list, notify_*, slot_thresholds.
tests/test_api_contract.py::test_groups_fixture_matches_formulas kiểm tra hai bên luôn khớp.
"""

import json
from collections import Counter

from api.main import FIXTURES_DIR, P, USERS_MAP, listing_check, notify_reasons, r2
from huiscore import threshold as TH

# Chủ hụi không phải persona demo (không có trong users_scores.json). Chỉ là fixture, không thuộc dữ liệu mô phỏng.
EXTERNAL_ORGANIZER_SCORES = {90: 78}  # Cô Ba (Demo)


def build(groups: list) -> list:
    counts = Counter(g["organizer_id"] for g in groups)
    out = []
    for g in groups:
        c, n, p = g["contribution"], g["n_slots"], g["period_m"]
        d1 = TH.threshold_detail(c, n, p, 1, P)
        organizer_score = USERS_MAP[g["organizer_id"]]["score"] if g["organizer_id"] in USERS_MAP \
            else EXTERNAL_ORGANIZER_SCORES[g["organizer_id"]]
        reasons = notify_reasons(c * n, counts[g["organizer_id"]])
        out.append({
            **g,
            "duration_m": n * p,
            "pot": c * n,
            "ead": d1.ead,
            "filled": len(g["taken_slots"]),
            "organizer_score": organizer_score,
            "t_raw": r2(d1.t_raw),
            "threshold": d1.threshold,
            "can_list": listing_check(d1.t_raw, d1.threshold, organizer_score, TH.can_list(c, n, p, P)) is None,
            "notify_required": bool(reasons),
            "notify_reasons": reasons,
            "slot_thresholds": TH.threshold_curve(c, n, p, P),
        })
    return out


if __name__ == "__main__":
    path = FIXTURES_DIR / "groups.json"
    groups = build(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(groups, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Đã ghi {len(groups)} dây vào {path}")
