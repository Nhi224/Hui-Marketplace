# MoMo Hụi Marketplace — Đội 23KDL (`TD26-CR39PQ`)

> **Chủ đề dự thi:** Chống lừa đảo (vỡ hụi, giật hụi) kết hợp Trợ lý AI tài chính.  
> **Vai trò nền tảng:** MoMo là nền tảng kết nối, chấm điểm rủi ro và gợi ý dây hụi an toàn; **không làm chủ hụi, không giữ tiền hụi, không nộp thay**.

---

## 1. Kiến trúc & Công nghệ

- **Thuật toán A (`huiscore/`):** Scorecard WoE + Logistic Regression (L2) + Platt Calibration (tính Hụi Score `0–100`, điểm thành phần, mã lý do) + Mô hình ngưỡng tổn thất kỳ vọng ($PD \times EAD \times LGD \le B_0$, quy đổi hazard theo kỳ nhận $T_{g,k}$) + Bộ luật Eligibility 5 tầng (A4).
- **Thuật toán B (`huirec/`):** Phân khúc nhu cầu K-Means (tách biệt biến rủi ro) + Lọc cứng Eligibility trước + Xếp hạng phù hợp $R(u,g)$ + Đa dạng hóa MMR ($\lambda=0.7$).
- **Ứng dụng & Hạ tầng (`api/`, `web/`):** FastAPI + Pydantic (đọc artifact tĩnh từ Python), Next.js App Router + Tailwind + shadcn/ui + Recharts.
- **Một nguồn sự thật:** Toàn bộ tham số chính sách, thang điểm và luật chơi nằm trong [`policy.yaml`](policy.yaml).

---

## 2. Hướng dẫn chạy Pipeline Thuật toán A (`huiscore`)

```powershell
# 1. Cài đặt thư viện
pip install -r requirements.txt

# 2. Sinh dữ liệu mô phỏng (5.000 người, 24 tháng) & kiểm tra chất lượng
python -m huiscore.generate_data
python -m huiscore.data_quality

# 3. Tính 8 đặc trưng rủi ro (W_obs = [1, 12]) & nhãn vỡ nợ (W_label = [13, 24])
python -m huiscore.features

# 4. Huấn luyện WoE Scorecard, hiệu chỉnh xác suất & tính ngưỡng dây
python -m huiscore.scorecard
python -m huiscore.threshold
python -m huiscore.calibrate_policy

# 5. Kiểm định trên tập test bị khóa & xuất artifact đóng băng (huiscore-v1)
python -m huiscore.validate_risk
pytest -v
```

### Đóng gói mã nguồn nộp bài (≤ 100 MB)
```powershell
git archive --format=zip --output=momo-hui-23KDL.zip HEAD
```

---

## 3. Kết quả kiểm định thực nghiệm (`huiscore-v1`, tập test khóa 1.000 hồ sơ)

| Hạng mục | Chỉ số | Kết quả | Ngưỡng mục tiêu |
| :--- | :--- | :---: | :---: |
| Phân biệt | `test_AUC` | **0.9277** | $\ge 0.75$ |
| Phân biệt | `Gini` / `KS` | **0.8554** / **0.7560** | Báo cáo |
| Hiệu chỉnh xác suất | `test_ECE` (10 bin) | **0.0215** | $\le 0.03$ |
| Khớp bản chất | `sign_match` với `truth.json` | **100%** | `100%` |
| Ổn định qua 3 seed | `max_PSI` (`42, 101, 202`) | **0.0129** | $< 0.10$ |
| Backtest tổn thất ($B_0 = 100{.}000$ đ) | Tổn thất / chỗ (Không lọc $\rightarrow$ Có lọc) | **405.086 đ $\rightarrow$ 29.117 đ** | $\le B_0$ |

---

## 4. Khai báo dữ liệu & Công cụ AI

### 4.1 Nguồn dữ liệu
- **100% dữ liệu mô phỏng** do nhóm tự sinh bằng mô hình biến ẩn ([`huiscore/generate_data.py`](huiscore/generate_data.py)), tách bạch cửa sổ quan sát (tháng 1–12) và cửa sổ kết quả (tháng 13–24) để chống rò rỉ nhãn.
- **Không chứa bất kỳ dữ liệu cá nhân thật nào.** Không sử dụng các thuộc tính nhạy cảm (`age`, `gender`, `region`) trong mô hình chấm điểm.

### 4.2 Công cụ AI đã sử dụng
- **Trợ lý lập trình AI:** Hỗ trợ rà soát công thức toán học, viết boilerplate code, sinh unit test (`pytest`, `hypothesis`) và soạn tài liệu kỹ thuật. Mọi công thức, tham số chính sách và kết quả kiểm định đều được nhóm kiểm tra và chạy thực nghiệm lại trên mã nguồn.

### 4.3 Thư viện mã nguồn mở & Giấy phép
| Thư viện | Giấy phép |
| :--- | :--- |
| FastAPI, Pydantic, PyYAML, pytest, Next.js, shadcn/ui, Recharts | MIT |
| NumPy, pandas, SciPy, scikit-learn, Uvicorn | BSD-3-Clause |
| optbinning | Apache-2.0 |
| Hypothesis | MPL-2.0 |
| Matplotlib | PSF-based |

---

## 5. Luật chơi hụi & Căn cứ tham khảo

- **Khung nghiệp vụ (L1–L9):** Hụi **không lãi, không hoa hồng** (L1); $N$ người = $N$ kỳ, mỗi người giữ 1 phần (L2); người nhận ở kỳ $k$ còn nghĩa vụ $(N-k)\cdot c$ (L3); chủ hụi nhận kỳ 1 với $S_{o_g} \ge T_{g,1}$ (L4); kiểm soát 5 luật Eligibility (L6); chặn niêm yết nếu $T_g^{raw} > 90$ (L7); định nghĩa vỡ hụi khi `2` kỳ liên tiếp `missed` hoặc trễ `> 60` ngày (L8); MVP chỉ mô phỏng, không giao dịch tiền thật (L9).
- **Quy định bổ sung (P1–P4):**
  - **P1:** Thỏa thuận điện tử (`agreement_version`) và sổ hụi điện tử ghi nhận từng kỳ.
  - **P2:** Cờ nhắc chủ hụi thông báo UBND cấp xã khi bát một kỳ $\ge 100{.}000{.}000$ VNĐ hoặc tổ chức $\ge 2$ dây.
  - **P3:** Khi thành viên vỡ hụi, chủ hụi nộp thay theo mặc định và ghi nhận trên sổ hụi; MoMo không bồi hoàn.
  - **P4:** Hiển thị điều khoản rút khỏi dây trong thỏa thuận (không có nút rút trực tiếp trên MVP).
- **Căn cứ tham khảo:** Nghị định **19/2019/NĐ-CP** về họ, hụi, biêu, phường. *(Lưu ý: Đây là cách nhóm đọc văn bản để thiết kế sản phẩm MVP, **không phải tư vấn pháp lý**).*
