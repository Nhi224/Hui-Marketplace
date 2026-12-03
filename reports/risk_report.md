# Báo cáo mô hình rủi ro — Hụi Score (Thuật toán A)

- **Sinh lúc:** 03/12/2026 21:28, chạy thật trên máy DESKTOP-PP7LV5H (Python 3.12.9).
- **Dữ liệu:** 5.000 người mô phỏng (seed 42); nhãn L8 từ tháng 13–24; đặc trưng từ tháng 1–12.
- **Chia tập:** train 3000 / valid 1000 / test 1000, phân tầng, seed 42.
- **Mô hình:** WoE (bin đơn điệu) + Logistic Regression + hiệu chỉnh Platt; thang A = 60, odds0 = 20, PDO = 10.
- Kết quả trên **dữ liệu mô phỏng có kiểm soát**; pipeline sẵn sàng cho dữ liệu thật.

## 1. Chỉ số

| Tập | n | Tỷ lệ vỡ hụi | AUC | Gini | KS | Brier | ECE |
|---|---|---|---|---|---|---|---|
| train | 3000 | 8.2% | 0,849 | 0,698 | 0,570 | 0.0601 | 0.0128 |
| valid | 1000 | 8.2% | 0,838 | 0,676 | 0,573 | 0.0649 | 0.0182 |
| test | 1000 | 8.2% | 0,830 | 0,659 | 0,541 | 0.0625 | 0.0134 |

Trần AUC của bộ sinh (dùng xác suất thật, không mô hình nào vượt được): **0,854**. Mô hình đạt **97%** trần trên tập test.

## 2. Tỷ lệ vỡ hụi theo dải điểm (test)

| Dải | n | Tỷ lệ vỡ hụi |
|---|---|---|
| <40 | 149 | 30.9% |
| 40–49 | 97 | 13.4% |
| 50–59 | 144 | 4.2% |
| 60–69 | 209 | 5.7% |
| 70–79 | 221 | 1.8% |
| ≥80 | 180 | 0.6% |

Giảm đơn điệu theo điểm: **KHÔNG**.

![](figures/risk_1_default_by_score_band.svg)

![](figures/risk_2_calibration.svg)

## 3. Đặc trưng trong scorecard

| Đặc trưng | IV | β (LR) | Hướng dự kiến | Dấu γ thật của bộ sinh |
|---|---|---|---|---|
| `on_time_rate_s` | 1,490 | -0.487 | − | − |
| `max_days_late_12m` | 0,748 | -0.000 | + | + |
| `n_missed_12m` | 0,931 | -0.076 | + | + |
| `log_inflow` | 0,639 | -0.178 | − | − |
| `inflow_cv` | 1,132 | -0.389 | + | + |
| `burden_ratio` | 1,186 | -0.404 | + | + |
| `buffer_months` | 0,668 | -0.332 | − | − |

Đặc trưng bị loại: `tenure_months` (IV < 0,02).
Platt: a = 0.909 (> 0), b = -0.116.

## 4. Điểm tối thiểu của dây $T_g$ (kỳ 1) theo mức góp × số kỳ (kỳ 1 tháng)

| c \ N | 6 | 10 | 12 | 15 | 20 | 24 |
|---|---|---|---|---|---|---|
| 100k | 35 | 35 | 35 | 35 | 40 | 46 |
| 200k | 35 | 35 | 35 | 42 | 52 | 58 |
| 500k | 35 | 44 | 50 | 57 | 66 | 72 |
| 1.000k | 38 | 55 | 61 | 68 | 76 | 82 |
| 2.000k | 49 | 65 | 71 | 78 | 86 | 90* |
| 5.000k | 63 | 79 | 84 | 90* | 90* | 90* |

`*` = không niêm yết được (L7: T_raw > 90). Tham số B0 = 300.000 đ, LGD = 0,6, PD_cap = 0,30 là **tham số giả định**.
