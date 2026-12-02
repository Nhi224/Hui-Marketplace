# Báo cáo Kiểm định Risk Engine (`huiscore-v1`)

- **Artifact hash:** `483e5927b7f2` · **Policy:** `1.0.0`
- **Kích thước tập test (khóa):** 1,000 hồ sơ

## 1. Kết quả kiểm định trên tập test

| Hạng mục | Chỉ số | Kết quả | Ngưỡng đạt | Trạng thái |
| :--- | :--- | :---: | :---: | :---: |
| Phân biệt | AUC | 0.9277 | >= 0.75 | PASS |
| Phân biệt | Gini | 0.8554 | — | Báo cáo |
| Phân biệt | KS | 0.7560 | — | Báo cáo |
| Hiệu chỉnh | Brier score | 0.0485 | — | Báo cáo |
| Hiệu chỉnh | ECE (10 bin) | 0.0215 | <= 0.03 | PASS |
| Đúng bản chất | Khớp dấu `truth.json` | 100% | 100% | PASS |
| Ổn định | Max PSI (3 seed) | 0.0129 | < 0.10 | PASS |

## 2. Backtest chính sách ngưỡng (Bước 3.5)

- **Ngân sách $B_0$ đề xuất:** 100,000 VNĐ/chỗ
- **Tỷ lệ đủ điều kiện trung vị (Test):** 83.9%
- **Tổn thất trung bình / chỗ (Không lọc):** 405,086 VNĐ
- **Tổn thất trung bình / chỗ (Có lọc Eligibility):** 29,117 VNĐ

## 3. Biểu đồ đính kèm
- `reports/figures/risk_calibration_curve.png`
- `reports/figures/risk_threshold_heatmap.png`
- `reports/figures/risk_loss_backtest.png`
