# Từ điển đặc trưng (Bước 2.4, 2.5)

Sinh lúc 03/12/2026 21:27 từ `data/processed/*.parquet` (Python 3.12.9, numpy 2.4.6, pandas 3.1.2, máy DESKTOP-PP7LV5H). Thống kê tính trên toàn bộ dữ liệu; winsorize p1–p99 fit trên tập train ở Bước 3.1.

## 1. `risk_features.parquet` (A · Bước 2.4)

5.000 dòng; nhãn `default` (L8. tháng 13–24) = 8.2%; `n_payment_periods` dùng cho luật THIN_FILE.

| Đặc trưng | Định nghĩa (tháng 1–12) | Hướng rủi ro | Thiếu dữ liệu | % NaN | p1 | p50 | p99 |
|---|---|---|---|---|---|---|---|
| on_time_rate_s | (số kỳ đúng hạn + 4) / (số kỳ + 5), làm trơn Beta(4, 1) | − | Không bao giờ thiếu (0 kỳ → 0,8) | 0,0% | 0,461 | 0,882 | 0,941 |
| max_days_late_12m | Số ngày trễ lớn nhất trong 12 tháng | + | 0 nếu không có kỳ nào | 0,0% | 0 | 0 | 64,010 |
| n_missed_12m | Số kỳ `missed` trong 12 tháng | + | 0 nếu không có kỳ nào | 0,0% | 0 | 0 | 6 |
| log_inflow | ln(inflow_month_avg + 1) | − | NaN khi thiếu thu nhập → bin missing (3.2) | 4,9% | 14,891 | 16,406 | 18,255 |
| inflow_cv | Độ lệch chuẩn / trung bình thu nhập tháng (ddof 0) | + | NaN khi < 2 tháng có thu nhập | 10,9% | 0,020 | 0,147 | 0,406 |
| burden_ratio | obligations / (inflow + ε), cắt ở 3 | + | NaN khi thiếu thu nhập | 4,9% | 0,018 | 0,125 | 0,482 |
| buffer_months | balance_avg / (obligations + ε), cắt ở 12 | − | Không thiếu | 0,0% | 0,319 | 3,309 | 12 |
| tenure_months | Tuổi tài khoản (tháng) | − | Không thiếu | 0,0% | 0 | 17 | 110 |

## 2. `pref_features.parquet` (B · Bước 2.5)

Đếm trên toàn bộ tương tác. **Bước 4.1/4.6 phải gọi lại `huirec.build_features.pref_features(..., until_ts=mốc_train)`** để không rò rỉ tập test. Lượt `join` không dùng làm đặc trưng (là nhãn của 4.6).

| Cột | Định nghĩa | Trung bình | Trung vị |
|---|---|---|---|
| log_pref_c | ln(mức góp ưa thích) | 13,615 | 13,592 |
| pref_duration_m | Thời hạn ưa thích (tháng) | 10,095 | 10 |
| goal_tich_luy | One-hot mục tiêu tích lũy | 0,457 | 0 |
| goal_can_von | One-hot mục tiêu cần vốn | 0,345 | 0 |
| goal_linh_hoat | One-hot mục tiêu linh hoạt | 0,197 | 0 |
| goal_horizon_m | Chân trời mục tiêu (tháng) | 11,075 | 10 |
| n_views | Số dây đã xem | 3,782 | 3 |
| n_saves | Số dây đã lưu | 1,812 | 1 |
| save_rate | (n_saves + 1) / (n_views + 2), Laplace | 0,490 | 0,500 |
| avg_c_viewed_log | Trung bình ln(c) các dây đã xem; chưa xem → log_pref_c | 12,807 | 12,756 |
| is_cold_start | 1 nếu chưa xem dây nào | 0,148 | 0 |

## 3. `group_features.parquet` (B · Bước 2.5)

| Cột | Định nghĩa | Miền / phân bố |
|---|---|---|
| log_c | ln(c) | 11,513 – 15,425 |
| N | Số phần = số kỳ | 6 – 24 |
| p | Tháng / kỳ | 0,500 – 1 |
| M | Thời hạn N·p (tháng) | 3 – 24 |
| pot | Bát một kỳ N·c | 600.000 – 60.000.000 |
| EAD | c(N − 1): phơi nhiễm tối đa ở kỳ 1 (D-10) | 500.000 – 55.000.000 |
| fill_rate | filled / N | 0,042 – 1 |
| status | open / full / closed | open: 130, full: 13, closed: 7 |
| t_raw_g | T_raw kỳ 1 (huiscore.threshold) | 0,159 – 84,463 |
| T_g | Ngưỡng kỳ 1 sau làm tròn, kẹp [35, 90] | 35 – 84 |
| can_list | T_raw kỳ 1 ≤ T_max (L7) | 150/150 |

