"""6 cờ đỏ của luồng "Kiểm tra dây hụi của bạn" (/check; sổ §3.1, D-06; PX-01 §8.1 `red_flags`). [AB-mới, 03/12]

Hàm thuần, chỉ đọc đầu vào form + policy.yaml; không lưu, không ghi log. Thứ tự trả về = policy.yaml › check.red_flags.order.

    (1) INTEREST_ABOVE_CAP    lãi/thưởng hứa hẹn > check.red_flags.max_interest_pct_year  — NĐ 19/2019, Điều 21
    (2) NO_WRITTEN_AGREEMENT  không có văn bản thỏa thuận                                — NĐ 19/2019, Điều 7
    (3) NO_LEDGER_ACCESS      không được xem sổ hụi                                       — NĐ 19/2019, Điều 12
    (4) UBND_NOTICE_REQUIRED  bát ≥ rules.notify_pot_vnd hoặc chủ hụi ≥ rules.notify_organizer_groups_ge dây — Điều 14
    (5) ABOVE_T_MAX           T_raw kỳ 1 > T_max (L7, kiểm trên giá trị chưa làm tròn)   — luật của dự án
    (6) SLOT_SCORE_GAP        T_eff tại kỳ đã chọn > điểm tham khảo                       — luật của dự án

Cờ (1) dùng `promised_interest_pct_year` CHỈ để cảnh báo; không đi vào công thức ngưỡng (QĐ-L2-7).
"""

from __future__ import annotations

from typing import Any

from huiscore.threshold import can_list, notify_required, threshold
from models import CheckGroupInput, RedFlag, RedFlagCode

Policy = dict[str, Any]

BASIS = {
    RedFlagCode.INTEREST_ABOVE_CAP: "NĐ 19/2019, Điều 21",
    RedFlagCode.NO_WRITTEN_AGREEMENT: "NĐ 19/2019, Điều 7",
    RedFlagCode.NO_LEDGER_ACCESS: "NĐ 19/2019, Điều 12",
    RedFlagCode.UBND_NOTICE_REQUIRED: "NĐ 19/2019, Điều 14",
    RedFlagCode.ABOVE_T_MAX: "Luật của dự án",
    RedFlagCode.SLOT_SCORE_GAP: "Luật của dự án",
}


def red_flags(group: CheckGroupInput, self_score: int, P: Policy) -> list[RedFlag]:
    cap = P["check"]["red_flags"]["max_interest_pct_year"]
    slot = group.slot or 1
    c, N, p = group.contribution, group.n_slots, group.period_m
    t_eff = threshold(c, N, p, slot, P)
    pot = c * N

    hit: dict[RedFlagCode, str] = {}
    if group.promised_interest_pct_year is not None and group.promised_interest_pct_year > cap:
        hit[RedFlagCode.INTEREST_ABOVE_CAP] = (
            f"Chủ hụi hứa lãi/thưởng {group.promised_interest_pct_year:g}%/năm, vượt mức {cap:g}%/năm. "
            "Hụi trên ứng dụng là hụi không lãi; lời hứa lãi cao là dấu hiệu rủi ro."
        )
    if not group.has_written_agreement:
        hit[RedFlagCode.NO_WRITTEN_AGREEMENT] = "Dây hụi không có văn bản thỏa thuận. Hãy đề nghị lập văn bản trước khi góp."
    if not group.can_view_ledger:
        hit[RedFlagCode.NO_LEDGER_ACCESS] = "Bạn không được xem sổ hụi. Thành viên có quyền xem sổ ghi các kỳ góp và nhận."
    if notify_required(c, N, group.organizer_groups, P):
        hit[RedFlagCode.UBND_NOTICE_REQUIRED] = (
            f"Bát một kỳ {pot:,} đ hoặc chủ hụi đang tổ chức {group.organizer_groups} dây: "
            "chủ hụi phải thông báo bằng văn bản cho UBND cấp xã."
        ).replace(",", ".")
    if not can_list(c, N, p, P):
        hit[RedFlagCode.ABOVE_T_MAX] = (
            f"Mức rủi ro của dây vượt trần {P['threshold']['T_max']} điểm: ứng dụng sẽ không cho niêm yết dây này."
        )
    if t_eff > self_score:
        hit[RedFlagCode.SLOT_SCORE_GAP] = (
            f"Kỳ {slot} đòi tối thiểu {t_eff} điểm, điểm tham khảo của bạn là {self_score} (thiếu {t_eff - self_score} điểm)."
        )

    order = [RedFlagCode(x) for x in P["check"]["red_flags"]["order"]]
    return [RedFlag(code=k, message_vi=hit[k], basis=BASIS[k]) for k in order if k in hit]
