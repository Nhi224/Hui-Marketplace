# BÁO CÁO MÔ HÌNH HÓA TOÁN HỌC VÀ KIẾN TRÚC LÝ THUYẾT
## MoMo Hụi Marketplace — Đội 23KDL (TD26-CR39PQ)

**Phiên bản:** 2.0 (bản cuối, khớp code đã chạy) · **Ngày:** 03/12/2026  
**Cơ sở:** `LO_TRINH_MoMo_Hui_v2.md` của nhóm.  
**Phạm vi:** Problem Formulation, biến và vector, công thức, lý do lựa chọn, chính sách quyết định, kiến trúc Risk–Eligibility–Recommendation và kiểm định.

> **Quy ước tính xác thực (bản 2.0).** `[ĐÃ CHỐT]` là nội dung đã cài đặt trong `Hui-Marketplace/` và đã chạy kiểm thử. Mọi tham số chính sách đều đã có giá trị chốt kèm **lý do chọn, hệ quả kiểm được và điều kiện thay đổi** ở **§16**. Không còn tham số ở trạng thái "giả định chưa quyết". Kết quả số liệu ở §16 lấy từ lần chạy thật trên máy nhóm ngày 03/12/2026 trên dữ liệu mô phỏng có kiểm soát. Các mục §6–8 (K-Means, R(u,g) đầy đủ, MMR) là thiết kế đầy đủ; bản nộp dùng phiên bản rút gọn ở §16.7.

---

# 0. TỔNG QUAN BÀI TOÁN

## 0.1. Dự án đang giải quyết vấn đề gì?

MoMo Hụi Marketplace là sàn kết nối các dây hụi do cộng đồng tạo ra. Hệ thống có hai năng lực AI cốt lõi:

- **Thuật toán A — Risk & Eligibility:** ước lượng rủi ro vỡ hụi của từng người, chuyển xác suất thành Hụi Score 0–100, tính điểm tối thiểu riêng cho từng dây hụi (và từng kỳ nhận), sau đó quyết định người dùng có đủ điều kiện tham gia hay không.
- **Thuật toán B — Segmentation & Recommendation:** phân khúc nhu cầu người dùng, chỉ xét các dây đã đủ điều kiện, xếp hạng theo độ phù hợp và đa dạng hóa danh sách đề xuất.

Nền tảng không làm chủ hụi, không giữ tiền hụi và không bảo lãnh nghĩa vụ của thành viên. MVP mô phỏng, không thực hiện giao dịch tiền thật.

## 0.2. Cơ chế hụi được mô hình hóa

Một dây hụi \(g\) có \(N_g\) người/phần và \(N_g\) kỳ. Mỗi thành viên góp \(c_g\) VNĐ mỗi kỳ. Mỗi kỳ một người nhận bát hụi:

\[
Pot_g=N_gc_g.
\]

Mỗi người phải góp tổng cộng \(N_gc_g\) nếu hoàn thành toàn bộ dây. Người nhận ở kỳ \(k\) vẫn còn nghĩa vụ góp các kỳ sau:

\[
RemainingOwed_{g,k}=c_g(N_g-k).
\]

Do đó, người nhận sớm còn nghĩa vụ lớn hơn người nhận muộn. Với định nghĩa phơi nhiễm của dự án:

\[
EAD_{g,1}\ge EAD_{g,2}\ge\cdots\ge EAD_{g,N_g}=0.
\]

Đây là trực giác kinh tế làm nền cho ý tưởng quan trọng nhất: **ngưỡng tham gia phải phụ thuộc vào quy mô dây và vị trí nhận hụi, không nên cố định giống nhau cho mọi trường hợp.**

## 0.3. Phát biểu toán học tổng quát

Ký hiệu:
- \(\mathcal U\): tập người dùng; \(u\in\mathcal U\).
- \(\mathcal G\): tập dây hụi; \(g\in\mathcal G\).
- \(k\in\{1,\ldots,N_g\}\): kỳ nhận.
- \(\mathbf x_u\): vector đặc trưng rủi ro.
- \(\mathbf z_u\): vector sở thích/hành vi.

Hệ thống cần xây dựng:

\[
\mathbf x_u\mapsto PD_u\mapsto S_u,
\]

\[
(c_g,N_g,p_g,k)\mapsto EAD_{g,k}\mapsto T_{g,k},
\]

\[
(u,g,k)\mapsto E(u,g,k),
\]

\[
u\mapsto TopK(u).
\]

Trong đó \(PD_u\) là xác suất vỡ hụi trong 12 tháng; \(S_u\in[0,100]\) là Hụi Score; \(T_{g,k}\) là điểm tối thiểu của dây ở kỳ nhận \(k\); \(E\) là bộ quyết định đủ điều kiện; \(TopK\) là các dây phù hợp nhất trong tập đã qua Eligibility.

---

# 1. TỪ ĐIỂN KÝ HIỆU VÀ BIẾN

## 1.1. Ký hiệu cấp người dùng

| Ký hiệu / tên | Định nghĩa | Đơn vị / miền | Dùng ở đâu |
|---|---|---|---|
| \(u\), `user_id` | Định danh người dùng | ID | Khóa dữ liệu |
| \(\mathbf x_u\) | Vector đặc trưng rủi ro | Vector số | Risk Model |
| \(\mathbf z_u\) | Vector sở thích và hành vi | Vector số/phân loại | K-Means, Recommendation |
| \(PD_u\) | Xác suất vỡ hụi dự báo trong 12 tháng | [0,1] | Risk Model |
| \(odds_u\) | Odds tốt/xấu | \((0,\infty)\) | Chuyển PD thành Score |
| \(S_u\) | Hụi Score | [0,100] | Eligibility |
| \(s(u)\) | Nhãn cụm K-Means của người dùng | Nhãn rời rạc | Trọng số Recommendation |
| \(c_u^{pref}\) | Mức góp mong muốn | VNĐ/kỳ | \(f_{amt}\) |
| \(D_u^{pref}\) | Thời hạn mong muốn | Tháng | \(f_{dur}\) |
| \(H_u\) | Mốc thời gian mục tiêu | Tháng | \(f_{goal}\) |
| \(c^{max}(S_u,N_g,p_g)\) | Mức góp tối đa theo Score người dùng và cấu trúc dây \(N_g,p_g\) | VNĐ/kỳ | Lọc ứng viên |
| `tenure_months` | Tuổi tài khoản | Tháng | Risk, hồ sơ mỏng |
| `inflow_month_avg` | Dòng tiền vào trung bình tháng | VNĐ/tháng | Khả năng chi trả |
| `balance_avg` | Số dư trung bình | VNĐ | Đệm thanh khoản |
| `obligations` | Nghĩa vụ hiện có | VNĐ/tháng sau chuẩn hóa | Affordability |
| `active_groups` | Số dây đang tham gia | Số nguyên | Eligibility |

## 1.2. Vector rủi ro \(\mathbf x_u\)

Đặc tả nhóm chốt tám đặc trưng:

\[
\mathbf{x}_u=
\begin{bmatrix}
\texttt{on\_time\_rate\_s}\\
\texttt{max\_days\_late\_12m}\\
\texttt{n\_missed\_12m}\\
\texttt{log\_inflow}\\
\texttt{inflow\_cv}\\
\texttt{burden\_ratio}\\
\texttt{buffer\_months}\\
\texttt{tenure\_months}
\end{bmatrix}.
\]

### (1) `on_time_rate_s` — tỷ lệ đúng hạn có làm trơn

\[
x_{u1}=\frac{n^{on\_time}_u+\alpha}
{n^{period}_u+\alpha+\beta},\qquad
\alpha=4,\ \beta=1.
\]

- \(n^{on\_time}_u\): số kỳ thanh toán đúng hạn.
- \(n^{period}_u\): số kỳ thanh toán quan sát được.
- \(\alpha,\beta\): tham số prior Beta.
- Giá trị càng cao, rủi ro dự kiến càng thấp.

**Lý do làm trơn:** người chỉ có một kỳ đúng hạn không nên được đánh giá chắc chắn tương đương người có 12 kỳ đều đúng hạn. Beta smoothing kéo tỷ lệ của hồ sơ ít quan sát về prior, hạn chế sự tự tin quá mức. Với \(\alpha=4,\beta=1\), prior mean là 0,8. Đây là lựa chọn khởi đầu cần kiểm tra độ nhạy.

### (2) `max_days_late_12m` — số ngày trễ lớn nhất

\[
x_{u2}=\max_{t\in W_{obs}}days\_late_{u,t}.
\]

\(W_{obs}\) là cửa sổ quan sát. Giá trị cao biểu thị đã từng có một lần trễ nghiêm trọng; hướng rủi ro dự kiến tăng.

### (3) `n_missed_12m` — số kỳ bỏ lỡ

\[
x_{u3}=\sum_{t\in W_{obs}}\mathbb 1[status_{u,t}=\texttt{missed}].
\]

Đây là biến đếm số kỳ không thực hiện nghĩa vụ; càng cao, rủi ro dự kiến càng cao.

### (4) `log_inflow` — log dòng tiền vào

\[
x_{u4}=\ln(inflow\_month\_avg_u+1).
\]

Cộng 1 tránh \(\ln 0\). Log giảm độ lệch phải và làm giảm ảnh hưởng của các giá trị tiền tệ cực lớn. Đơn vị tiền phải nhất quán trước khi log.

### (5) `inflow_cv` — hệ số biến thiên dòng tiền

\[
x_{u5}=\frac{SD(inflow_{u,1:12})}{Mean(inflow_{u,1:12})}.
\]

Đại lượng không đơn vị; đo biến động tương đối. Giá trị cao biểu thị dòng tiền thiếu ổn định. Cần xử lý riêng trường hợp trung bình bằng 0.

### (6) `burden_ratio` — tỷ lệ gánh nặng

\[
x_{u6}=\min\left(\frac{obligations_u}{inflow_u+\varepsilon},3\right).
\]

\(\varepsilon>0\) là hằng số kỹ thuật chống chia 0, phải được định nghĩa trong code. Cắt trần ở 3 nhằm hạn chế ngoại lai. Tỷ lệ cao nghĩa là phần dòng tiền đã bị cam kết lớn.

### (7) `buffer_months` — số tháng đệm thanh khoản

\[
x_{u7}=\min\left(\frac{balance\_avg_u}{obligations_u+\varepsilon},12\right).
\]

Đây là proxy số tháng mà số dư trung bình có thể trang trải nghĩa vụ. Giá trị cao dự kiến giảm rủi ro. Trường hợp nghĩa vụ bằng 0 cần quy tắc riêng, không để Inf/NaN.

### (8) `tenure_months` — tuổi tài khoản

Số tháng từ ngày tạo tài khoản đến thời điểm chốt quan sát. Đặc tả xem lịch sử dài hơn là tín hiệu có thêm bằng chứng quan sát. Không dùng tuổi, giới tính hay vùng miền làm biến rủi ro.

### Hướng tác động dự kiến

| Đặc trưng | Khi tăng, rủi ro dự kiến | Giải thích |
|---|---|---|
| `on_time_rate_s` | Giảm | Lịch sử đúng hạn tốt |
| `max_days_late_12m` | Tăng | Có lần trễ nghiêm trọng |
| `n_missed_12m` | Tăng | Nhiều nghĩa vụ bị bỏ lỡ |
| `log_inflow` | Giảm | Dòng tiền vào cao hơn, nếu yếu tố khác giữ nguyên |
| `inflow_cv` | Tăng | Dòng tiền biến động hơn |
| `burden_ratio` | Tăng | Nghĩa vụ chiếm tỷ trọng lớn |
| `buffer_months` | Giảm | Bộ đệm thanh khoản lớn |
| `tenure_months` | Giảm | Lịch sử quan sát dài hơn |

Đây là hướng giả thuyết cần kiểm tra, không phải kết luận nhân quả.

## 1.3. Vector sở thích \(\mathbf z_u\)

\[
\mathbf z_u=
[
\texttt{log\_pref\_c},
\texttt{pref\_duration\_m},
onehot(\texttt{goal}),
\texttt{goal\_horizon\_m},
\texttt{n\_views},
\texttt{n\_saves},
\texttt{save\_rate},
\texttt{avg\_c\_viewed\_log}
].
\]

- `log_pref_c`: log mức góp mong muốn.
- `pref_duration_m`: thời hạn dây mong muốn.
- `goal`: mục tiêu tài chính, one-hot.
- `goal_horizon_m`: thời hạn mục tiêu.
- `n_views`, `n_saves`: số lượt xem và lưu.
- `save_rate`: tỷ lệ lưu trên xem, theo định nghĩa dữ liệu nhất quán.
- `avg_c_viewed_log`: trung bình log mức góp của dây đã xem.

**Tách biệt bắt buộc:** không đưa \(S_u\), \(PD_u\), lịch sử trễ hạn hay đặc trưng rủi ro vào ma trận phân khúc. K-Means phải mô tả nhu cầu/hành vi, không trở thành một bộ phân cụm rủi ro trá hình.

## 1.4. Biến ở cấp dây hụi

| Ký hiệu | Định nghĩa | Đơn vị |
|---|---|---|
| \(g\), `group_id` | ID dây hụi | ID |
| \(c_g\) | Mức góp mỗi kỳ | VNĐ/kỳ |
| \(N_g\) | Số thành viên / phần / kỳ | Người, kỳ |
| \(p_g\) | Độ dài một kỳ | Tháng |
| \(M_g=N_gp_g\) | Tổng thời gian dây | Tháng |
| \(Pot_g=N_gc_g\) | Bát hụi | VNĐ |
| \(k\) | Kỳ nhận hụi | 1…\(N_g\) |
| \(EAD_{g,k}\) | Nghĩa vụ còn lại sau khi nhận ở kỳ k | VNĐ |
| \(o_g\) | Chủ hụi | ID |
| \(S_{o_g}\) | Score chủ hụi | 0–100 |
| `filled` | Số chỗ đã có người | Người |
| `fill_rate` | Tỷ lệ lấp đầy | [0,1] |
| \(T_g,T_{g,k}\) | Ngưỡng tối thiểu chung / theo kỳ | 0–100 |

\[
fill_g=\frac{filled_g}{N_g},\qquad 0\le filled_g\le N_g.
\]

---

# 2. DỮ LIỆU, NHÃN VÀ CHỐNG RÒ RỈ

## 2.1. Các bảng dữ liệu

| Bảng | Nội dung | Vai trò |
|---|---|---|
| `users` | Hồ sơ, tuổi tài khoản, dòng tiền | Hồ sơ cơ sở |
| `payments_monthly` | Lịch sử thanh toán 24 tháng | Feature và nhãn |
| `user_prefs` | Mức góp, thời hạn, mục tiêu | Sở thích |
| `hui_groups` | \(c,N,p\), chỗ trống, chủ hụi | Đặc trưng dây |
| `interactions` | Xem, lưu, tham gia | Hành vi Recommendation |

## 2.2. Cửa sổ thời gian

Đặc tả chia:

\[
W_{obs}=\{1,\ldots,12\},\qquad
W_{label}=\{13,\ldots,24\}.
\]

Tháng 1–12 chỉ dùng tạo đặc trưng. Tháng 13–24 dùng tạo nhãn:

\[
Y_u=
\begin{cases}
1,&\text{vỡ hụi trong cửa sổ kết quả},\\
0,&\text{không vỡ hụi}.
\end{cases}
\]

Quy tắc vỡ hụi mô phỏng (L8): không góp 2 kỳ liên tiếp hoặc trễ quá 60 ngày.

**Chống leakage:** không dùng bất kỳ thông tin tháng 13–24 nào để tạo \(\mathbf x_u\). Nếu feature nhìn thấy tương lai thì AUC có thể cao giả tạo và không phản ánh dự báo thật.

## 2.3. Dữ liệu mô phỏng có biến ẩn và cơ chế sinh lựa chọn

Quy mô dữ liệu mô phỏng `[ĐÃ CHỐT]`: 5.000 người dùng, 150 dây hụi, 24 tháng lịch sử thanh toán (khoảng 120.000 dòng) và khoảng 30.000 tương tác.

### Cơ chế sinh dữ liệu rủi ro (Risk Generator)

Mỗi người dùng \(u\) được gán một nhóm hành vi (`archetype`) và biến rủi ro ẩn \(r_u\) (không đưa vào tập đặc trưng của mô hình):

\[
\text{archetype}_u\sim\mathrm{Cat}(\boldsymbol\pi),\qquad
r_u\mid\text{archetype}_u=a\sim\mathcal N(\mu_a,1),
\]
\[
\ln(\text{inflow}_u)\sim\mathcal N(\mu_{\text{inc}}-0.3r_u,0.5^2),
\]
\[
\Pr(\text{trễ}_{u,t}=1\mid r_u,\text{burden}_u)=
\sigma(\alpha_0+\alpha_1r_u+\alpha_2\text{burden}_u+\varepsilon_t),
\]
\[
\Pr(Y_u=1\mid\tilde{\mathbf x}_u,r_u)=
\sigma\left(\gamma_0+\sum_j\gamma_j\tilde x_{uj}+0.5r_u\right).
\]

Trong đó \(\boldsymbol\pi\) là vector xác suất archetype; \(\mu_a\) là trung bình rủi ro của archetype \(a\); \(\varepsilon_t\) là nhiễu thời gian có phân phối và seed được lưu trong cấu hình; \(\tilde x_{uj}\) là đặc trưng chuẩn hóa tổng hợp **chỉ từ tháng 1–12**. Hằng số \(\gamma_0\) được hiệu chỉnh bằng tìm kiếm số để tỷ lệ vỡ hụi chung xấp xỉ 8%. Hành vi tháng 13–24 được sinh tương thích với nhãn \(Y_u\) (người vỡ hụi có tối thiểu 2 kỳ `missed` liên tiếp hoặc trễ quá 60 ngày), bảo đảm nhãn chỉ quan sát được trong \(W_{label}\). Các hệ số thật \(\gamma_j\), quy ước dấu, tham số phân phối và seed được lưu trong `truth.json` để kiểm chứng dấu hệ số ước lượng.

Tập dữ liệu mô phỏng cài các kịch bản biên: 10% hồ sơ mỏng (`tenure_months` < 3), 5% thiếu `inflow`, và 2% ngoại lai. Trước khi binning/chuẩn hóa áp dụng winsorize ở phân vị p1–p99; các ngưỡng winsorize phải fit trên train và áp dụng nguyên trạng cho validation/test để tránh leakage. Tỷ lệ vỡ hụi phải tăng đơn điệu theo archetype rủi ro (theo thứ tự \(\mu_a\)); nếu không, cần hiệu chỉnh bộ sinh.

### Cơ chế sinh lựa chọn (Choice Generator cho Recommendation)

Để tránh vòng lặp tự khẳng định khi đánh giá thuật toán đề xuất, hành vi tương tác (`view`, `save`, `join`) được sinh từ mô hình lựa chọn rời rạc (Multinomial Logit / Gumbel-max) trên tập ứng viên \(\mathcal C_u\):

\[
\Pr(u\text{ chọn }g\mid\mathcal C_u)=
\frac{\exp(U^*_{ug})}{\sum_{g'\in\mathcal C_u}\exp(U^*_{ug'})}.
\]

Hàm tiện ích ẩn \(U^*_{ug}\) được thiết kế có **dạng hàm khác** hàm xếp hạng \(R(u,g)\) (ví dụ: dạng bậc thang theo ngân sách, cộng nhiễu Gumbel) và lưu tham số vào `choice_truth.json`. Công thức softmax mô tả một lựa chọn đơn trong một lượt quyết định. Để sinh ba sự kiện `view`, `save`, `join` theo phễu, cần mô phỏng thành các bước/lượt có điều kiện (ví dụ `save` chỉ sau `view`, `join` chỉ sau `save` hoặc có xác suất chuyển tiếp riêng), không xem chúng là ba nhãn loại trừ lẫn nhau trong cùng một lượt. Mức góp mong muốn `pref_contribution` được sinh có điều kiện tương quan với `inflow` trong không gian log-log, với nhiễu chuẩn có độ lệch chuẩn 0.3, thay vì sinh độc lập. Dải cấu hình dây: \(c\in\{100k,200k,500k,1tr,2tr,5tr\}\), \(N\in\{6,10,12,15,20,24\}\), \(p\in\{0.5,1\}\) tháng.

> **Lưu ý về tính khái quát:** Kết quả tốt trên dữ liệu mô phỏng chứng minh mô hình khôi phục đúng cơ chế sinh và vượt baseline trong môi trường kiểm soát, không tự động chứng minh hiệu quả trên hành vi người dùng thật.

## 2.4. Chia tập

\[
Train:Valid:Test=60:20:20.
\]

Chia phân tầng theo nhãn, `random_state=42`. Train để fit binning và model; validation để chọn siêu tham số, calibration và hiệu chỉnh chính sách; test được khóa đến đánh giá cuối. Không dùng test để lựa chọn tham số rồi báo lại test như kết quả độc lập.

---

# 3. THUẬT TOÁN A — ƯỚC LƯỢNG PD VÀ HỤI SCORE

## 3.1. Mục tiêu

\[
PD_u=P(Y_u=1\mid\mathbf x_u).
\]

PD là xác suất vỡ hụi trong 12 tháng. Vì PD đi trực tiếp vào Expected Loss, mô hình phải vừa phân biệt được rủi ro vừa được hiệu chỉnh xác suất.

## 3.2. Logistic Regression trên đặc trưng WoE

Để đồng bộ dấu với quy ước WoE (Mục 3.3) và công thức Scorecard (Mục 3.7), mô hình được phát biểu theo xác suất **không vỡ hụi (Good)** \(1-PD_u\), tức log-odds tốt/xấu:

\[
1-PD_u=\sigma\left(\beta_0+\sum_{j=1}^m\beta_jWoE_j(x_{uj})\right),\quad \sigma(t)=\frac{1}{1+e^{-t}},
\]
\[
\ln\frac{1-PD_u}{PD_u}=\beta_0+\sum_{j=1}^m\beta_jWoE_j(x_{uj}),\qquad
PD_u=\frac{1}{1+\exp(\beta_0+\sum_j\beta_jWoE_j(x_{uj}))}.
\]

- \(\beta_0\): intercept của log-odds tốt/xấu.
- \(\beta_j\): hệ số đặc trưng \(j\).
- \(m\): số đặc trưng sau sàng lọc IV và tương quan.
- \(WoE_j(x_{uj})\): WoE của bin chứa giá trị đặc trưng.

**Vì sao chọn Logistic Regression trên WoE?** Đầu ra xác suất thuộc \((0,1)\), phù hợp Expected Loss; hệ số tuyến tính trên log-odds dễ kiểm tra với `truth.json`; WoE tạo scorecard cộng điểm; mô hình dễ kiểm toán; L2 hạn chế hệ số cực đoan và overfit.

## 3.3. WoE — Weight of Evidence

Quy ước `[ĐÃ CHỐT]`: **Good:** \(Y=0\), không vỡ hụi trong \(W_{label}\); **Bad:** \(Y=1\), vỡ hụi trong \(W_{label}\).

\[
WoE_{j,b}=\ln\left(\frac{G_b/G}{B_b/B}\right)=\ln\frac{\%good_b}{\%bad_b},
\]

với \(G_b,B_b\) là số hồ sơ good/bad trong bin \(b\), \(G,B\) là tổng số good/bad trên train (cộng smoothing khi tử/mẫu bằng 0). Với quy ước này, bin an toàn hơn có WoE dương hơn.

Mỗi biến liên tục chia 3–6 bin đơn điệu (ưu tiên `optbinning.OptimalBinning(monotonic_trend="auto_asc_desc")`, có bin missing riêng). Hướng tăng/giảm phải phù hợp quan hệ quan sát và nghiệp vụ; không mặc định mọi biến tăng theo giá trị thô.

### Information Value

\[
IV_j=\sum_b(\%good_b-\%bad_b)WoE_{j,b}.
\]

Vùng sàng lọc tham khảo: \(0.02\le IV_j\le0.5\). IV thấp thường yếu tín hiệu; IV quá cao cần rà leakage/overfit. Lọc đa cộng tuyến khi \(|\rho|>0.7\), ưu tiên IV cao hoặc dễ giải thích.

## 3.4. Logistic Regression có L2 và quy ước dấu khi lập trình

Huấn luyện `LogisticRegression(C, penalty="l2")` trên đặc trưng WoE; chọn \(C\) bằng 5-fold CV theo AUC trên train. Trong scikit-learn, \(C\) càng nhỏ thì regularization càng mạnh. Baseline `[ĐÃ CHỐT]`: `Pipeline(StandardScaler, LogisticRegression)` trên đặc trưng thô chưa binning.

**Đối chiếu dấu với `truth.json` ở hai mức tương đương:** `truth.json` lưu \(\gamma_j\) trên đặc trưng thô chuẩn hóa \(\tilde x_{uj}\), dự báo rủi ro \(Y=1\) (vỡ hụi). (a) Với baseline Logistic Regression trên đặc trưng thô và nhãn \(Y=1\) là Bad, kiểm tra \(\operatorname{sign}(\hat\beta_j^{raw})=\operatorname{sign}(\gamma_j)\). (b) Với WoE Scorecard, \(\tilde\beta_j\) là hệ số log-odds Good/Bad; chiều tác động hiệu dụng của biến thô lên rủi ro được kiểm tra bằng \(\operatorname{sign}(-\tilde\beta_j\cdot\operatorname{sign}(\Delta WoE_j/\Delta x_j))=\operatorname{sign}(\gamma_j)\). Tương đương, khi \(x_j\) tăng, điểm thành phần `points_{j,b}` phải biến thiên ngược chiều với \(\gamma_j\), theo chiều đơn điệu của ánh xạ WoE đã học. Dấu WoE theo từng bin phải được xác định từ bảng binning thực tế; không áp đặt \(\beta_j>0\) cho mọi biến nếu chiều WoE khác nhau. Khi dùng scikit-learn với `y=1` là Bad trên mô hình WoE, \(\beta_0=-\beta_0^{sk},\ \beta_j=-\beta_j^{sk}\) để chuyển sang quy ước log-odds Good/Bad. Với baseline thô, không đổi dấu: so trực tiếp hệ số ước lượng với \(\gamma_j\). Sai khác dấu là tín hiệu cần điều tra binning, đa cộng tuyến, regularization, cỡ mẫu và seed; không ép dấu máy móc.

## 3.5. Hiệu chỉnh xác suất (Calibration)

AUC cao chỉ phản ánh xếp hạng, không bảo đảm xác suất khớp tần suất vỡ hụi. Vì \(PD_u\) đi vào Expected Loss, calibration phải đánh giá/fit trên validation.

- Đánh giá bằng reliability curve 10 bin, Brier score và ECE.
- Nếu lệch, ưu tiên Platt/sigmoid calibration. Viết phép biến đổi theo log-odds tốt/xấu:
  \[
  \ln\frac{1-PD_u^{cal}}{PD_u^{cal}}=a\ln\frac{1-PD_u^{raw}}{PD_u^{raw}}+b,\quad a>0.
  \]
  Khi đó scorecard vẫn cộng điểm với \(\tilde\beta_0=a\beta_0+b\), \(\tilde\beta_j=a\beta_j\). Nếu thư viện fit sigmoid theo chiều xác suất Bad, phải đổi dấu/intercept đúng quy ước trước khi dùng; không chép thẳng hệ số thư viện. Tính phân rã cộng điểm được bảo toàn chính xác chỉ khi calibration affine theo log-odds và \(a>0\).
- Isotonic chỉ đối chiếu khi validation đủ lớn vì dễ overfit mẫu nhỏ; hàm bậc thang phi tuyến không biểu diễn chính xác bằng scorecard cộng điểm tuyến tính. Cấu hình chính dùng Platt nếu cần calibration.

## 3.6. Chuyển PD thành Hụi Score

Odds tốt/xấu: \(odds_u=(1-PD_u)/PD_u\).

\[
\boxed{S_u^{raw}=A+\frac{PDO}{\ln2}\ln\frac{odds_u}{odds_0},\qquad S_u=\operatorname{clip}(\operatorname{round}(S_u^{raw}),0,100)}
\]

Tham số `[ĐÃ CHỐT]`: \(A=60\) là điểm neo; \(odds_0=20\), tương ứng \(PD_0=1/21\approx4.7619\%\); \(PDO=10\) là số điểm tăng khi odds tốt/xấu tăng gấp đôi. Vì \(\ln(2)\) tăng thêm khi odds gấp đôi, Score tăng đúng PDO.

\[
\boxed{PD(S)=\frac{1}{1+odds_0e^{(S-A)\ln2/PDO}}}
\]

| \(PD_u\) 12 tháng | 1% | 2% | 5% | 10% | 20% | 30% |
|---|---:|---:|---:|---:|---:|---:|
| Score chính xác | 83,07 | 72,93 | 59,26 | 48,48 | 36,78 | 29,00 |
| **Score làm tròn** | **83** | **73** | **59** | **48** | **37** | **29** |

## 3.7. Scorecard phân rã điểm và giải thích

Gọi \((\tilde\beta_0,\tilde\beta_1,\dots,\tilde\beta_m)\) là hệ số log-odds tốt/xấu sau Platt (nếu không calibration thì bằng hệ số gốc). Phân bổ intercept và hằng số thang đo đều cho \(m\) đặc trưng:

\[
points_{j,b}=\frac{PDO}{\ln2}\left(\tilde\beta_jWoE_{j,b}+\frac{\tilde\beta_0}{m}\right)+\frac{A-\frac{PDO}{\ln2}\ln odds_0}{m}.
\]

\[
\boxed{S_u^{raw}=\sum_{j=1}^m points_{j,b_j(u)},\qquad S_u=\operatorname{clip}(\operatorname{round}(S_u^{raw}),0,100)}
\]

Trong đó \(b_j(u)\) là bin của người dùng ở đặc trưng \(j\). Cộng điểm ở dạng số thực rồi mới làm tròn và clip; nếu UI hiển thị điểm thành phần nguyên, phải có quy tắc phân bổ phần dư để tổng hiển thị khớp Score.

### Mã lý do và gợi ý cải thiện

\[
LossPoints_{u,j}=\max_b points_{j,b}-points_{j,b_j(u)},\qquad
\Delta S_{u,j}=S_u^{(j\rightarrow b_{better})}-S_u.
\]

Chọn 3 đặc trưng có `LossPoints` lớn nhất làm mã lý do. Chỉ gợi ý thay đổi có thể thực hiện bằng hành vi (đóng đúng hạn, giảm gánh nặng, tăng bộ đệm thanh khoản); không dùng thuộc tính bất biến. Tính \(\Delta S\) trực tiếp từ `scorecard.json`.

---

# 4. THUẬT TOÁN A — EAD, EXPECTED LOSS VÀ NGƯỠNG TỐI THIỂU

## 4.1. EAD theo kỳ nhận

\[
\boxed{EAD_{g,k}=c_g(N_g-k)}
\]

Trong đó:
- \(c_g\): tiền góp mỗi kỳ;
- \(N_g\): tổng số kỳ;
- \(k\): kỳ nhận;
- \(N_g-k\): số kỳ còn phải góp sau khi nhận.

Trường hợp xấu nhất:

\[
EAD_g=EAD_{g,1}=c_g(N_g-1).
\]

EAD được chọn thay cho bát hụi \(N_gc_g\) vì nó biểu diễn nghĩa vụ còn lại sau khi đã nhận. Đây là proxy giản lược; chưa mô hình hóa đầy đủ dòng tiền, thu hồi, nộp thay, tương quan vỡ hụi hay tranh chấp.

## 4.2. Expected Loss

\[
\boxed{EL=PD\times EAD\times LGD}
\]

- \(PD\): xác suất vỡ nghĩa vụ trong chân trời xét.
- \(EAD\): số tiền phơi nhiễm.
- \(LGD\): tỷ lệ tổn thất không thu hồi được, [0,1].
- \(EL\): tổn thất kỳ vọng, VNĐ.

Ví dụ minh họa: \(PD=0.05\), \(EAD=10,000,000\), \(LGD=0.6\) thì \(EL=300,000\) VNĐ.

**Vì sao dùng tích này?** Nó tách ba nguồn rủi ro: xác suất xảy ra, quy mô tiền chịu rủi ro và tỷ lệ mất mát sau thu hồi. Người có PD thấp vẫn có thể không phù hợp với EAD lớn; dây nhỏ có thể chịu PD cao hơn trong cùng ngân sách.

## 4.3. Ngân sách tổn thất \(B_0\)

Chính sách yêu cầu:

\[
EL\le B_0.
\]

Suy ra:

\[
PD\le\frac{B_0}{EAD_gLGD}.
\]

Đặc tả bổ sung trần xác suất:

\[
\boxed{
PD_g^{max}=
\min\left(PD_{cap},\frac{B_0}{EAD_gLGD}\right)
}
\]

- \(B_0\): ngân sách tổn thất kỳ vọng tối đa mỗi chỗ.
- \(PD_{cap}\): trần xác suất độc lập.
- `min`: lấy giới hạn nghiêm ngặt hơn.

PD cap cần thiết vì khi EAD rất nhỏ, tỷ số ngân sách / phơi nhiễm có thể rất lớn; cap ngăn chính sách chấp nhận xác suất quá cao.

**Giá trị đã chốt** (`policy.yaml` v1.1.0): \(B_0=300.000\) VNĐ; \(LGD=0{,}6\); \(PD_{cap}=30\%\); \(T_{min}=35\); \(T_{max}=90\). Lý do chọn từng giá trị và hệ quả kiểm được: **§16.3**. Lưu ý: \(B_0\) và LGD chỉ tác động qua tỷ số \(B_0/LGD\). Nhân đôi \(B_0\) làm cả bảng ngưỡng giảm ≈ PDO = 10 điểm.

## 4.4. Quy đổi chân trời bằng hazard không đổi

Risk Model dự báo PD 12 tháng, còn dây có thời hạn:

\[
M_g=N_gp_g\quad\text{(tháng)}.
\]

Gọi \(h_g\) là hazard tháng không đổi. Xác suất sống sót mỗi tháng là \(1-h_g\); qua \(M_g\) tháng là \((1-h_g)^{M_g}\). Do đó:

\[
PD_g^{max}=1-(1-h_g)^{M_g}.
\]

Giải ra:

\[
\boxed{h_g=1-(1-PD_g^{max})^{1/M_g}}.
\]

Quy về 12 tháng:

\[
\boxed{PD_{12,g}^{max}=1-(1-h_g)^{12}
=1-(1-PD_g^{max})^{12/M_g}}.
\]

**Vì sao hazard?** Cho phép so sánh dây 6, 12 hoặc 24 tháng trên cùng chân trời PD 12 tháng, có công thức đóng và không cần huấn luyện một model riêng cho mỗi thời hạn.

**Giới hạn:** hazard không đổi nghĩa là xác suất có điều kiện mỗi tháng không thay đổi. Thực tế rủi ro có thể tăng/giảm theo thời gian, kỳ nhận, mùa vụ, cú sốc thu nhập hoặc vỡ hụi của người khác. Đây là giả thiết đơn giản hóa có chủ đích của công thức. Lý do chọn: chỉ cần một tham số (\(M_g\)) để quy mọi dây về cùng chân trời 12 tháng của nhãn, và ngưỡng vẫn tăng đúng chiều theo độ dài dây (§16.10).

## 4.5. Ngưỡng Score của dây

\[
\boxed{
T_g^{raw}=S(PD_{12,g}^{max}),\qquad
T_g=\operatorname{clip}(\operatorname{round}(T_g^{raw}),T_{min},T_{max})
}
\]

Do \(PD(S)\) giảm khi Score tăng:
- EAD lớn hơn → PD tối đa được phép nhỏ hơn;
- PD tối đa nhỏ hơn → Score tối thiểu cao hơn;
- dây dài hơn có thể tạo rủi ro tích lũy lớn hơn theo công thức hazard;
- \(T_{min}\) ngăn ngưỡng quá thấp;
- \(T_{max}\) giới hạn ngưỡng hiển thị.

Phải phân biệt:
- \(T_g^{raw}=S(PD_{12,g}^{max})\): ngưỡng liên tục trước khi làm tròn/kẹp;
- \(T_g=\operatorname{clip}(\operatorname{round}(T_g^{raw}),T_{min},T_{max})\): ngưỡng nguyên dùng cho Eligibility/UI.

Luật chặn niêm yết kiểm tra trên giá trị thô liên tục: nếu \(T_g^{raw}>T_{max}\), đặc tả yêu cầu **không cho niêm yết** (không dùng giá trị sau làm tròn hoặc sau kẹp để bỏ qua điều kiện này) và gợi ý giảm mức góp / quy mô. Không được hiểu việc kẹp về 90 là tự động làm dây quá rủi ro trở nên an toàn.

## 4.6. Ngưỡng theo kỳ nhận và nghiệm biên kỳ cuối

\[
PD_{g,k}^{max}=\begin{cases}
\min\left(PD_{cap},\dfrac{B_0}{EAD_{g,k}LGD}\right),&k<N_g\ (EAD_{g,k}>0),\\[6pt]
PD_{cap},&k=N_g\ (EAD_{g,N_g}=0).
\end{cases}
\]

Khi \(EAD\to0^+\), \(B_0/(EAD\cdot LGD)\to+\infty\) với \(B_0,LGD>0\), nên giới hạn của hàm min bằng \(PD_{cap}\). Nhánh biên tránh chia 0 và giữ hàm liên tục, không giảm theo \(k\).

Giả định hazard tháng không đổi trong thời hạn \(M_g=N_gp_g\):
\[
h_{g,k}=1-(1-PD_{g,k}^{max})^{1/M_g},\quad
PD_{12,g,k}^{max}=1-(1-h_{g,k})^{12}.
\]
\[
\boxed{T_{g,k}=\operatorname{clip}\left(\operatorname{round}(S(PD_{12,g,k}^{max})),T_{min},T_{max}\right)}
\]

Khi \(k\) tăng, EAD giảm, \(PD^{max}\) không giảm; vì Score giảm theo PD, \(T_{g,k}\) không tăng. Vì vậy người có điểm thấp hơn ngưỡng kỳ đầu có thể đủ điều kiện ở kỳ nhận muộn.

## 4.7. Bảng ví dụ ngưỡng (đã kiểm chứng bằng công thức đóng)

Với tham số `[ĐÃ CHỐT]` (§16.3; khớp `huiscore/threshold.py`, đối chiếu JS ↔ Python 300/300 ca): \(B_0=300.000\) VNĐ, \(LGD=0.6\), \(PD_{cap}=30\%\), \(T_{min}=35\), \(T_{max}=90\), \(p_g=1\) tháng, làm tròn số nguyên:

| Góp/kỳ \(c_g\) | Số kỳ \(N_g\) | \(EAD_g\) | \(PD_{12,g}^{max}\) | \(T_g^{raw}\) | \(T_g\) sau kẹp | Trạng thái |
|---:|---:|---:|---:|---:|---:|---|
| 200.000 | 6 | 1,0 triệu | 51,00% | 16,20 | **35** (sàn) | Hợp lệ |
| 500.000 | 12 | 5,5 triệu | 9,09% | 50,00 | **50** | Hợp lệ |
| 1.000.000 | 12 | 11,0 triệu | 4,55% | 60,70 | **61** | Hợp lệ |
| 2.000.000 | 12 | 22,0 triệu | 2,27% | 71,04 | **71** | Hợp lệ |
| 5.000.000 | 12 | 55,0 triệu | 0,91% | 84,46 | **84** | Hợp lệ |
| 2.000.000 | 24 | 46,0 triệu | 0,55% | 91,90 | **90** (trần) | **Chặn niêm yết** (\(T_g^{raw}>90\)) |

Dây 2.000.000 VNĐ × 12 kỳ, \(p_g=1\), có dãy ngưỡng theo \(k=1,\ldots,12\), với nhánh biên \(EAD_{g,12}=0\):
\[
T_{g,1:12}=(71,70,68,66,64,62,59,56,51,45,35,35).
\]

## 4.8. Hàm ngược mức góp tối đa \(c^{max}(S,N,p)\)

Với Score nguyên \(S\), cấu trúc \((N,p)\), thời hạn \(M=Np\), khi tính mức góp tối đa cho màn tạo dây/gợi ý dây được phép niêm yết:
1. Nếu \(S<T_{min}\), trả \(c^{max}=0\).
2. Nếu \(S\ge T_{min}\), đặt điểm hiệu dụng \(S_{eff}=\min(S,T_{max})\), rồi tính:
\[
PD_M=1-(1-PD(S_{eff}))^{M/12}.
\]
3. Nếu \(PD_M>PD_{cap}\) hoặc \(N\le1\), trả \(c^{max}=0\). Ngược lại:
\[
\boxed{c^{max}(S,N,p)=\frac{B_0}{PD_M\cdot LGD\cdot(N-1)}}.
\]

Việc kẹp \(S_{eff}\) bảo đảm không dùng điểm cao hơn trần niêm yết để suy ra mức góp quá lớn; Eligibility và luật chặn niêm yết vẫn kiểm tra riêng \(T_g^{raw}>T_{max}\). Mở rộng kỳ nhận \(k<N\): thay \(N-1\) bằng \(N-k\). Hàm phụ thuộc đồng thời \((S,N,p)\), không phải hằng số chỉ phụ thuộc người dùng; dùng cho màn tạo dây và lọc nhanh theo kỳ 1.

## 4.9. Hiệu chỉnh \(B_0\) và backtest

> **Trạng thái bản cuối:** chưa chạy lưới \(B_0\) trong bản nộp. \(B_0 = 300.000\) đ được chốt theo lập luận độ phủ ngưỡng ở §16.3. Quy trình dưới đây là bước hiệu chỉnh tiếp theo khi mở rộng (`docs/EXTENSIONS.md`, X5).

Đặc tả đặt mục tiêu nội bộ:
- người dùng trung vị đủ điều kiện với khoảng 40–60% số dây;
- tổn thất trung bình mỗi chỗ không vượt \(B_0\).

\[
\widehat{Loss}_{seat}=
\frac{1}{|\mathcal P|}
\sum_{(u,g,k)\in\mathcal P}
\mathbb 1[default_u]c_g(N_g-k)LGD.
\]

\(\mathcal P\) là tập ghép cặp người–dây–kỳ nhận. So sánh không lọc và có Eligibility. Grid search \(B_0\in\{100k,\ldots,1tr\}\), kiểm tra độ nhạy theo \(LGD\) và \(PD_{cap}\).

Để tránh lạc quan, chọn \(B_0\) trên validation; test chỉ dùng đánh giá cuối.

---

# 5. ELIGIBILITY ENGINE — QUYẾT ĐỊNH ĐỦ ĐIỀU KIỆN

## 5.1. Đầu ra

\[
E(u,g,k)\in
\{\texttt{ELIGIBLE},\texttt{NOT\_ELIGIBLE},\texttt{REVIEW\_REQUIRED}\}.
\]

Hàm trả thêm `reasons[]`, `gap`, `score`, `threshold`.

## 5.2. Năm luật theo thứ tự

**Luật 1 — Dây đang mở, còn chỗ và chưa tham gia.** Người dùng phải chưa là thành viên của dây đó; backend áp dụng khóa duy nhất `(user_id, group_id)` để ngăn gửi yêu cầu tham gia trùng lặp. Không đạt: `NOT_ELIGIBLE`, mã `CLOSED`, `FULL` hoặc `ALREADY_JOINED`.

**Luật 2 — Giới hạn số dây.**

\[
active\_groups_u<3.
\]

Không đạt: `NOT_ELIGIBLE`, mã `MAX_GROUPS`.

**Luật 3 — Khả năng chi trả.**

\[
\boxed{
\frac{
\text{nghĩa vụ hiện có}
+\sum\text{góp hụi/tháng hiện tại}
+c_g/p_g
}{
\text{dòng tiền vào/tháng}
}
\le0.30
}
\]

Không đạt: `NOT_ELIGIBLE`, mã `AFFORDABILITY`.

Tử số là tổng nghĩa vụ sau khi tham gia; mẫu số là dòng tiền vào tháng. \(c_g/p_g\) là tiền góp quy đổi tháng nếu \(p_g\) có đơn vị tháng/kỳ. Mọi thành phần phải cùng đơn vị VNĐ/tháng. Mốc 30% là policy nội bộ MVP, không phải hằng số phổ quát.

**Luật 4 — Hồ sơ mỏng.**

\[
tenure\_months<3
\quad\text{hoặc}\quad
n^{payment\_periods}<3.
\]

Nếu hồ sơ mỏng **và** \(T_{g,k}>50\), trả `REVIEW_REQUIRED`, mã `THIN_FILE`. REVIEW biểu thị thiếu bằng chứng đủ mạnh để tự động quyết định với dây có ngưỡng cao; không phải kết luận người dùng vỡ nợ.

**Luật 5 — Score.**

\[
S_u\ge T_{g,k}.
\]

Đạt: `ELIGIBLE`. Không đạt: `NOT_ELIGIBLE`, mã `SCORE_BELOW`, khoảng thiếu:

\[
gap=T_{g,k}-S_u.
\]

Biên bằng nhau được xem là đạt: \(S=T\Rightarrow ELIGIBLE\); \(S=T-1\Rightarrow NOT\_ELIGIBLE\).

Các luật được kiểm tra theo thứ tự, dừng ở luật đầu tiên không đạt. Điều này tạo quyết định tất định và mã lý do chính rõ ràng.

## 5.3. Chủ hụi và dây gần đủ

Chủ hụi nhận bát đầu tiên theo thỏa thuận mặc định, nên:

\[
S_{o_g}\ge T_{g,1}=T_g.
\]

Nếu ngưỡng thô vượt \(T_{max}\), không cho niêm yết và gợi ý mức góp tối đa.

Near-miss chỉ gồm dây trượt duy nhất luật `SCORE_BELOW` với gap ≤ 10 điểm; hiển thị riêng có khóa. Mỗi dây near-miss hiển thị kèm ngưỡng \(T_{g,k}\) tại kỳ nhận muộn nhất còn trống mà người dùng có thể tham gia (nếu tồn tại kỳ như vậy). Near-miss không phải quyền tham gia và không được đưa vào Top-K chính.

---

# 6. THUẬT TOÁN B — K-MEANS PHÂN KHÚC NHU CẦU

## 6.1. Vai trò

K-Means được dùng đúng ba việc:
1. Persona / nhãn nhóm nhu cầu.
2. Bộ trọng số mặc định \(\mathbf w_s\) của Recommendation.
3. Prior phổ biến theo phân khúc \(f_{seg}\) cho cold-start.

Không dùng K-Means để dự báo rủi ro.

## 6.2. Ma trận đặc trưng

\[
X_{seg}\in\mathbb R^{n\times d}
\]

được tạo từ \(\mathbf z_u\):
- log-transform biến tiền;
- StandardScaler; cân nhắc RobustScaler nếu còn ngoại lai;
- one-hot `goal`;
- nhân one-hot với \(1/\sqrt{L}\), \(L\) là số mức;
- không đưa \(S_u\) vào.

K-Means dùng khoảng cách Euclid nên cần chuẩn hóa: nếu không, biến tiền có thang lớn sẽ lấn át các biến [0,1]. Log-space khiến khác biệt tương đối giữa các mức góp có ý nghĩa hơn.

## 6.3. Hàm mục tiêu

\[
\boxed{
\min_{\{C_k\}_{k=1}^{K}}
\sum_{k=1}^{K}\sum_{\mathbf x_i\in C_k}
\|\mathbf x_i-\boldsymbol\mu_k\|_2^2
}
\]

- \(K\): số cụm.
- \(C_k\): cụm thứ \(k\).
- \(\boldsymbol\mu_k\): tâm cụm.
- \(\mathbf x_i\): vector sở thích đã chuẩn hóa.

Mục tiêu giảm tổng bình phương khoảng cách trong cụm để người cùng cụm có sở thích tương đối giống nhau.

## 6.4. Chọn K và kiểm tra ổn định

Đặc tả thử \(K\in\{3,4,5,6\}\), `n_init=20`, `random_state=42`. Chọn K dựa trên:
- Elbow / inertia;
- silhouette;
- khả năng diễn giải persona.

\[
silhouette(i)=\frac{b(i)-a(i)}{\max(a(i),b(i))},
\]

với \(a(i)\) là khoảng cách trung bình đến điểm trong cụm mình; \(b(i)\) là khoảng cách trung bình nhỏ nhất đến cụm khác.

Bootstrap 10 lần; mục tiêu ARI ≥ 0.8. Sau khi chọn cụm, profiling bằng median ở đơn vị gốc và đặt tên sau khi xem dữ liệu. Không đặt tên trước rồi ép dữ liệu theo tên.

---

# 7. THUẬT TOÁN B — RECOMMENDATION

## 7.1. Nguyên tắc kiến trúc

\[
\boxed{\text{Eligibility trước}\rightarrow\text{Recommendation sau}}
\]

Recommendation chỉ xếp hạng dây đã đủ điều kiện. Không một điểm phù hợp cao nào được phép ghi đè điều kiện an toàn.

## 7.2. Tập ứng viên

Ở chế độ mặc định (ngưỡng chung \(T_g=T_{g,1}\)):
\[
\mathcal G_u^{elig}=\left\{g\in\mathcal G:E(u,g)=\texttt{ELIGIBLE}\ \land\ c_g\le c^{max}(S_u,N_g,p_g)\right\}.
\]

Điều kiện \(c_g\le c^{max}(S_u,N_g,p_g)\) là lọc sơ bộ tương đương với ngân sách tổn thất \(PD_M(S_u)c_g(N_g-1)LGD\le B_0\), khi \(S_u\ge T_{min}\), \(PD_M\le PD_{cap}\), \(N_g>1\), \(LGD>0\), và trước khi xét biên kẹp/làm tròn. Quyết định cuối cùng vẫn dựa trên `E(u,g) == ELIGIBLE`; cmax không thay thế năm luật Eligibility.

> **Khi bật chọn kỳ nhận \(k>1\):** Không dùng \(c^{max}(S_u,N_g,p_g)\) tính cho kỳ 1 để lọc cứng trước `eligibility(u,g,slot=k)`, vì có thể loại nhầm dây đủ điều kiện ở kỳ muộn. Khi đó tập ứng viên là \(\mathcal G_u^{elig}=\{(g,k):E(u,g,k)=\texttt{ELIGIBLE}\}\).

## 7.3. Hàm phù hợp tổng hợp

\[
\boxed{
R(u,g)=\sum_jw_{s(u),j}f_j(u,g)
}
\]

với:

\[
f_j\in[0,1],\quad w_{s,j}\ge0,\quad\sum_jw_{s,j}=1.
\]

\(R\in[0,1]\) là điểm xếp hạng, **không phải xác suất tham gia**.

## 7.4. Sáu thành phần phù hợp

### (1) Mức góp

\[
\boxed{
f_{amt}=
\exp\left(
-\frac{(\ln c_g-\ln c_u^{pref})^2}{2\sigma_a^2}
\right),\quad\sigma_a=\ln2
}
\]

Log-space đo chênh lệch tương đối. Gaussian bằng 1 khi mức góp khớp, giảm dần khi lệch xa, luôn thuộc (0,1]. \(\sigma_a=\ln2\): người dùng coi mức góp gấp đôi hoặc bằng một nửa mong muốn là "lệch một bậc" (điểm thành phần còn \(e^{-1/2}\approx0{,}61\)). Thành phần này thuộc thiết kế đầy đủ, chưa dùng trong bản rút gọn (§16.7).

### (2) Thời hạn

\[
\boxed{
f_{dur}=
\exp\left(
-\frac{(M_g-D_u^{pref})^2}{2\sigma_d^2}
\right),\quad\sigma_d=4\text{ tháng}
}
\]

Hàm đối xứng vì thời hạn quá ngắn hoặc quá dài đều có thể không phù hợp. \(\sigma_d\) điều khiển tốc độ giảm khi lệch thời hạn.

### (3) Mục tiêu

\[
\boxed{
f_{goal}=
\exp\left(-\frac{\max(0,M_g-H_u)}{\tau}\right),
\quad\tau=3
}
\]

Chỉ phạt khi dây kết thúc muộn hơn mốc mục tiêu. Dây kết thúc sớm không bị phạt. Đây là hàm bất đối xứng có chủ đích vì \(H_u\) được hiểu như hạn chót.

### (4) Biên an toàn

\[
\boxed{
f_{safe}=\sigma\left(\frac{S_u-T_g}{5}\right)
}
\]

Chia 5 điều chỉnh độ nhạy sigmoid theo chênh lệch Score. Nếu \(S=T\), thành phần bằng 0.5; Score dư càng lớn thì thành phần tiến gần 1.

**Nhất quán kỳ nhận:** nếu Eligibility xét \(T_{g,k}\), \(f_{safe}\) nên dùng chính \(T_{g,k}\), không dùng \(T_g\) trường hợp xấu nhất một cách không nhất quán.

### (5) Chất lượng dây

\[
\boxed{
f_{qual}=
clip\left(
0.5\frac{S_{o_g}-T_g}{100-T_g}
+0.5fill_g,\ 0,\ 1
\right)
}
\]

Hai thành phần có trọng số bằng nhau:
- chủ hụi vượt ngưỡng bao nhiêu;
- tỷ lệ lấp đầy dây.

Kẹp [0,1] để cùng thang với các thành phần khác. \(T_{max}=90\) làm mẫu số \(100-T_g\) dương. Fill rate là tín hiệu hoàn thiện / khả thi vận hành, không phải xác suất an toàn tín dụng.

### (6) Prior phân khúc

\[
\boxed{
f_{seg}=
\frac{\#join_{s,b(g)}+1}{\#join_s+|B|}
}
\]

- \(s=s(u)\): phân khúc.
- \(b(g)\): bucket loại dây.
- \(\#join_{s,b(g)}\): lượt tham gia loại dây đó trong phân khúc.
- \(\#join_s\): tổng lượt tham gia trong phân khúc.
- \(|B|\): số bucket.

Cộng 1 và \(|B|\) là Laplace smoothing, tránh xác suất 0 ở bucket chưa có quan sát và ổn định hơn với dữ liệu thưa. Cần chốt định nghĩa bucket, cửa sổ thống kê và mẫu số.

> **Lưu ý thang đo của \(f_{seg}\):** Vì \(f_{seg}\) là phân phối xác suất có tổng bằng 1 trên \(|B|\) bucket, giá trị thường nhỏ hơn 5 thành phần còn lại khi \(|B|\) lớn. Trên validation, kiểm tra nên giữ nguyên hay chuẩn hóa về \([0,1]\) bằng cách chia cho \(\max_{b\in B}f_{seg}(s,b)\). Nếu chuẩn hóa, dùng thống nhất ở huấn luyện và suy luận; đây là thay đổi định nghĩa feature, không phải biến đổi trung tính.

## 7.5. Trọng số theo phân khúc

\[
\mathbf w_s=(w_{s,amt},w_{s,dur},w_{s,goal},w_{s,safe},w_{s,qual},w_{s,seg})
\]

với \(w_{s,j}\ge0\) và tổng bằng 1. Nhóm chưa chốt bộ số cụ thể trong đặc tả; trọng số được tinh chỉnh bằng grid search trên simplex bước 0.1 để tối đa NDCG@5 trên validation. Ví dụ nhóm thận trọng có thể đặt \(w_{safe}\) cao hơn, nhưng không được biến ví dụ thành trọng số chính thức.

Grid bước 0.1 hữu hạn, dễ tái lập, phù hợp MVP; đổi lại có thể bỏ lỡ nghiệm tối ưu nằm giữa các điểm lưới.

Không dùng Collaborative Filtering vì dữ liệu tương tác mô phỏng thưa và cold-start cao; content-based tận dụng được sở thích và thuộc tính dây, đồng thời giải thích trực tiếp được.

---

# 8. MMR — ĐA DẠNG HÓA TOP-K

Nếu chỉ sort theo \(R(u,g)\), Top-5 có thể toàn dây giống nhau. MMR cân bằng độ phù hợp và mức mới lạ:

\[
\boxed{
g^*=\arg\max_{g\in\mathcal C\setminus\mathcal L}
\left[
\lambda R(u,g)-(1-\lambda)
\max_{g'\in\mathcal L}sim(g,g')
\right],\quad\lambda=0.7
}
\]

- \(\mathcal C\): ứng viên đủ điều kiện.
- \(\mathcal L\): dây đã chọn vào danh sách.
- \(R(u,g)\): relevance.
- \(sim(g,g')\): độ giống dây.
- \(\lambda=0.7\): ưu tiên relevance nhưng vẫn phạt trùng lặp.

Similarity theo đặc tả:
- 1 nếu cùng bucket mức góp và thời hạn;
- 0.5 nếu trùng một trong hai;
- 0 nếu không trùng bucket nào.

Khi \(\mathcal L\) rỗng, max trên tập rỗng chưa xác định; vòng đầu phải chọn ứng viên có \(R\) cao nhất. Từ vòng hai mới áp dụng penalty.

Mỗi dây được giải thích bằng hai thành phần có đóng góp \(w_jf_j\) lớn nhất. Bất biến bắt buộc:

\[
\forall g\in TopK(u),\quad E(u,g)=\texttt{ELIGIBLE}.
\]

---

# 9. KIẾN TRÚC TỔNG THỂ

```mermaid
flowchart TD
  A[Hồ sơ và lịch sử thanh toán] --> B[Risk features]
  B --> C[WoE binning]
  C --> D[Logistic Regression]
  D --> E[PD 12 tháng]
  E --> F[Calibration]
  F --> G[Hụi Score]

  H[c, N, p, kỳ nhận k] --> I[EAD]
  I --> J[Expected Loss và B0]
  J --> K[PD tối đa]
  K --> L[Hazard quy đổi thời hạn]
  L --> M[Threshold T_g, T_gk]

  G --> N{Eligibility}
  M --> N
  O[Trạng thái dây, số dây, affordability, thin file] --> N

  P[Sở thích và tương tác] --> Q[Preference features]
  Q --> R[K-Means]
  R --> S[Trọng số theo phân khúc]
  N -->|ELIGIBLE| T[Tập ứng viên an toàn]
  T --> U[Fit score R(u,g)]
  S --> U
  U --> V[MMR]
  V --> W[Top-K và lý do]
  N -->|NOT / REVIEW| X[Trạng thái và mã lý do]
```

| Lớp | Đầu vào | Phương pháp | Đầu ra | Bản chất |
|---|---|---|---|---|
| Risk Estimation | \(\mathbf x_u\) | WoE + LR + calibration | \(PD_u\) | Dự báo ML |
| Score Transformation | \(PD_u\) | PDO / log-odds | \(S_u\) | Ánh xạ toán học |
| Exposure | \(c,N,p,k\) | EAD | \(EAD_{g,k}\) | Mô hình nghiệp vụ |
| Risk Policy | PD, EAD, LGD, B0 | Expected Loss + hazard | \(T_{g,k}\) | Chính sách |
| Eligibility | Score, threshold, trạng thái, affordability | Decision rules | Status + reason | Luật cứng |
| Segmentation | \(\mathbf z_u\) | K-Means | \(s(u)\) | Phân cụm |
| Ranking | Sở thích, dây, segment | Weighted fit | \(R(u,g)\) | Xếp hạng |
| Diversification | Candidate ranking | MMR | Top-K | Tối ưu danh sách |

Ba câu hỏi phải tách biệt:
- Risk: người này có xác suất vỡ nghĩa vụ bao nhiêu?
- Eligibility: với dây và kỳ nhận này, người đó có được tham gia không?
- Recommendation: trong các dây đã được phép, dây nào phù hợp nhất?

Điểm phù hợp không bao giờ được ghi đè điều kiện an toàn.

---

# 10. BẢNG THAM SỐ ĐÃ CHỐT

> Giá trị dưới đây trùng `policy.yaml` v1.1.0. Lý do và kết quả kiểm được của từng giá trị: §16.2–16.5. Bảng 10.4 là tham số của thiết kế đề xuất đầy đủ; bản nộp dùng bản rút gọn ở §16.7.

## 10.1. Risk Score

| Tham số | Giá trị | Ý nghĩa |
|---|---:|---|
| \(A\) | 60 | Điểm neo |
| \(odds_0\) | 20 | Odds tại điểm neo |
| \(PDO\) | 10 | Điểm tăng khi odds gấp đôi |
| Score range | 0–100 | Miền điểm |
| Beta smoothing | \(\alpha=4,\ \beta=1\) | Làm trơn tỷ lệ đúng hạn |
| Winsorize | p1–p99 | Fit ngưỡng trên train, áp dụng cho validation/test |
| `burden_ratio` cap | 3 | Trần đặc trưng |
| `buffer_months` cap | 12 | Trần đặc trưng |
| Số bin | 3–6 | Binning |
| IV | 0.02–0.5 | Vùng sàng lọc tham khảo |
| Correlation | 0.7 | Ngưỡng rà biến trùng |
| CV | 5-fold | Chọn C |
| Train/Valid/Test | 60/20/20 | Chia tập |

## 10.2. Risk Policy

| Tham số | Giá trị chốt (lý do: §16.3) |
|---|---:|
| \(B_0\) | 300.000 VNĐ |
| \(LGD\) | 0.6 |
| \(PD_{cap}\) | 30% |
| \(T_{min}\) | 35 |
| \(T_{max}\) | 90 |
| \(p_g\) | 0.5 hoặc 1 tháng |
| P2 — Cờ nhắc UBND cấp xã | \(N_gc_g\ge100.000.000\) VNĐ hoặc chủ hụi tổ chức \(\ge2\) dây | Chỉ cảnh báo, không chặn niêm yết |
| P3 — Xử lý vỡ hụi | Chủ hụi nộp thay phần thành viên không góp; ghi sổ hụi điện tử | MoMo không bồi hoàn |

## 10.3. Eligibility

| Tham số | Giá trị |
|---|---:|
| Số dây đang chạy tối đa | 3 |
| Affordability cap | 30% |
| Tuổi tài khoản hồ sơ mỏng | < 3 tháng |
| Số kỳ thanh toán hồ sơ mỏng | < 3 |
| REVIEW khi | Hồ sơ mỏng và \(T>50\) |
| Near-miss | Gap ≤ 10 |

## 10.4. Recommendation

| Tham số | Giá trị |
|---|---:|
| \(\sigma_a\) | \(\ln2\) |
| \(\sigma_d\) | 4 tháng |
| \(\tau\) | 3 |
| Hệ số sigmoid an toàn | 5 |
| Chất lượng chủ hụi / fill | 0.5 / 0.5 |
| Laplace pseudo-count | 1 |
| K-Means K | 3–6 |
| `n_init` | 20 |
| `random_state` | 42 |
| Bootstrap | 10 |
| ARI mục tiêu | ≥ 0.8 |
| MMR \(\lambda\) | 0.7 |
| Top-K | 5 |
| Grid weight step | 0.1 |

---

# 11. KIỂM ĐỊNH VÀ TIÊU CHÍ CHẤP NHẬN

## 11.1. Risk Model

| Hạng mục | Phép đo | Mục tiêu nội bộ |
|---|---|---|
| Phân biệt | AUC | ≥ 0.75 |
| Phân biệt | Gini \(=2AUC-1\), KS | Báo cáo |
| Calibration | Brier score | So với baseline |
| Calibration | Reliability curve 10 bin | Gần đường chéo |
| Calibration | ECE | ≤ 0.03 |
| Khôi phục truth — baseline thô | \(\operatorname{sign}(\hat\beta_j^{raw})=\operatorname{sign}(\gamma_j)\) | Cùng dấu 100% |
| Khôi phục truth — WoE Scorecard | \(\operatorname{sign}(-\tilde\beta_j\,\operatorname{sign}(\Delta WoE_j/\Delta x_j))=\operatorname{sign}(\gamma_j)\) | Cùng chiều tác động hiệu dụng 100% |
| Ổn định | PSI giữa 3 seed | < 0.1 |

Brier:

\[
Brier=\frac1n\sum_{i=1}^{n}(\hat p_i-y_i)^2.
\]

Chỉ số KS giữa hai phân phối tích lũy của nhóm Bad và Good:
\[
KS=\max_t\left|F_{\text{bad}}(t)-F_{\text{good}}(t)\right|.
\]

ECE (dạng phân loại nhị phân cho xác suất vỡ hụi \(PD\)):

\[
ECE=\sum_{q=1}^{Q}\frac{|B_q|}{n}\left|\bar y_{B_q}-\bar{\hat p}_{B_q}\right|,
\]

trong đó \(\bar y_{B_q}=\frac{1}{|B_q|}\sum_{i\in B_q}y_i\) là tỷ lệ vỡ hụi thực tế và \(\bar{\hat p}_{B_q}=\frac{1}{|B_q|}\sum_{i\in B_q}\hat p_i\) là xác suất vỡ hụi dự báo trung bình trong bin \(B_q\). Baseline Brier/AUC là `Pipeline(StandardScaler, LogisticRegression)` trên đặc trưng rủi ro thô chưa binning.

PSI:

\[
PSI=\sum_i(p_i-q_i)\ln\frac{p_i}{q_i}.
\]

Cần smoothing khi bin có tỷ lệ 0 và ghi rõ cách chia bin.

## 11.2. Kiểm thử tính chất

- \(S_u\in[0,100]\).
- \(PD(S)\) giảm khi Score tăng.
- \(EAD_{g,k}\) giảm khi \(k\) tăng.
- \(T_{g,k}\) không tăng khi kỳ nhận muộn hơn, theo mô hình hiện tại.
- \(T_g\) tăng theo \(c_g\), \(N_g\) trong miền không bị cap/floor làm phẳng.
- Hàm thuần tất định.
- Thiếu inflow / balance không tạo NaN hoặc Inf.
- EAD bằng 0 có nhánh riêng.

## 11.3. Eligibility boundary tests

| Tình huống | Kết quả |
|---|---|
| Dây đóng | NOT_ELIGIBLE / CLOSED |
| Dây đầy | NOT_ELIGIBLE / FULL |
| Đã có 3 dây | NOT_ELIGIBLE / MAX_GROUPS |
| Gánh nặng đúng 30% | Qua affordability |
| Gánh nặng > 30% | NOT_ELIGIBLE / AFFORDABILITY |
| Hồ sơ mỏng và \(T>50\) | REVIEW_REQUIRED / THIN_FILE |
| \(S=T\) | ELIGIBLE nếu qua luật trước |
| \(S=T-1\) | NOT_ELIGIBLE / SCORE_BELOW |
| Thiếu inflow | Không NaN; áp dụng policy |
| Near-miss gap ≤ 10 | Chỉ hiện khu near-miss |

## 11.4. Recommendation

\[
NDCG@K=\frac1{IDCG@K}\sum_{i=1}^{K}
\frac{2^{rel_i}-1}{\log_2(i+1)}.
\]

\[
rel_i=
\begin{cases}
2,&join\\
1,&save\\
0,&khác.
\end{cases}
\]

Đánh giá NDCG@5, Precision@5, HitRate@5, coverage, diversity và cold-start. Baseline: random trong tập đủ điều kiện, popular nhất, mức góp gần nhất. Tỷ lệ vi phạm Eligibility phải bằng 0. Đánh giá trên lựa chọn mô phỏng phải được ghi rõ là mô phỏng.

---

# 12. GIẢ THIẾT NGHIỆP VỤ, GIẢ THIẾT MÔ HÌNH VÀ GIỚI HẠN CẦN CÔNG KHAI

> Đây là các giả thiết cấu trúc của bài toán (luật chơi hụi, dạng mô hình), không phải tham số chưa quyết. Tình trạng kiểm chứng sau khi chạy: §16.10.

## 12.1. Giả định nghiệp vụ

1. Hụi không lãi, không hoa hồng.
2. \(N\) người tương ứng \(N\) kỳ.
3. Mỗi người một phần.
4. Mỗi kỳ mỗi người góp \(c\), một người nhận \(Nc\).
5. Người đã nhận vẫn tiếp tục góp đến kỳ cuối.
6. Chủ hụi nhận kỳ 1 theo thỏa thuận mặc định.
7. MoMo là nền tảng, không làm chủ hụi / giữ tiền / nộp thay.
8. MVP chỉ mô phỏng.
9. **P2 — Thông báo UBND cấp xã:** kích hoạt cờ nhắc khi \(Pot_g=N_gc_g\ge100.000.000\) VNĐ hoặc chủ hụi tổ chức từ 2 dây trở lên; đây là cảnh báo tuân thủ, không phải điều kiện chặn niêm yết.
10. **P3 — Xử lý vỡ hụi:** theo luật P3 của dự án, chủ hụi nộp thay phần thành viên không góp và ghi nhận giao dịch trong sổ hụi điện tử; MoMo không bồi hoàn. Vì chủ hụi nhận bát đầu tiên, chủ hụi phải đạt \(S_{o_g}\ge T_{g,1}\) để kiểm soát rủi ro ở vị trí có EAD lớn nhất.

## 12.2. Giả định mô hình

1. Nhãn vỡ hụi có thể sinh từ cửa sổ tháng 13–24.
2. Dữ liệu mô phỏng có biến ẩn và `truth.json`.
3. WoE + Logistic Regression đủ làm baseline minh bạch.
4. Hazard không đổi theo thời gian.
5. LGD cố định trong cấu hình cơ sở.
6. EL = PD × EAD × LGD là proxy quản trị rủi ro.
7. K-Means tạo phân khúc nhu cầu hữu ích.
8. Gaussian kernel phản ánh độ gần của mức góp và thời hạn.
9. MMR cân bằng relevance và diversity.

## 12.3. Giới hạn

- Dữ liệu mô phỏng không đại diện đầy đủ người dùng thật.
- PD dự báo nhãn mô phỏng, không phải kết luận đạo đức hay kết luận pháp lý về cá nhân.
- EAD là proxy nghĩa vụ còn lại, chưa phải dòng tiền tổn thất đầy đủ.
- LGD cố định không phản ánh khác biệt khả năng thu hồi.
- Hazard không đổi không mô hình hóa rủi ro biến thiên theo thời gian.
- Mốc 30%, số dây tối đa 3, hồ sơ mỏng và các tham số policy là quyết định nội bộ MVP.
- K-Means là phân cụm mô tả, không chứng minh các phân khúc tự nhiên tồn tại.
- \(R(u,g)\) là điểm phù hợp, không phải xác suất tham gia.
- NDCG trên dữ liệu mô phỏng không chứng minh hiệu quả thương mại ngoài đời.

---

# 13. CÁC ĐIỂM CẦN KHÓA CHÍNH XÁC TRONG CODE

Các mục này không tự ý thay đổi mô hình; chúng làm rõ chỗ đặc tả cần quy ước thống nhất.

1. **Good / bad và dấu WoE:** chốt good = không vỡ, bad = vỡ; nếu đảo WoE thì dấu hệ số kỳ vọng cũng đảo. Khi dùng scikit-learn với `y=1` là Bad trên mô hình WoE, đổi về log-odds Good/Bad bằng \(\beta_0=-\beta_0^{sk},\ \beta_j=-\beta_j^{sk}\); baseline đặc trưng thô dự báo Bad thì đối chiếu trực tiếp dấu với \(\gamma_j\).
2. **Tên PD theo chân trời:** phân biệt `pd_max_lifetime`, `hazard_monthly`, `pd_max_12m`; tránh dùng chung tên.
3. **EAD bằng 0:** kỳ cuối \(EAD_{g,N_g}=0\) áp dụng nhánh giải tích \(PD_{g,N_g}^{max}=PD_{cap}\), không thực hiện phép chia cho 0.
4. **Ngưỡng theo kỳ:** nếu Eligibility dùng \(T_{g,k}\), \(f_{safe}\) và lý do đề xuất cũng phải dùng cùng ngưỡng.
5. **Affordability:** tất cả nghĩa vụ phải cùng đơn vị VNĐ/tháng; \(c_g/p_g\) chỉ đúng khi \(p_g\) tính theo tháng/kỳ.
6. **\(f_{qual}\):** xác định xử lý khi chủ hụi thiếu Score; dây vượt trần thô không được đi vào Recommendation.
7. **Cold-start:** chốt bucket \(b(g)\), tập \(B\), cửa sổ tương tác, định nghĩa `save_rate`.
8. **Chọn tham số:** dùng validation để chọn \(B_0\), trọng số, K và sigma; test để đánh giá cuối.
9. **Làm tròn:** Score, threshold, tiền và gap cần có quy tắc thống nhất giữa backend và giao diện.
10. **Missing data:** không thay giá trị thiếu bằng 0 một cách tùy tiện; phải có bin missing / policy rõ ràng.

---

# 14. GIẢI THÍCH NGẮN CÁC THUẬT NGỮ

| Thuật ngữ | Diễn giải |
|---|---|
| PD | Xác suất vỡ nghĩa vụ trong 12 tháng |
| EAD | Nghĩa vụ còn phơi nhiễm khi vỡ hụi |
| LGD | Tỷ lệ phơi nhiễm không thu hồi được |
| EL | Tổn thất kỳ vọng = PD × EAD × LGD |
| Hụi Score | Thang điểm chuyển từ PD; điểm cao nghĩa là rủi ro dự báo thấp |
| PDO | Số điểm tăng để odds tốt/xấu tăng gấp đôi |
| WoE | Mã hóa bin theo phân bố good/bad |
| IV | Chỉ số phân biệt đơn biến |
| Calibration | Mức khớp giữa xác suất dự báo và tần suất thực tế |
| Hazard | Xác suất có điều kiện xảy ra sự kiện trong một đơn vị thời gian |
| Threshold | Điểm tối thiểu của dây |
| Eligibility | Bộ luật cho phép / từ chối / yêu cầu xem xét |
| K-Means | Gom người có sở thích tương tự vào cụm |
| Content-based | Xếp hạng từ đặc trưng người dùng và dây |
| MMR | Chọn danh sách vừa phù hợp vừa ít trùng lặp |
| NDCG@5 | Chất lượng thứ tự của 5 đề xuất đầu |
| PSI | Mức thay đổi phân phối giữa hai quần thể |

---

# 15. KẾT LUẬN — LOGIC TOÀN BỘ MÔ HÌNH

Đây không phải một mô hình ML đơn lẻ mà là hệ thống quyết định nhiều tầng:

1. **Risk estimation:** WoE + Logistic Regression + calibration ước lượng PD 12 tháng.
2. **Explainable score:** PDO chuyển PD thành Hụi Score 0–100; scorecard phân rã điểm theo từng đặc trưng.
3. **Exposure-aware policy:** EAD theo kỳ nhận, Expected Loss và ngân sách \(B_0\) tạo ngưỡng riêng cho dây / vị trí nhận.
4. **Hard eligibility:** trạng thái dây, số dây, affordability, hồ sơ mỏng và Score quyết định quyền tham gia.
5. **Preference segmentation:** K-Means phân khúc theo nhu cầu, không trộn biến rủi ro.
6. **Fit ranking:** tổng có trọng số các thành phần phù hợp.
7. **Diversification:** MMR tạo Top-K đa dạng mà không phá điều kiện an toàn.

Điểm đóng góp lý thuyết quan trọng nhất là **ngưỡng tham gia được suy ra từ phơi nhiễm của dây và kỳ nhận**, thay vì đặt một ngưỡng cố định cho mọi dây.

\[
\boxed{
Estimate\ Risk
\rightarrow Quantify\ Exposure
\rightarrow Set\ Threshold
\rightarrow Check\ Eligibility
\rightarrow Rank\ Safe\ Options
\rightarrow Diversify
}
\]

**Thông điệp bảo vệ:** Hệ thống không dùng AI để “chọn người tốt” một cách mơ hồ. Hệ thống ước lượng xác suất vỡ nghĩa vụ, lượng hóa nghĩa vụ còn phơi nhiễm, đặt ngân sách tổn thất minh bạch, suy ra điểm tối thiểu từ ngân sách đó, kiểm tra khả năng chi trả, rồi mới đề xuất các dây vừa đủ điều kiện vừa phù hợp nhu cầu.

---

# 16. BẢN CUỐI — ĐỐI CHIẾU VỚI DỰ ÁN ĐÃ TRIỂN KHAI VÀ LÝ DO TỪNG QUYẾT ĐỊNH

> Chương này khóa mô hình theo **đúng những gì đã chạy** trong `Hui-Marketplace/` (máy nhóm DESKTOP-PP7LV5H, 03/12/2026, Python 3.12.9). Mọi con số dưới đây lấy từ `artifacts/metrics.json`, `artifacts/scorecard.json`, `reports/data_quality.md`, `PHASE_LOGS/MVP_RUN_SUMMARY.json`, hoặc suy ra trực tiếp từ công thức §3–§4. Không có tham số nào còn ở trạng thái "giả định chưa quyết": mỗi giá trị đều có **lý do chọn**, **hệ quả kiểm được** và **điều kiện sẽ đổi**.

## 16.1. Bản đồ mô hình → code

| Thành phần | Mục mô hình | File chạy | Trạng thái bản cuối |
|---|---|---|---|
| Dữ liệu mô phỏng có biến ẩn, nhãn L8 | §2.3 | `huiscore/generate_data.py`, `huirec/generate_data.py` | Đã chạy; 23/23 kiểm tra chất lượng đạt |
| 8 đặc trưng rủi ro (tháng 1–12) | §1.2 | `huiscore/features.py`, `huiscore/build_features.py` | Đã chạy; không rò rỉ (test xóa tháng 13–24 → đặc trưng không đổi) |
| WoE + LR + Platt → Hụi Score | §3.2–3.7 | `huiscore/scorecard.py` | Đã huấn luyện; `artifacts/scorecard.json` |
| EAD, \(PD^{max}\), hazard, \(T_{g,k}\), \(c^{max}\) | §4.1–4.8 | `huiscore/threshold.py` | Đã chốt; 783 ca round-trip, 300 ca đối chiếu JS ↔ Python |
| Eligibility 7 luật | §5 | `huiscore/eligibility_rules.py` | Đã chốt thứ tự D-10 |
| 6 cờ đỏ cho "Kiểm tra dây hụi" | (bổ sung) | `huiscore/red_flags.py` | Đã chạy |
| Đề xuất | §6–8 | `web/index.html` (luật xếp hạng rút gọn) | **Rút gọn cho MVP** (§16.5) |
| API 13 endpoint | §9 | `api/` | Đã chạy test; chế độ fixtures |
| Web app | §9 | `web/index.html` + `web/data.js` | Chạy được, có 16 kịch bản E2E tự kiểm |

## 16.2. Thang điểm Hụi Score

| Tham số | Giá trị | Lý do | Hệ quả kiểm được |
|---|---|---|---|
| \(A\) | 60 | Điểm neo đặt ở giữa thang 0–100 để còn chỗ cho cả nhóm rủi ro cao lẫn thấp | Người PD = 4,76% (odds 20:1) nhận đúng 60 điểm |
| \(odds_0\) | 20 | Odds tốt/xấu tại điểm neo ≈ tỷ lệ chung của dữ liệu: vỡ hụi 8,2% ⇒ odds ≈ 11,2; neo 20:1 đặt người trung bình dưới 60 một chút, để 60 là mức "khá" | Nhóm test dưới 40 điểm vỡ hụi 30,9%, từ 80 điểm chỉ 0,6% |
| \(PDO\) | 10 | Mỗi 10 điểm = odds gấp đôi: người dùng hiểu được ("tăng 10 điểm ≈ rủi ro giảm một nửa") | Khu "gần đủ" (gap ≤ 10) = cách đúng một lần nhân đôi odds |
| Làm tròn | nửa lên, kẹp [0, 100] | Cùng một quy tắc ở Python và JS (lấy theo biểu diễn thập phân) để không lệch 1 điểm ở biên | 438/438 ca đối chiếu khớp |

Quy đổi các mốc chính (từ \(S = A + \frac{PDO}{\ln 2}\ln\frac{odds}{odds_0}\)):

| Điểm | Odds tốt/xấu | PD 12 tháng | Vai trò |
|---:|---:|---:|---|
| 35 | 3,54 | 22,0% | Sàn \(T_{min}\) |
| 50 | 10 | 9,1% | Mốc xem xét hồ sơ mỏng |
| 60 | 20 | 4,8% | Điểm neo |
| 90 | 160 | 0,62% | Trần \(T_{max}\) |

## 16.3. Tham số chính sách ngưỡng (Thuật toán A3)

**Một quan sát dùng xuyên suốt.** Khi PD nhỏ, \(PD_{12}\) gần như tỷ lệ thuận với \(PD^{max} = B_0/(EAD\cdot LGD)\). Vì \(S\) phụ thuộc \(\ln(1/PD)\), nên **nhân đôi \(B_0\) (hoặc chia đôi LGD) làm cả bảng ngưỡng giảm ≈ PDO = 10 điểm**, và ngược lại. \(B_0\) và LGD chỉ đi vào công thức qua tỷ số \(B_0/LGD\). Hai tham số này **không nhận dạng riêng được** từ dữ liệu không có số thu hồi, nên nhóm chốt LGD theo cơ chế và chỉ dùng \(B_0\) làm núm chỉnh.

| Tham số | Giá trị chốt | Lý do chọn | Hệ quả kiểm được | Khi nào đổi |
|---|---|---|---|---|
| **LGD** | 0,6 | Theo cơ chế P3: khi thành viên đã nhận bát rồi bỏ góp, chủ hụi nộp thay rồi đòi lại (NĐ 19/2019, Điều 18). Phần thu hồi được qua đòi nợ dân sự được chốt ở 40% số còn nợ, nên phần mất là 60%. Vì chỉ tỷ số \(B_0/LGD\) có tác dụng, cố định LGD không làm mất độ linh hoạt | Đổi LGD tương đương đổi \(B_0\) theo cùng tỷ lệ | Khi có số liệu thu hồi thật của các dây trên nền tảng |
| **\(B_0\)** | 300.000 đ/chỗ | Đây là tổn thất kỳ vọng tối đa chấp nhận cho mỗi chỗ trong dây. Với giá trị này, lưới dây phổ biến (100k–5tr × 6–24 kỳ) có ngưỡng trải từ sàn 35 tới 84, đúng vùng 35–85 nơi mô hình phân biệt tốt nhất (tỷ lệ vỡ hụi giảm từ 30,9% xuống 0,6% theo dải điểm). 150 dây mô phỏng đều niêm yết được, \(T_g\) từ 35 đến 84. Nếu chia đôi \(B_0\), ngưỡng tăng ~10 điểm: dây 5tr × 12 lên ~94, vượt trần nên bị chặn, mất phân khúc dây lớn. Nếu nhân đôi, ngưỡng giảm ~10: dây 500k × 12 rơi xuống ~40, gần sàn, gần như ai cũng vào | Bảng §4.7: 200k × 6 → 35; 500k × 12 → 50; 1tr × 12 → 61; 2tr × 12 → 71; 5tr × 12 → 84; 2tr × 24 → chặn | Khi chạy lưới \(B_0\) trên tập valid với tổn thất thực tế mỗi chỗ (§4.9, hướng mở rộng) |
| **\(PD_{cap}\)** | 30% | Chỉ có tác dụng khi \(B_0/(EAD\cdot LGD) > 0{,}3\), tức EAD < 1,67 triệu đ (dây rất nhỏ hoặc kỳ nhận cuối). Không có trần này, dây nhỏ sẽ chấp nhận cả người có PD trọn đời > 30%. 30% đặt ngay trên mức vỡ hụi của nhóm điểm thấp nhất (30,9% ở dưới 40 điểm) | Kỳ cuối (EAD = 0) dùng \(PD_{cap}\) rồi quy đổi hazard. Ví dụ 1tr × 24 kỳ 24 → 40 điểm, không rơi thẳng về sàn (D-10) | Khi dây nhỏ có tỷ lệ vỡ thực tế cao hơn mô hình |
| **\(T_{min}\)** | 35 | 35 điểm ⇔ PD ≈ 22%: không dây nào nhận người có rủi ro trên mức này, kể cả dây 200k | Nhóm test dưới 40 điểm vỡ hụi 30,9%, gấp gần 4 lần mức chung 8,2% | Nếu muốn mở cho người rủi ro cao vào dây rất nhỏ |
| **\(T_{max}\)** | 90 | 90 điểm ⇔ PD ≈ 0,62%. Dải điểm cao nhất của tập test (từ 80) đã chỉ còn 0,56% vỡ hụi. Đòi ngưỡng trên 90 là đòi một độ an toàn mô hình không phân biệt được nữa, nên dây cần ngưỡng đó bị chặn niêm yết (L7) thay vì hứa an toàn giả | Dây 2tr × 24 kỳ có \(T^{raw}\) = 91,90 → chặn; dây 5tr × 20 kỳ nửa tháng có \(T^{raw}\) = 89,77 → niêm yết ở 90 | Khi mô hình có thêm dữ liệu để phân biệt nhóm siêu an toàn |
| **L7** | so trên \(T^{raw}\) (chưa làm tròn) | Tránh trường hợp 90,4 làm tròn xuống 90 rồi lọt qua trần | `can_list` dùng `threshold_raw` | — |
| **\(c^{max}\)** | chỉ gợi ý, không lọc | Là hàm ngược của ngưỡng (§4.8). Dùng để gợi ý mức góp an toàn, không loại dây khỏi danh sách, để người dùng vẫn thấy lựa chọn (D-10) | Ví dụ ở §4.8: 71 điểm, 12 kỳ → 1.994.133 đ | — |

## 16.4. Eligibility (luật L6, thứ tự D-10)

| Quyết định | Lý do | Ví dụ kiểm được (16 kịch bản E2E) |
|---|---|---|
| Thứ tự CLOSED → ALREADY_JOINED → FULL → MAX_GROUPS → AFFORDABILITY → SCORE_BELOW → THIN_FILE | **Chặn cứng trước, xem xét mềm sau.** Người không đủ điểm phải biết thiếu bao nhiêu điểm, không bị "treo" ở trạng thái xem xét | Hà (62 điểm, hồ sơ mỏng) × dây 2tr: `SCORE_BELOW` thiếu 9, không phải `REVIEW` |
| Trần gánh nặng 30% (tính **sau** khi tham gia, gồm cả hụi) | Trong dữ liệu đã huấn luyện, tỷ lệ vỡ hụi theo bin `burden_ratio` tăng 1,05% → 2,8% → 4,5% → 7,5% → **25,7%** ở bin ≥ 22%. Rủi ro bùng ở khoảng 20–25% nghĩa vụ trên thu nhập. Trần 30% sau khi cộng khoản hụi mới giữ người dùng dưới vùng đó, theo cùng cách tính tỷ lệ nợ trên thu nhập (DTI) của cho vay tiêu dùng. Đúng 30% vẫn đạt | Tuấn: (1,8tr + 0,5tr) / 7tr = 32,9% → `AFFORDABILITY` |
| Thiếu thu nhập → `AFFORDABILITY` | Không xác nhận được khả năng chi trả thì không cho vào. Không suy đoán, không báo lỗi | Test `inflow = None` |
| Tối đa 3 dây đang chạy | Giới hạn tích tụ nghĩa vụ chéo ngoài phần đã tính trong trần 30% | Lan tham gia 101, 102 → dây thứ tư bị `MAX_GROUPS` |
| Hồ sơ mỏng: tuổi tài khoản < 3 tháng **hoặc** < 3 kỳ thanh toán; chỉ xem xét khi \(T_{eff}\) > 50 | Với dưới 3 kỳ, `on_time_rate_s` bị prior Beta(4, 1) chi phối (2/2 kỳ đúng hạn chỉ cho 0,86), nên điểm chưa đủ tin cậy. Mốc 50 (PD 9,1%) = ngưỡng của dây 500k × 12, nên người mới vẫn vào ngay được các dây nhỏ | Hà × dây 500k (T = 50) → `ELIGIBLE`; × dây 1tr (T = 61) → `REVIEW_REQUIRED` |
| Ngưỡng theo kỳ nhận \(T_{g,k}\) | Người nhận muộn còn nợ ít hơn, nên cho người điểm thấp chọn kỳ muộn thay vì từ chối hẳn | Minh 67 điểm × dây 2tr: thiếu 4 ở kỳ 1, vào được từ kỳ 4 (T = 66) |
| Khu "gần đủ" gap ≤ 10 | 10 điểm = một lần nhân đôi odds (PDO), là mức cải thiện đạt được bằng hành vi | Minh thấy dây 2tr trong khu gần đủ |

## 16.5. Thuật toán A — những gì đã huấn luyện và vì sao

| Quyết định | Lý do | Kết quả đã chạy |
|---|---|---|
| Chia 60/20/20 phân tầng, seed 42 | Train để học, valid để hiệu chỉnh Platt, test khóa tới đánh giá cuối | 3.000 / 1.000 / 1.000 người, mỗi tập vỡ hụi 8,2% |
| Winsorize p1–p99 fit trên train | Chặn ngoại lai 2% của bộ sinh mà không dùng thông tin valid/test | Lưu trong `scorecard.json › clip` |
| Bin theo phân vị (≤ 5) + bin "thiếu" riêng; gộp bin kề tới khi WoE **đơn điệu đúng hướng nghiệp vụ** | Điểm phải giải thích được: đúng hạn hơn thì không bao giờ bị trừ điểm. Bin "thiếu" giữ người thiếu thu nhập (4,9%) thay vì loại bỏ hoặc điền 0 | Mọi đặc trưng có điểm theo bin đơn điệu (test `test_scorecard_structure_and_signs`) |
| Loại đặc trưng IV < 0,02 | Quy tắc sàng lọc chuẩn của scorecard | `tenure_months` bị loại. Tuổi tài khoản vẫn dùng ở luật hồ sơ mỏng |
| LR L2 (C = 1); bỏ đặc trưng có hệ số sai dấu rồi fit lại | WoE quy ước Good/Bad nên mọi β phải âm; sai dấu là dấu hiệu đa cộng tuyến làm điểm phản trực giác | Cả 7 β âm; không đặc trưng nào bị loại vì sai dấu |
| Hiệu chỉnh Platt trên valid | Giữ tính cộng của scorecard (biến đổi tuyến tính của logit, a > 0) | a = 0,909, b = −0,116 |
| Điểm nền chia đều cho các đặc trưng | Tổng điểm thành phần = điểm cuối, nên giao diện hiển thị được "vì sao" | Test: tổng điểm thành phần = \(S^{raw}\) với 300 người |

**Kết quả** (tập test 1.000 người chưa dùng khi huấn luyện): AUC **0,830**, Gini 0,659, KS 0,541, Brier 0,0625, ECE **0,013**. Trần AUC của bộ sinh (dùng xác suất thật) là 0,854, nên mô hình đạt 97% trần. Train/valid/test AUC lần lượt 0,849 / 0,838 / 0,830, không có dấu hiệu quá khớp mạnh.

| Dải điểm (test) | < 40 | 40–49 | 50–59 | 60–69 | 70–79 | ≥ 80 |
|---|---:|---:|---:|---:|---:|---:|
| Số người | 149 | 97 | 144 | 209 | 221 | 180 |
| Tỷ lệ vỡ hụi | 30,9% | 13,4% | 4,2% | 5,7% | 1,8% | 0,6% |

Xu hướng giảm rõ (tương quan hạng −0,94). Dải 50–59 và 60–69 đảo nhẹ vì mỗi dải chỉ có 6 và 12 ca vỡ hụi.

**Lưu ý trung thực.** IV của 7 đặc trưng đều trên 0,5, vượt vùng "nghi rò rỉ" của sàng lọc (0,02–0,5). Đã kiểm: (1) đặc trưng chỉ dùng tháng 1–12, xóa tháng 13–24 không đổi kết quả; (2) AUC test không vượt trần của bộ sinh. IV cao là do dữ liệu mô phỏng được thiết kế có tín hiệu mạnh, không phải rò rỉ. `max_days_late_12m` có β ≈ 0 (thông tin đã nằm trong `on_time_rate_s` và `n_missed_12m`). Biến này được giữ vì đúng dấu nhưng gần như không đóng góp điểm. Có thể bỏ ở bản sau.

## 16.6. "Kiểm tra dây hụi của bạn" — ánh xạ tự khai

| Ô trong form | Đặc trưng | Quy tắc | Lý do |
|---|---|---|---|
| Số lần trễ/bỏ trong 12 tháng | `on_time_rate_s` | \((12 - \text{số lần} + 4)/(12 + 5)\) | Cùng làm trơn Beta(4, 1) như dữ liệu thật; giả sử 12 kỳ |
| Lần trễ nặng nhất | `max_days_late_12m` | 0 / 15 / 45 / 75 ngày | Điểm giữa của từng khoảng trong form |
| Số lần bỏ hẳn | `n_missed_12m` | giữ nguyên | — |
| Thu nhập | `log_inflow` | \(\ln(x + 1)\) | Như dữ liệu thật |
| Mức ổn định thu nhập | `inflow_cv` | 0,1 / 0,3 / 0,6 | Ổn định / dao động / thất thường |
| Nợ + hụi khác / thu nhập | `burden_ratio` | cắt ở 3 | Như dữ liệu thật |
| (không hỏi số dư) | `buffer_months` | bin "thiếu" | Không bắt người dùng khai số dư; bin "thiếu" nhận WoE trung tính |
| Số tháng dùng ví | luật hồ sơ mỏng | < 3 tháng → chỉ gợi ý dây \(T_g\) ≤ 50 | Như Eligibility |

Kết quả đã chạy: 3 form mẫu cho 52 / 70 / 66 điểm. Hồ sơ tốt hơn hồ sơ xấu ít nhất 15 điểm (kịch bản E16). Điểm luôn gắn nhãn "Điểm tham khảo, dữ liệu tự khai". Không lưu, không ghi log.

## 16.7. Thuật toán B — bản rút gọn cho MVP và lý do

Bản nộp dùng luật xếp hạng **sau khi lọc Eligibility**:

\[
fit(u,g)=0{,}5\,\sigma\!\left(\frac{S_u-T_{g}}{5}\right)+0{,}3\max\!\left(0,1-\frac{burden_{u,g}}{0{,}30}\right)+0{,}2\,\frac{filled_g}{N_g}
\]

Mỗi dây kèm đúng 2 lý do: biên an toàn và gánh nặng sau khi tham gia.

**Lý do rút gọn.** Bất biến quan trọng nhất của §7.1 là "chỉ đề xuất dây đủ điều kiện, an toàn trước". Bất biến này đạt trọn vẹn với chi phí thấp: 0 vi phạm Eligibility trong mọi test. Ba thành phần còn lại cần K-Means (§6) và tinh chỉnh trọng số theo NDCG (§7.5, §11.4) trên `choice_truth.json`, chưa kịp làm trong thời hạn.

- Trọng số 0,5 / 0,3 / 0,2 ưu tiên an toàn trước khả năng chi trả rồi tới mức đầy của dây.
- Hệ số 5 trong sigmoid giữ nguyên `safe_sigmoid_scale` của §7.4.

Thiết kế đầy đủ §6–8 được giữ nguyên làm hướng mở rộng (`docs/EXTENSIONS.md`, X1–X4).

## 16.8. Dữ liệu mô phỏng — kết quả đã chạy

| Chỉ số | Kết quả | Mục tiêu |
|---|---|---|
| Tỷ lệ vỡ hụi | 8,20% | 8% ± 1 |
| Trần AUC (xác suất thật) | 0,854 | 0,78–0,90: dữ liệu không quá dễ |
| Vỡ hụi theo archetype | 2,1% < 5,2% < 8,0% < 12,2% < 29,4% | tăng đơn điệu (logic nhân quả) |
| Hồ sơ mỏng / thiếu thu nhập / ngoại lai | 9,3% / 4,9% / 2,0% | 10% / 5% / 2% |
| Dây | 150, 100% niêm yết được, \(T_g\) 35–84 | L7 |
| Tương tác | 31.765 (view 18.908, save 9.061, join 3.796); tương quan log sở thích – log thu nhập 0,92 | ≈ 30.000 |
| Kiểm tra chất lượng (Bước 2.3) | **23/23 đạt** | không lỗi chặn |

Vì sao biên độ γ được giảm còn 0,55 lần so với bản đầu: bản đầu cho trần AUC 0,943, khiến mô hình đẹp giả tạo. Sau khi giảm, trần còn 0,854, nằm trong vùng 0,78–0,90.

## 16.9. Kiểm định đã chạy

| Hạng mục | Kết quả |
|---|---|
| pytest toàn bộ (trừ sinh lại dữ liệu) | 144 đạt, 2 bỏ qua (chờ engine cho API) |
| pytest sinh dữ liệu | 15/15 |
| Ca đối chiếu JS ↔ Python (ngưỡng, \(c^{max}\), tự khai, Eligibility) | 438/438 |
| Kịch bản E2E trên web app | 16/16 |

## 16.10. Giới hạn còn lại (công khai)

- Dữ liệu là mô phỏng có kiểm soát. Pipeline sẵn sàng cho dữ liệu thật nhưng chưa có số liệu thực tế.
- \(B_0\) được chọn theo lập luận độ phủ ngưỡng (§16.3), chưa chạy lưới \(B_0\) trên tổn thất thực tế mỗi chỗ (§4.9). LGD chốt theo cơ chế P3, chưa có số thu hồi thật.
- Hazard tháng không đổi (§4.4) vẫn là giả thiết đơn giản hóa của công thức.
- 5 hồ sơ demo dùng điểm minh họa trên đúng thang scorecard. Điểm do mô hình thật chấm dùng ở luồng tự khai và cho 5.000 người mô phỏng (`artifacts/user_scores.parquet`).
- Đề xuất là bản rút gọn (§16.7).

---

# PHỤ LỤC A — CÔNG THỨC TẬP TRUNG

**1. Cơ chế sinh dữ liệu mô phỏng (Risk & Choice)**

\[
\text{archetype}_u\sim\mathrm{Cat}(\boldsymbol\pi),\quad r_u\mid\text{archetype}_u=a\sim\mathcal N(\mu_a,1),\quad \ln(\text{inflow}_u)\sim\mathcal N(\mu_{inc}-0.3r_u,0.5^2)
\]
\[
\Pr(Y_u=1)=\sigma(\gamma_0+\sum_j\gamma_j\tilde x_{uj}+0.5r_u),\qquad \Pr(u\text{ chọn }g)=\frac{\exp(U^*_{ug})}{\sum_{g'\in\mathcal C_u}\exp(U^*_{ug'})}
\]

**2. Risk Model, Calibration & Hụi Score (A1–A2)**

\[
WoE_{j,b}=\ln\frac{\%good_b}{\%bad_b},\qquad IV_j=\sum_b(\%good_b-\%bad_b)WoE_{j,b}
\]
\[
\ln\frac{1-PD_u}{PD_u}=\beta_0+\sum_j\beta_jWoE_j(x_{uj})\Longleftrightarrow 1-PD_u=\sigma(\beta_0+\sum_j\beta_jWoE_j(x_{uj}))
\]
\[
\tilde\beta_0=a\beta_0+b,\qquad \tilde\beta_j=a\beta_j\quad(a>0)
\]
\[
S_u^{raw}=A+\frac{PDO}{\ln2}\ln\frac{(1-PD_u)/PD_u}{odds_0},\quad S_u=\operatorname{clip}(\operatorname{round}(S_u^{raw}),0,100),\quad PD(S)=\frac{1}{1+odds_0e^{(S-A)\ln2/PDO}}
\]
\[
points_{j,b}=\frac{PDO}{\ln2}\left(\tilde\beta_jWoE_{j,b}+\frac{\tilde\beta_0}{m}\right)+\frac{A-\frac{PDO}{\ln2}\ln odds_0}{m},\quad S_u^{raw}=\sum_jpoints_{j,b_j(u)},\quad S_u=\operatorname{clip}(\operatorname{round}(S_u^{raw}),0,100)
\]

**3. Phơi nhiễm, ngưỡng và hàm ngược (A3)**

\[
EAD_{g,k}=c_g(N_g-k),\quad EAD_g=c_g(N_g-1),\quad EL=PD\times EAD\times LGD
\]
\[
PD_{g,k}^{max}=\begin{cases}\min(PD_{cap},B_0/(EAD_{g,k}LGD)),&k<N_g\\PD_{cap},&k=N_g\end{cases}
\]
\[
h_{g,k}=1-(1-PD_{g,k}^{max})^{1/M_g},\quad PD_{12,g,k}^{max}=1-(1-h_{g,k})^{12},\quad T_{g,k}^{raw}=S(PD_{12,g,k}^{max}),\quad T_{g,k}=\operatorname{clip}(\operatorname{round}(T_{g,k}^{raw}),T_{min},T_{max})
\]
\[
c^{max}(S,N,p)=\begin{cases}\dfrac{B_0}{PD_M\cdot LGD\cdot(N-1)},&S\ge T_{min},\ S_{eff}=\min(S,T_{max}),\ PD_M\le PD_{cap},\ N>1,\ LGD>0,\\0,&\text{otherwise},\end{cases}\quad PD_M=1-(1-PD(S_{eff}))^{Np/12}
\]

**4. Phân khúc, xếp hạng và đa dạng hóa (B)**

\[
\min_{\{C_k\}_{k=1}^{K}}\sum_{k=1}^{K}\sum_{\mathbf x_i\in C_k}\|\mathbf x_i-\boldsymbol\mu_k\|_2^2
\]
\[
R(u,g)=\sum_jw_{s(u),j}f_j(u,g),\qquad w_{s,j}\ge0,\quad\sum_jw_{s,j}=1
\]
\[
g^*=\arg\max_{g\in\mathcal C\setminus\mathcal L}\left[\lambda R(u,g)-(1-\lambda)\max_{g'\in\mathcal L}\mathrm{sim}(g,g')\right],\qquad\lambda=0.7
\]

# PHỤ LỤC B — CHECKLIST TRƯỚC KHI BẢO VỆ

- [x] Mọi biến có định nghĩa, đơn vị và cửa sổ thời gian.
- [x] Không có feature từ cửa sổ kết quả.
- [x] Good/bad và dấu WoE thống nhất.
- [x] Binning và WoE chỉ fit trên train.
- [x] Calibration trên validation.
- [x] Test được khóa đến đánh giá cuối.
- [x] Score nằm trong [0,100]; PD(S) giảm khi Score tăng.
- [x] EAD giảm khi kỳ nhận muộn hơn.
- [x] EAD bằng 0 có nhánh xử lý.
- [x] Affordability dùng thống nhất VNĐ/tháng.
- [x] \(T_g^{raw}>T_{max}\) thì không niêm yết.
- [x] Eligibility chạy trước Recommendation.
- [x] Không có dây không đủ điều kiện trong Top-K.
- [ ] \(f_{safe}\) dùng đúng ngưỡng theo kỳ. *(thiết kế đầy đủ — hướng mở rộng, §16.7)*
- [ ] K-Means không dùng biến rủi ro. *(thiết kế đầy đủ — hướng mở rộng, §16.7)*
- [ ] Trọng số Recommendation không âm, tổng bằng 1. *(thiết kế đầy đủ — hướng mở rộng, §16.7)*
- [ ] MMR xử lý trường hợp danh sách đã chọn rỗng. *(thiết kế đầy đủ — hướng mở rộng, §16.7)*
- [ ] NDCG đánh giá trên lựa chọn test ẩn. *(thiết kế đầy đủ — hướng mở rộng, §16.7)*
- [x] Mọi kết quả mô phỏng được gọi đúng là mô phỏng.
- [x] Mọi tham số có giá trị chốt và lý do (§16); kết quả đã chạy được tách khỏi thiết kế mở rộng.
