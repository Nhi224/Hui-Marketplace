# Báo cáo Kiểm tra Chất lượng Dữ liệu Rủi ro (Bước 2.3 — Người A)

- **Tổng số người dùng:** 5,000
- **Tổng số dòng thanh toán:** 110,963
- **Tỷ lệ vỡ nợ thực tế (W_label 13–24):** 7.96%

## Bảng kiểm tra đạt / không đạt

| Hạng mục | Trạng thái | Chi tiết |
| :--- | :---: | :--- |
| Số lượng & khóa user_id | PASS | rows=5000, unique_ids=5000 |
| Khóa ngoại payments_monthly.user_id | PASS | orphan_user_ids=0 |
| Miền giá trị tháng, trạng thái và tiền tệ | PASS | valid_months=True, valid_status=True, non_neg_money=True |
| Tính nhất quán status vs paid_amount & days_late | PASS | missed_ok=True (n=4758), on_time_ok=True (n=96735) |
| Kịch bản biên (hồ sơ mỏng ~10%, thiếu inflow ~5%) | PASS | thin_file=10.00%, missing_inflow=5.00% |
| Logic nhân quả: tỷ lệ vỡ nợ tăng đơn điệu theo archetype | PASS | low_risk=1.33%, moderate_risk=4.93%, elevated_risk=13.48%, high_risk=31.85% |

## Biểu đồ EDA phần Risk
- `reports/figures/eda_inflow_dist.png`
- `reports/figures/eda_default_by_archetype.png`
- `reports/figures/eda_late_rate_by_month.png`
