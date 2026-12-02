# Nội dung Slide (Phần Risk) & Kịch bản Lồng tiếng Video — Người A
**Phase 6 · Bước 6.1, 6.4 & 6.5 (Đội 23KDL · TD26-CR39PQ)**

---

## Phần 1 — Nội dung Slide phần Risk (ghép vào bộ Slide ≤ 10 trang)

### Trang 1 — Vấn đề: Vỡ hụi, giật hụi từ khoảng trống đánh giá rủi ro
- **Thông điệp chính:** Trong dây hụi không lãi $N$ người, người nhận kỳ $k$ đang vay $(N-k)\cdot c$ của người nhận sau — rủi ro lớn nhất nằm ở những kỳ nhận đầu.
- **Ba bên cùng thiếu công cụ:** Người chơi không biết dây nào an toàn; chủ hụi không biết ai đáng tin; nền tảng thiếu chuẩn kiểm soát tự động.

### Trang 2 — Giải pháp: MoMo Hụi Marketplace (Chống lừa đảo + Trợ lý AI)
- **Vai trò nền tảng:** MoMo kết nối, chấm **Hụi Score**, tính **điểm tối thiểu riêng theo quy mô dây**, lọc **Eligibility** rồi mới **đề xuất**. MoMo **không làm chủ hụi, không giữ tiền, không nộp thay**.
- **Tuân thủ khung NĐ 19/2019/NĐ-CP (L1–L9, P1–P4):** Có thỏa thuận điện tử (`agreement_version`), sổ hụi điện tử (P1), cờ nhắc thông báo UBND khi bát $\ge 100$ triệu hoặc $\ge 2$ dây (P2).

### Trang 4 — Thuật toán A1–A2: Hụi Score minh bạch từ WoE Scorecard
- **Mô hình:** 8 đặc trưng hành vi/dòng tiền từ cửa sổ quan sát 12 tháng (làm trơn Beta, không dùng tuổi/giới tính/vùng miền) $\rightarrow$ Binning WoE đơn điệu + Logistic Regression (L2) + Platt Calibration.
- **Giải thích được ngay:** Thang điểm PDO ($A=60,\ odds_0=20,\ PDO=10$) phân rã điểm chính xác theo từng đặc trưng $\rightarrow$ 3 lý do mất điểm & gợi ý hành vi tăng điểm.

### Trang 5 — Thuật toán A3: Điểm tối thiểu tự động từ Tổn thất kỳ vọng
- **Đóng góp chính:** Thay vì đặt một ngưỡng cố định, nền tảng giới hạn ngân sách tổn thất kỳ vọng mỗi chỗ ngồi:
  $$PD \times EAD_{g,k} \times LGD \le B_0,\qquad EAD_{g,k} = c_g(N_g - k)$$
- **Điểm sáng tạo:** Quy đổi hazard không đổi theo thời hạn $M_g = N_g p_g$ ra ngưỡng theo **từng kỳ nhận** $T_{g,k}$ — người điểm thấp vẫn có thể tham gia an toàn nếu chọn nhận ở kỳ muộn.
- **Hình minh họa:** `reports/figures/risk_threshold_heatmap.png` *(Bản đồ nhiệt $T_g$ tăng đơn điệu theo $c \times N$)*.

### Trang 7 (phần Risk) — Bằng chứng kiểm định (`huiscore-v1`, tập test khóa 1.000 hồ sơ)
- **Độ chính xác & Hiệu chỉnh:** `AUC = 0.9277` (mục tiêu $\ge 0.75$), `ECE = 0.0215` (mục tiêu $\le 0.03$), khớp `100%` dấu hệ số thật trong `truth.json`, `max_PSI = 0.0129` qua 3 seed ($< 0.10$).
- **Tác động kiểm soát tổn thất (Backtest $B_0 = 100{.}000$ đ):** Tổn thất mô phỏng trung bình mỗi chỗ giảm từ **405.086 đ** (không lọc) xuống **29.117 đ** (khi áp Eligibility) — giảm **92,8%** và nằm gọn trong ngân sách.
- **Hình minh họa:** `reports/figures/risk_calibration_curve.png` và `reports/figures/risk_loss_backtest.png`.

### Trang 9 & 10 — Tác động, Mở rộng & Giới hạn
- **Tác động:** Chuẩn hóa đánh giá rủi ro hụi trên ví điện tử; mọi tham số chính sách tách riêng trong `policy.yaml`, sẵn sàng thay bằng dữ liệu giao dịch thật.
- **Giới hạn công khai:** Huấn luyện và đánh giá trên dữ liệu mô phỏng (không phải điểm tín dụng chính thức); giả định `LGD` và `hazard` không đổi ở bản MVP.

---

## Phần 2 — Kịch bản lồng tiếng Video Demo (2 phút 45 giây · Bước 6.5)

> **Lưu ý khi thu âm:** Đọc tốc độ vừa phải (~130–140 từ/phút), khớp từng chuyển cảnh của C trên trình duyệt.

- **[0:00 – 0:25] Mở đầu & Vấn đề:**  
  *"Hụi là hình thức tài chính cộng đồng phổ biến tại Việt Nam, nhưng mỗi năm xảy ra nhiều vụ vỡ hụi, giật hụi vì người nhận bát sớm bỏ ngang. MoMo Hụi Marketplace giải quyết bài toán này bằng cách để AI lượng hóa rủi ro trước khi người chơi xuống tiền — trong đó MoMo đóng vai trò nền tảng kết nối và trọng tài rủi ro, không làm chủ hụi và không giữ tiền."*

- **[0:25 – 0:55] Tài khoản Lan (Hồ sơ tốt) — Hụi Score & Top-5 đề xuất:**  
  *"Đầu tiên, ta đăng nhập tài khoản demo của chị Lan. AI chấm Hụi Score dựa trên WoE Scorecard từ lịch sử 12 tháng, phân rã rõ điểm từng đặc trưng và gợi ý cách tăng điểm. Ở mục Dành cho bạn, hệ thống chỉ xếp hạng và đa dạng hóa bằng MMR từ tập dây đã vượt qua 5 luật Eligibility — đảm bảo không bao giờ đề xuất dây vượt quá khả năng chi trả."*

- **[0:55 – 1:35] Tài khoản Minh (Điểm sát ngưỡng) — Điểm tối thiểu theo kỳ nhận & Thỏa thuận P1:**  
  *"Chuyển sang tài khoản anh Minh có điểm sát ngưỡng. Với dây 2 triệu × 12 kỳ, kỳ nhận đầu tiên yêu cầu điểm cao vì phơi nhiễm còn nợ tới 22 triệu đồng. Nhưng nhờ công thức tổn thất kỳ vọng theo từng kỳ nhận, anh Minh vẫn có thể chọn nhận ở các kỳ muộn hơn nơi ngưỡng điểm giảm dần. Trước khi tham gia, anh Minh phải đọc thỏa thuận điện tử và tick đồng ý theo đúng quy định."*

- **[1:35 – 2:15] Tài khoản Chị Tư (Chủ hụi) — Tạo dây, chặn vượt trần & Cờ 100 triệu P2:**  
  *"Với vai trò chủ hụi của chị Tư, khi kéo thanh trượt mức góp hoặc số kỳ, điểm tối thiểu cập nhật tức thời. Nếu dây vượt trần an toàn $T_{max}$, hệ thống chặn niêm yết và gợi ý mức góp tối đa. Khi quy mô bát hụi chạm ngưỡng 100 triệu đồng, banner nhắc chủ hụi thông báo UBND cấp xã theo Nghị định 19/2019 tự động hiển thị, kèm sổ hụi điện tử minh bạch từng kỳ."*

- **[2:15 – 2:45] Kết quả kiểm định & Kết luận:**  
  *"Trên tập kiểm định bị khóa, mô hình Hụi Score đạt AUC 0,93, sai số hiệu chỉnh ECE 0,021 và giúp giảm hơn 92% tổn thất mô phỏng mỗi chỗ ngồi trong backtest. MoMo Hụi Marketplace — minh bạch rủi ro, an tâm góp hụi."*
