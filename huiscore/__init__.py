"""huiscore — Thuật toán A (Risk & Eligibility).

Hợp đồng công thức chạy được (Phase 1–2):
    config.py            nạp và kiểm tra policy.yaml theo models.PolicyConfig
    rounding.py          làm tròn half-up, phân bổ phần dư lớn nhất
    threshold.py         T_raw, T, can_list, notify_required, max_contribution (D-10)
    eligibility_rules.py bảng quyết định 7 luật dạng hàm thuần (D-10)
    red_flags.py         6 cờ đỏ của POST /check (sổ D-06)
    features.py          8 đặc trưng rủi ro + nhãn L8 (một định nghĩa duy nhất)
    generate_data.py     bộ sinh dữ liệu mô phỏng Bước 2.1
Phase 3 bổ sung: scorecard, score(), explain(), eligibility(uid, gid, slot) bọc eligibility_rules, score_from_self_report.
"""

__version__ = "0.2.0-contract"
