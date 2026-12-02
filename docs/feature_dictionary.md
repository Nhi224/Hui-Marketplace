# Từ điển Đặc trưng Rủi ro (`risk_features.parquet`)
**Phase 2 · Bước 2.4 (Người A)** · Nguồn cấu hình: `policy.yaml`

- **Cửa sổ quan sát tạo đặc trưng:** `W_obs = [1, 12]` (tháng 1–12). Tuyệt đối không dùng thông tin tháng 13–24.
- **Cửa sổ kết quả tạo nhãn `default`:** `W_label = [13, 24]` (tháng 13–24), theo luật L8 (`>= 2` kỳ liên tiếp `missed` hoặc `days_late > 60`).
- **Biến loại trừ (công bằng & tuân thủ):** Không sử dụng tuổi, giới tính, vùng miền.

---

## Danh sách 8 đặc trưng đầu vào Risk Model

| # | Tên cột | Công thức / Định nghĩa | Đơn vị / Miền | Cửa sổ | Xử lý thiếu / ngoại lai | Hướng tác động lên rủi ro |
| :---: | :--- | :--- | :--- | :---: | :--- | :---: |
| 1 | `on_time_rate_s` | $\dfrac{n_u^{on\_time} + 4}{n_u^{period} + 5}$ (Beta smoothing $\alpha=4,\ \beta=1$) | Tỷ lệ $(0, 1)$ | Tháng 1–12 | Kéo hồ sơ ít kỳ về prior $0.8$; không `NaN` | **Giảm** |
| 2 | `max_days_late_12m` | $\max_{t \in [1,12]} \text{days\_late}_{u,t}$ | Ngày $\ge 0$ | Tháng 1–12 | Winsorize `p1–p99` fit trên `train` ở Phase 3 | **Tăng** |
| 3 | `n_missed_12m` | $\sum_{t \in [1,12]} \mathbb{1}[\text{status}_{u,t} = \texttt{missed}]$ | Số kỳ $\ge 0$ | Tháng 1–12 | Winsorize `p1–p99` fit trên `train` ở Phase 3 | **Tăng** |
| 4 | `log_inflow` | $\ln(\text{inflow\_month\_avg}_u + 1)$ | $\ln(\text{VNĐ} + 1)$ | Hồ sơ / T1–12 | Giữ nguyên `NaN` khi thiếu `inflow` để đưa vào bin `Missing`; winsorize `p1–p99` trên `train` | **Giảm** |
| 5 | `inflow_cv` | $\dfrac{\mathrm{SD}(\text{inflow}_{u,1:12})}{\mathrm{Mean}(\text{inflow}_{u,1:12})}$ | Không đơn vị $\ge 0$ | Tháng 1–12 | Giữ `NaN` khi thiếu `inflow`; `0.0` nếu chỉ có 1 kỳ; winsorize `p1–p99` trên `train` | **Tăng** |
| 6 | `burden_ratio` | $\min\!\left(\dfrac{\text{obligations\_month}_u}{\text{inflow\_month\_avg}_u + \varepsilon}, 3\right)$ | Tỷ lệ $[0, 3]$ | Hồ sơ / T1–12 | Giữ `NaN` khi thiếu `inflow`; cắt trần ở `3.0` | **Tăng** |
| 7 | `buffer_months` | $\min\!\left(\dfrac{\text{balance\_avg}_u}{\text{obligations\_month}_u + \varepsilon}, 12\right)$ | Tháng $[0, 12]$ | Hồ sơ | Dùng $+\varepsilon=10^{-6}$ tránh chia 0; cắt trần ở `12.0` | **Giảm** |
| 8 | `tenure_months` | Tuổi tài khoản đến hết cửa sổ quan sát | Tháng $\ge 1$ | Hồ sơ | Winsorize `p1–p99` fit trên `train` ở Phase 3 | **Giảm** |

## Cột phụ trợ & Nhãn (không đưa vào vector đặc trưng mô hình)
- `user_id`: Khóa chính `1..5000`.
- `n_periods`: Số kỳ quan sát thực tế trong `W_obs` (dùng cho Luật 4 Eligibility: kiểm tra hồ sơ mỏng `< 3` kỳ).
- `default`: Nhãn nhị phân (`0` = Good, `1` = Bad) tính từ `W_label = [13, 24]`.
