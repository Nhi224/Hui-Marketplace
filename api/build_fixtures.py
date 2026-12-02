"""Tính lại các cột suy ra của api/fixtures/groups.json từ policy.yaml.

Chạy lại mỗi khi policy.yaml hoặc cấu trúc dây (c, N, p, chủ hụi) thay đổi:

    python -m api.build_fixtures

Cột nhập tay: group_id, name, contribution, n_slots, period_m, filled/taken_slots, status, organizer_id, organizer_name.
Cột suy ra: duration_m, pot, ead, organizer_score, t_raw, threshold, can_list, notify_*, slot_thresholds.
tests/test_api_contract.py::test_groups_fixture_matches_formulas kiểm tra hai bên luôn khớp.
"""

import json
from collections import Counter

from api.main import FIXTURES_DIR, USERS_MAP, calc_threshold_for_slot, listing_check, notify_reasons

# Chủ hụi không phải persona demo (không có trong users_scores.json)
EXTERNAL_ORGANIZER_SCORES = {90: 78}  # Cô Ba (Demo)


def build(groups: list) -> list:
    counts = Counter(g["organizer_id"] for g in groups)
    out = []
    for g in groups:
        c, n, p = g["contribution"], g["n_slots"], g["period_m"]
        ead, _, t_raw, t_g = calc_threshold_for_slot(c, n, p, slot_k=1)
        organizer_score = USERS_MAP[g["organizer_id"]]["score"] if g["organizer_id"] in USERS_MAP \
            else EXTERNAL_ORGANIZER_SCORES[g["organizer_id"]]
        reasons = notify_reasons(c * n, counts[g["organizer_id"]])
        out.append({
            **g,
            "duration_m": n * p,
            "pot": c * n,
            "ead": ead,
            "filled": len(g["taken_slots"]),
            "organizer_score": organizer_score,
            "t_raw": round(t_raw, 2),
            "threshold": t_g,
            "can_list": listing_check(t_raw, t_g, organizer_score) is None,
            "notify_required": bool(reasons),
            "notify_reasons": reasons,
            "slot_thresholds": [calc_threshold_for_slot(c, n, p, k)[3] for k in range(1, n + 1)],
        })
    return out


if __name__ == "__main__":
    path = FIXTURES_DIR / "groups.json"
    groups = build(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(groups, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Đã ghi {len(groups)} dây vào {path}")
