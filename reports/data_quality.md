# Kiểm tra chất lượng dữ liệu mô phỏng (Bước 2.3)

- **Sinh lúc:** 03/12/2026 21:27, chạy thật trên máy nhóm (Python 3.12.9, numpy 2.4.6, pandas 3.1.2, máy DESKTOP-PP7LV5H).
- **Dữ liệu:** `data/raw/` seed 42, policy 1.1.0.
- **Kết luận:** **không còn lỗi chặn G2**; 23/23 kiểm tra đạt.
- EDA chỉ làm một lần ở đây; Phase 3 và Phase 4 dùng lại, không làm lại.

## 1. Bảng kiểm tra

| Mã | Kiểm tra | Kết quả | Mức | Chi tiết |
|---|---|---|---|---|
| R01 | Mọi dòng `users`, `payments_monthly` đúng hợp đồng `models.py` (miền giá trị, trạng thái nhất quán) | ✔ đạt | chặn | lỗi users 0/5000, payments 0/108583  |
| R02 | `user_id` duy nhất, đủ 1…5000 | ✔ đạt | chặn | 5000 id duy nhất |
| R03 | Khóa ngoại `payments.user_id` ⊂ `users`; khóa (`user_id`, `month`) duy nhất; tháng trong 1…24 | ✔ đạt | chặn | 108.583 dòng; tháng 1–24 |
| R04 | Kỳ `missed` không có thanh toán đủ (paid < due); kỳ `on_time` không trễ ngày nào | ✔ đạt | chặn | 5.829 kỳ missed |
| R05 | Người thiếu `inflow_month_avg` thì `inflow_month` hằng tháng cũng thiếu (không rò giá trị thật) | ✔ đạt | chặn | 245 người thiếu thu nhập |
| R06 | Tỷ lệ vỡ hụi (L8, chỉ từ tháng 13–24) trong 8% ± 1 điểm % | ✔ đạt | chặn | 8.20% |
| R07 | Nhãn tính lại từ dữ liệu khớp `truth.json` | ✔ đạt | chặn | truth 8.20% |
| R08 | Logic nhân quả: tỷ lệ vỡ hụi tăng đơn điệu theo archetype rủi ro | ✔ đạt | chặn | on_dinh 2.1% < tich_luy 5.2% < tieu_thuong 8.0% < thu_nhap_thap 12.2% < rui_ro 29.4% |
| R09 | Kịch bản biên: hồ sơ mỏng ≈ 10%, thiếu thu nhập ≈ 5%, ngoại lai ≈ 2% (sai số ± 2 điểm %) | ✔ đạt | không chặn | mỏng 9.3%, thiếu thu nhập 4.9%, ngoại lai 2.0% |
| R10 | Cửa sổ quan sát 1–12 tách khỏi cửa sổ nhãn 13–24 | ✔ đạt | chặn | point-in-time |
| R11 | Không có thuộc tính nhạy cảm (tuổi, giới tính, vùng miền) trong dữ liệu | ✔ đạt | chặn | không có |
| B01 | Mọi dòng `hui_groups`, `user_prefs`, `interactions` đúng hợp đồng `models.py` | ✔ đạt | chặn | hui_groups 0 lỗi, user_prefs 0 lỗi, interactions 0 lỗi |
| B02 | 150 dây, `group_id` duy nhất; `filled ≤ n_slots`; `full` ⇔ `filled = n_slots` | ✔ đạt | chặn | {'open': 130, 'full': 13, 'closed': 7} |
| B03 | Mức góp, số kỳ, độ dài kỳ chỉ nhận giá trị trong `policy.yaml › data_sim` | ✔ đạt | chặn | c, N, p hợp lệ |
| B04 | Mọi dây niêm yết được (L7: T_raw kỳ 1 ≤ T_max) | ✔ đạt | chặn | 150/150 |
| B05 | Chủ hụi là người dùng có thật, tuổi tài khoản ≥ 12 tháng | ✔ đạt | chặn | 81 chủ hụi, 47 người có ≥ 2 dây |
| B06 | `user_prefs`: 1 dòng mỗi người, đủ 5000 người | ✔ đạt | chặn | 5000 dòng |
| B07 | Khóa ngoại `interactions` → `users`, `hui_groups`; khóa (`user_id`, `group_id`, `event`) duy nhất | ✔ đạt | chặn | 31.765 dòng |
| B08 | Phễu đúng thứ tự: có `save` hoặc `join` thì đã `view` trước đó | ✔ đạt | chặn | vi phạm save 0, join 0 |
| B09 | Mỗi người ≤ 3 lần tham gia; không tương tác với dây đã đóng | ✔ đạt | chặn | tối đa 3 lần/người |
| B10 | Quy mô tương tác ≈ 30.000 (± 20%) | ✔ đạt | không chặn | 31.765 |
| B11 | Mức góp ưa thích tương quan dương với thu nhập (log–log) | ✔ đạt | chặn | r = 0.92 |
| B12 | Người mới đánh dấu trong `choice_truth.json` đúng là không có tương tác nào | ✔ đạt | không chặn | 741 người mới (14.8%) |

## 2. Sáu biểu đồ cố định

| # | Biểu đồ | Đọc nhanh |
|---|---|---|
| 1 | ![](figures/dq_1_inflow_dist.svg) | Thu nhập lệch phải (lognormal); 245 người thiếu thu nhập không vẽ |
| 2 | ![](figures/dq_2_default_by_archetype.svg) | on_dinh 2,1% < tich_luy 5,2% < tieu_thuong 8,0% < thu_nhap_thap 12,2% < rui_ro 29,4% |
| 3 | ![](figures/dq_3_late_rate_by_month.svg) | Tháng 1–12: 11,7%; tháng 13–24: 13,0% (người vỡ hụi bỏ góp trong cửa sổ nhãn) |
| 4 | ![](figures/dq_4_c_and_N.svg) | Mức góp và số kỳ theo trọng số của bộ sinh; mọi dây niêm yết được (L7) |
| 5 | ![](figures/dq_5_corr_matrix.svg) | Tương quan giữa đặc trưng và nhãn đúng hướng dự kiến (mục 3) |
| 6 | ![](figures/dq_6_interactions_per_user.svg) | Trung vị 6 tương tác / người |

## 3. Hướng tác động đơn biến (Spearman với nhãn)

| Đặc trưng | Hướng dự kiến | ρ với `default` | Khớp |
|---|---|---|---|
| on_time_rate_s | − | -0.305 | ✔ |
| max_days_late_12m | + | +0.235 | ✔ |
| n_missed_12m | + | +0.339 | ✔ |
| log_inflow | − | -0.235 | ✔ |
| inflow_cv | + | +0.282 | ✔ |
| burden_ratio | + | +0.298 | ✔ |
| buffer_months | − | -0.224 | ✔ |
| tenure_months | − | -0.007 | ✔ |

