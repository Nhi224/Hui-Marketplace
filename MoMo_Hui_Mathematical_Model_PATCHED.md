# BÁO CÁO MÔ HÌNH HÓA TOÁN HỌC VÀ KIẾN TRÚC LÝ THUYẾT

## MoMo Hụi Marketplace — Đội 23KDL (TD26-CR39PQ)

**Phiên bản:** 1.1 · **Ngày:** 02/12/2026  
**Cơ sở:** `LO_TRINH_MoMo_Hui_v2.md` của nhóm.  
**Phạm vi:** Problem Formulation, biến và vector, công thức, lý do lựa chọn, chính sách quyết định, kiến trúc Risk–Eligibility–Recommendation và kiểm định.

> **Quy ước tính xác thực.** `[ĐÃ CHỐT]` là nội dung được ghi trong đặc tả nhóm. `[THAM SỐ GIẢ ĐỊNH]` là giá trị khởi đầu/minh họa, chưa phải kết quả thực nghiệm. `[CẦN KIỂM CHỨNG]` là chi tiết phải được xác nhận bằng code hoặc dữ liệu trước khi tuyên bố đã đạt. Các ngưỡng kiểm định là mục tiêu nội bộ, không phải kết quả đã đạt.

---

# 0\. TỔNG QUAN BÀI TOÁN

## 0.1. Dự án đang giải quyết vấn đề gì?

MoMo Hụi Marketplace là sàn kết nối các dây hụi do cộng đồng tạo ra. Hệ thống có hai năng lực AI cốt lõi:

- **Thuật toán A — Risk & Eligibility:** ước lượng rủi ro vỡ hụi của từng người, chuyển xác suất thành Hụi Score 0–100, tính điểm tối thiểu riêng cho từng dây hụi (và từng kỳ nhận), sau đó quyết định người dùng có đủ điều kiện tham gia hay không.  
- **Thuật toán B — Segmentation & Recommendation:** phân khúc nhu cầu người dùng, chỉ xét các dây đã đủ điều kiện, xếp hạng theo độ phù hợp và đa dạng hóa danh sách đề xuất.

Nền tảng không làm chủ hụi, không giữ tiền hụi và không bảo lãnh nghĩa vụ của thành viên. MVP mô phỏng, không thực hiện giao dịch tiền thật.

## 0.2. Cơ chế hụi được mô hình hóa

Một dây hụi $g$ có ${N}_{g}$ người/phần và ${N}_{g}$ kỳ. Mỗi thành viên góp ${c}_{g}$ VNĐ mỗi kỳ. Mỗi kỳ một người nhận bát hụi:

\[ Pot\_g=N\_gc\_g. \]

Mỗi người phải góp tổng cộng ${N}_{g}{c}_{g}$ nếu hoàn thành toàn bộ dây. Người nhận ở kỳ $k$ vẫn còn nghĩa vụ góp các kỳ sau:

\[ RemainingOwed\_{g,k}=c\_g(N\_g-k). \]

Do đó, người nhận sớm còn nghĩa vụ lớn hơn người nhận muộn. Với định nghĩa phơi nhiễm của dự án:

\[ EAD\_{g,1}\\ge EAD\_{g,2}\\ge\\cdots\\ge EAD\_{g,N\_g}=0. \]

Đây là trực giác kinh tế làm nền cho ý tưởng quan trọng nhất: **ngưỡng tham gia phải phụ thuộc vào quy mô dây và vị trí nhận hụi, không nên cố định giống nhau cho mọi trường hợp.**

## 0.3. Phát biểu toán học tổng quát

Ký hiệu:

- \(\mathcal U\): tập người dùng; \(u\in\mathcal U\).
- \(\mathcal G\): tập dây hụi; \(g\in\mathcal G\).  
- $k\in \{1,\ldots ,{N}_{g}\}$: kỳ nhận.  
- \(\mathbf x_u\): vector đặc trưng rủi ro.
- \(\mathbf z_u\): vector sở thích/hành vi.

Hệ thống cần xây dựng:

\[ \\mathbf x\_u\\mapsto PD\_u\\mapsto S\_u, \]

\[ (c\_g,N\_g,p\_g,k)\\mapsto EAD\_{g,k}\\mapsto T\_{g,k}, \]

\[ (u,g,k)\\mapsto E(u,g,k), \]

\[ u\\mapsto TopK(u). \]

Trong đó $P{D}_{u}$ là xác suất vỡ hụi trong 12 tháng; ${S}_{u}\in [0,100]$ là Hụi Score; ${T}_{g,k}$ là điểm tối thiểu của dây ở kỳ nhận $k$; $E$ là bộ quyết định đủ điều kiện; $TopK$ là các dây phù hợp nhất trong tập đã qua Eligibility.

---

# 1\. TỪ ĐIỂN KÝ HIỆU VÀ BIẾN

## 1.1. Ký hiệu cấp người dùng

| Ký hiệu / tên | Định nghĩa | Đơn vị / miền | Dùng ở đâu |
| :---- | :---- | :---- | :---- |
| $u$, `user_id` | Định danh người dùng | ID | Khóa dữ liệu |
| \(\mathbf x_u\) | Vector đặc trưng rủi ro | Vector số | Risk Model |
| \(\mathbf z_u\) | Vector sở thích và hành vi | Vector số/phân loại | K-Means, Recommendation |
| $P{D}_{u}$ | Xác suất vỡ hụi dự báo trong 12 tháng | \[0,1\] | Risk Model |
| $odd{s}_{u}$ | Odds tốt/xấu | $(0,\infty )$ | Chuyển PD thành Score |
| ${S}_{u}$ | Hụi Score | \[0,100\] | Eligibility |
| $s(u)$ | Nhãn cụm K-Means của người dùng | Nhãn rời rạc | Trọng số Recommendation |
| ${c}_{u}^{pref}$ | Mức góp mong muốn | VNĐ/kỳ | ${f}_{amt}$ |
| ${D}_{u}^{pref}$ | Thời hạn mong muốn | Tháng | ${f}_{dur}$ |
| ${H}_{u}$ | Mốc thời gian mục tiêu | Tháng | ${f}_{goal}$ |
| ${c}^{max}({S}_{u},{N}_{g},{p}_{g})$ | Mức góp tối đa theo Score người dùng và cấu trúc dây ${N}_{g},{p}_{g}$ | VNĐ/kỳ | Lọc ứng viên |
| `tenure_months` | Tuổi tài khoản | Tháng | Risk, hồ sơ mỏng |
| `inflow_month_avg` | Dòng tiền vào trung bình tháng | VNĐ/tháng | Khả năng chi trả |
| `balance_avg` | Số dư trung bình | VNĐ | Đệm thanh khoản |
| `obligations` | Nghĩa vụ hiện có | VNĐ/tháng sau chuẩn hóa | Affordability |
| `active_groups` | Số dây đang tham gia | Số nguyên | Eligibility |

## 1.2. Vector rủi ro \(\mathbf x_u\)

Đặc tả nhóm chốt tám đặc trưng:

\[ \\mathbf{x}\_u= \\begin{bmatrix} \\texttt{on\_time\_rate\_s}\\ \\texttt{max\_days\_late\_12m}\\ \\texttt{n\_missed\_12m}\\ \\texttt{log\_inflow}\\ \\texttt{inflow\_cv}\\ \\texttt{burden\_ratio}\\ \\texttt{buffer\_months}\\ \\texttt{tenure\_months} \\end{bmatrix}. \]

### (1) `on_time_rate_s` — tỷ lệ đúng hạn có làm trơn

\[ x\_{u1}=\\frac{n^{on\_time}\_u+\\alpha} {n^{period}\_u+\\alpha+\\beta},\\qquad \\alpha=4,\\ \\beta=1. \]

- ${n}_{u}^{on\_time}$: số kỳ thanh toán đúng hạn.  
- ${n}_{u}^{period}$: số kỳ thanh toán quan sát được.  
- $\alpha ,\beta$: tham số prior Beta.  
- Giá trị càng cao, rủi ro dự kiến càng thấp.

**Lý do làm trơn:** người chỉ có một kỳ đúng hạn không nên được đánh giá chắc chắn tương đương người có 12 kỳ đều đúng hạn. Beta smoothing kéo tỷ lệ của hồ sơ ít quan sát về prior, hạn chế sự tự tin quá mức. Với $\alpha =4,\beta =1$, prior mean là 0,8. Đây là lựa chọn khởi đầu cần kiểm tra độ nhạy.

### (2) `max_days_late_12m` — số ngày trễ lớn nhất

\[ x\_{u2}=\\max\_{t\\in W\_{obs}}days\_late\_{u,t}. \]

${W}_{obs}$ là cửa sổ quan sát. Giá trị cao biểu thị đã từng có một lần trễ nghiêm trọng; hướng rủi ro dự kiến tăng.

### (3) `n_missed_12m` — số kỳ bỏ lỡ

\[ x\_{u3}=\\sum\_{t\\in W\_{obs}}\\mathbb 1\[status\_{u,t}=\\texttt{missed}\]. \]

Đây là biến đếm số kỳ không thực hiện nghĩa vụ; càng cao, rủi ro dự kiến càng cao.

### (4) `log_inflow` — log dòng tiền vào

\[ x\_{u4}=\\ln(inflow\_month\_avg\_u+1). \]

Cộng 1 tránh $\ln 0$. Log giảm độ lệch phải và làm giảm ảnh hưởng của các giá trị tiền tệ cực lớn. Đơn vị tiền phải nhất quán trước khi log.

### (5) `inflow_cv` — hệ số biến thiên dòng tiền

\[ x\_{u5}=\\frac{SD(inflow\_{u,1:12})}{Mean(inflow\_{u,1:12})}. \]

Đại lượng không đơn vị; đo biến động tương đối. Giá trị cao biểu thị dòng tiền thiếu ổn định. Cần xử lý riêng trường hợp trung bình bằng 0\.

### (6) `burden_ratio` — tỷ lệ gánh nặng

\[ x\_{u6}=\\min\\left(\\frac{obligations\_u}{inflow\_u+\\varepsilon},3\\right). \]

$\varepsilon >0$ là hằng số kỹ thuật chống chia 0, phải được định nghĩa trong code. Cắt trần ở 3 nhằm hạn chế ngoại lai. Tỷ lệ cao nghĩa là phần dòng tiền đã bị cam kết lớn.

### (7) `buffer_months` — số tháng đệm thanh khoản

\[ x\_{u7}=\\min\\left(\\frac{balance\_avg\_u}{obligations\_u+\\varepsilon},12\\right). \]

Đây là proxy số tháng mà số dư trung bình có thể trang trải nghĩa vụ. Giá trị cao dự kiến giảm rủi ro. Trường hợp nghĩa vụ bằng 0 cần quy tắc riêng, không để Inf/NaN.

### (8) `tenure_months` — tuổi tài khoản

Số tháng từ ngày tạo tài khoản đến thời điểm chốt quan sát. Đặc tả xem lịch sử dài hơn là tín hiệu có thêm bằng chứng quan sát. Không dùng tuổi, giới tính hay vùng miền làm biến rủi ro.

### Hướng tác động dự kiến

| Đặc trưng | Khi tăng, rủi ro dự kiến | Giải thích |
| :---- | :---- | :---- |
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

\[ \\mathbf z\_u= \[ \\texttt{log\_pref\_c}, \\texttt{pref\_duration\_m}, onehot(\\texttt{goal}), \\texttt{goal\_horizon\_m}, \\texttt{n\_views}, \\texttt{n\_saves}, \\texttt{save\_rate}, \\texttt{avg\_c\_viewed\_log} \]. \]

- `log_pref_c`: log mức góp mong muốn.  
- `pref_duration_m`: thời hạn dây mong muốn.  
- `goal`: mục tiêu tài chính, one-hot.  
- `goal_horizon_m`: thời hạn mục tiêu.  
- `n_views`, `n_saves`: số lượt xem và lưu.  
- `save_rate`: tỷ lệ lưu trên xem, theo định nghĩa dữ liệu nhất quán.  
- `avg_c_viewed_log`: trung bình log mức góp của dây đã xem.

**Tách biệt bắt buộc:** không đưa ${S}_{u}$, $P{D}_{u}$, lịch sử trễ hạn hay đặc trưng rủi ro vào ma trận phân khúc. K-Means phải mô tả nhu cầu/hành vi, không trở thành một bộ phân cụm rủi ro trá hình.

## 1.4. Biến ở cấp dây hụi

| Ký hiệu | Định nghĩa | Đơn vị |
| :---- | :---- | :---- |
| $g$, `group_id` | ID dây hụi | ID |
| ${c}_{g}$ | Mức góp mỗi kỳ | VNĐ/kỳ |
| ${N}_{g}$ | Số thành viên / phần / kỳ | Người, kỳ |
| ${p}_{g}$ | Độ dài một kỳ | Tháng |
| ${M}_{g}={N}_{g}{p}_{g}$ | Tổng thời gian dây | Tháng |
| $Po{t}_{g}={N}_{g}{c}_{g}$ | Bát hụi | VNĐ |
| $k$ | Kỳ nhận hụi | 1…${N}_{g}$ |
| $EA{D}_{g,k}$ | Nghĩa vụ còn lại sau khi nhận ở kỳ k | VNĐ |
| ${o}_{g}$ | Chủ hụi | ID |
| ${S}_{{o}_{g}}$ | Score chủ hụi | 0–100 |
| `filled` | Số chỗ đã có người | Người |
| `fill_rate` | Tỷ lệ lấp đầy | \[0,1\] |
| ${T}_{g},{T}_{g,k}$ | Ngưỡng tối thiểu chung / theo kỳ | 0–100 |

\[ fill\_g=\\frac{filled\_g}{N\_g},\\qquad 0\\le filled\_g\\le N\_g. \]

---

# 2\. DỮ LIỆU, NHÃN VÀ CHỐNG RÒ RỈ

## 2.1. Các bảng dữ liệu

| Bảng | Nội dung | Vai trò |
| :---- | :---- | :---- |
| `users` | Hồ sơ, tuổi tài khoản, dòng tiền | Hồ sơ cơ sở |
| `payments_monthly` | Lịch sử thanh toán 24 tháng | Feature và nhãn |
| `user_prefs` | Mức góp, thời hạn, mục tiêu | Sở thích |
| `hui_groups` | $c,N,p$, chỗ trống, chủ hụi | Đặc trưng dây |
| `interactions` | Xem, lưu, tham gia | Hành vi Recommendation |

## 2.2. Cửa sổ thời gian

Đặc tả chia:

\[ W\_{obs}={1,\\ldots,12},\\qquad W\_{label}={13,\\ldots,24}. \]

Tháng 1–12 chỉ dùng tạo đặc trưng. Tháng 13–24 dùng tạo nhãn:

\[ Y\_u= \\begin{cases} 1,&\\text{vỡ hụi trong cửa sổ kết quả},\\ 0,&\\text{không vỡ hụi}. \\end{cases} \]

Quy tắc vỡ hụi mô phỏng (L8): không góp 2 kỳ liên tiếp hoặc trễ quá 60 ngày.

**Chống leakage:** không dùng bất kỳ thông tin tháng 13–24 nào để tạo \(\mathbf x_u\). Nếu feature nhìn thấy tương lai thì AUC có thể cao giả tạo và không phản ánh dự báo thật.

## 2.3. Dữ liệu mô phỏng có biến ẩn và cơ chế sinh lựa chọn

Quy mô dữ liệu mô phỏng `[ĐÃ CHỐT]`: 5.000 người dùng, 150 dây hụi, 24 tháng lịch sử thanh toán (khoảng 120.000 dòng) và khoảng 30.000 tương tác.

### Cơ chế sinh dữ liệu rủi ro (Risk Generator)

Mỗi người dùng $u$ được gán một nhóm hành vi (`archetype`) và biến rủi ro ẩn ${r}_{u}$ (không đưa vào tập đặc trưng của mô hình):

\[ \\text{archetype}\_u\\sim\\mathrm{Cat}(\\boldsymbol\\pi),\\qquad r\_u\\mid\\text{archetype}*u=a\\sim\\mathcal N(\\mu\_a,1), \] \[ \\ln(\\text{inflow}u)\\sim\\mathcal N(\\mu{\\text{inc}}-0.3r\_u,0.5^2), \] \[ \\Pr(\\text{trễ}*{u,t}=1\\mid r\_u,\\text{burden}\_u)= \\sigma(\\alpha\_0+\\alpha\_1r\_u+\\alpha\_2\\text{burden}\_u+\\varepsilon\_t), \] \[ \\Pr(Y\_u=1\\mid\\tilde{\\mathbf x}*u,r\_u)= \\sigma\\left(\\gamma\_0+\\sum\_j\\gamma\_j\\tilde x*{uj}+0.5r\_u\\right). \]

Trong đó \(\boldsymbol\pi\) là vector xác suất archetype; ${\mu }_{a}$ là trung bình rủi ro của archetype $a$; ${\varepsilon }_{t}$ là nhiễu thời gian có phân phối và seed được lưu trong cấu hình; ${\tilde{x}}_{uj}$ là đặc trưng chuẩn hóa tổng hợp **chỉ từ tháng 1–12**. Hằng số ${\gamma }_{0}$ được hiệu chỉnh bằng tìm kiếm số để tỷ lệ vỡ hụi chung xấp xỉ 8%. Hành vi tháng 13–24 được sinh tương thích với nhãn ${Y}_{u}$ (người vỡ hụi có tối thiểu 2 kỳ `missed` liên tiếp hoặc trễ quá 60 ngày), bảo đảm nhãn chỉ quan sát được trong ${W}_{label}$. Các hệ số thật ${\gamma }_{j}$, quy ước dấu, tham số phân phối và seed được lưu trong `truth.json` để kiểm chứng dấu hệ số ước lượng.

Tập dữ liệu mô phỏng cài các kịch bản biên: 10% hồ sơ mỏng (`tenure_months` \< 3), 5% thiếu `inflow`, và 2% ngoại lai. Trước khi binning/chuẩn hóa áp dụng winsorize ở phân vị p1–p99; các ngưỡng winsorize phải fit trên train và áp dụng nguyên trạng cho validation/test để tránh leakage. Tỷ lệ vỡ hụi phải tăng đơn điệu theo archetype rủi ro (theo thứ tự ${\mu }_{a}$); nếu không, cần hiệu chỉnh bộ sinh.

### Cơ chế sinh lựa chọn (Choice Generator cho Recommendation)

Để tránh vòng lặp tự khẳng định khi đánh giá thuật toán đề xuất, hành vi tương tác (`view`, `save`, `join`) được sinh từ mô hình lựa chọn rời rạc (Multinomial Logit / Gumbel-max) trên tập ứng viên \(\mathcal C_u\):

\[ \\Pr(u\\text{ chọn }g\\mid\\mathcal C\_u)= \\frac{\\exp(U^*{ug})}{\\sum{g'\\in\\mathcal C\_u}\\exp(U^*\_{ug'})}. \]

Hàm tiện ích ẩn ${U}_{ug}^{*}$ được thiết kế có **dạng hàm khác** hàm xếp hạng $R(u,g)$ (ví dụ: dạng bậc thang theo ngân sách, cộng nhiễu Gumbel) và lưu tham số vào `choice_truth.json`. Công thức softmax mô tả một lựa chọn đơn trong một lượt quyết định. Để sinh ba sự kiện `view`, `save`, `join` theo phễu, cần mô phỏng thành các bước/lượt có điều kiện (ví dụ `save` chỉ sau `view`, `join` chỉ sau `save` hoặc có xác suất chuyển tiếp riêng), không xem chúng là ba nhãn loại trừ lẫn nhau trong cùng một lượt. Mức góp mong muốn `pref_contribution` được sinh có điều kiện tương quan với `inflow` trong không gian log-log, với nhiễu chuẩn có độ lệch chuẩn 0.3, thay vì sinh độc lập. Dải cấu hình dây: $c\in \{100k,200k,500k,1tr,2tr,5tr\}$, $N\in \{6,10,12,15,20,24\}$, $p\in \{0.5,1\}$ tháng.

> **Lưu ý về tính khái quát:** Kết quả tốt trên dữ liệu mô phỏng chứng minh mô hình khôi phục đúng cơ chế sinh và vượt baseline trong môi trường kiểm soát, không tự động chứng minh hiệu quả trên hành vi người dùng thật.

## 2.4. Chia tập

\[ Train:Valid:Test=60:20:20. \]

Chia phân tầng theo nhãn, `random_state=42`. Train để fit binning và model; validation để chọn siêu tham số, calibration và hiệu chỉnh chính sách; test được khóa đến đánh giá cuối. Không dùng test để lựa chọn tham số rồi báo lại test như kết quả độc lập.

---

# 3\. THUẬT TOÁN A — ƯỚC LƯỢNG PD VÀ HỤI SCORE

## 3.1. Mục tiêu

\[ PD\_u=P(Y\_u=1\\mid\\mathbf x\_u). \]

PD là xác suất vỡ hụi trong 12 tháng. Vì PD đi trực tiếp vào Expected Loss, mô hình phải vừa phân biệt được rủi ro vừa được hiệu chỉnh xác suất.

## 3.2. Logistic Regression trên đặc trưng WoE

Để đồng bộ dấu với quy ước WoE (Mục 3.3) và công thức Scorecard (Mục 3.7), mô hình được phát biểu theo xác suất **không vỡ hụi (Good)** $1-P{D}_{u}$, tức log-odds tốt/xấu:

\[ 1-PD\_u=\\sigma\\left(\\beta\_0+\\sum\_{j=1}^m\\beta\_jWoE\_j(x\_{uj})\\right),\\quad \\sigma(t)=\\frac{1}{1+e^{-t}}, \] \[ \\ln\\frac{1-PD\_u}{PD\_u}=\\beta\_0+\\sum\_{j=1}^m\\beta\_jWoE\_j(x\_{uj}),\\qquad PD\_u=\\frac{1}{1+\\exp(\\beta\_0+\\sum\_j\\beta\_jWoE\_j(x\_{uj}))}. \]

- ${\beta }_{0}$: intercept của log-odds tốt/xấu.  
- ${\beta }_{j}$: hệ số đặc trưng $j$.  
- $m$: số đặc trưng sau sàng lọc IV và tương quan.  
- $Wo{E}_{j}({x}_{uj})$: WoE của bin chứa giá trị đặc trưng.

**Vì sao chọn Logistic Regression trên WoE?** Đầu ra xác suất thuộc $(0,1)$, phù hợp Expected Loss; hệ số tuyến tính trên log-odds dễ kiểm tra với `truth.json`; WoE tạo scorecard cộng điểm; mô hình dễ kiểm toán; L2 hạn chế hệ số cực đoan và overfit.

## 3.3. WoE — Weight of Evidence

Quy ước `[ĐÃ CHỐT]`: **Good:** $Y=0$, không vỡ hụi trong ${W}_{label}$; **Bad:** $Y=1$, vỡ hụi trong ${W}_{label}$.

\[ WoE\_{j,b}=\\ln\\left(\\frac{G\_b/G}{B\_b/B}\\right)=\\ln\\frac{%good\_b}{%bad\_b}, \]

với ${G}_{b},{B}_{b}$ là số hồ sơ good/bad trong bin $b$, $G,B$ là tổng số good/bad trên train (cộng smoothing khi tử/mẫu bằng 0). Với quy ước này, bin an toàn hơn có WoE dương hơn.

Mỗi biến liên tục chia 3–6 bin đơn điệu (ưu tiên `optbinning.OptimalBinning(monotonic_trend="auto_asc_desc")`, có bin missing riêng). Hướng tăng/giảm phải phù hợp quan hệ quan sát và nghiệp vụ; không mặc định mọi biến tăng theo giá trị thô.

### Information Value

\[ IV\_j=\\sum\_b(%good\_b-%bad\_b)WoE\_{j,b}. \]

Vùng sàng lọc tham khảo: $0.02\leq I{V}_{j}\leq 0.5$. IV thấp thường yếu tín hiệu; IV quá cao cần rà leakage/overfit. Lọc đa cộng tuyến khi $|\rho |>0.7$, ưu tiên IV cao hoặc dễ giải thích.

## 3.4. Logistic Regression có L2 và quy ước dấu khi lập trình

Huấn luyện `LogisticRegression(C, penalty="l2")` trên đặc trưng WoE; chọn $C$ bằng 5-fold CV theo AUC trên train. Trong scikit-learn, $C$ càng nhỏ thì regularization càng mạnh. Baseline `[ĐÃ CHỐT]`: `Pipeline(StandardScaler, LogisticRegression)` trên đặc trưng thô chưa binning.

**Đối chiếu dấu với `truth.json` ở hai mức tương đương:** `truth.json` lưu ${\gamma }_{j}$ trên đặc trưng thô chuẩn hóa ${\tilde{x}}_{uj}$, dự báo rủi ro $Y=1$ (vỡ hụi). (a) Với baseline Logistic Regression trên đặc trưng thô và nhãn $Y=1$ là Bad, kiểm tra \(\operatorname{sign}(\hat\beta_j^{raw})=\operatorname{sign}(\gamma_j)\). (b) Với WoE Scorecard, ${\tilde{\beta }}_{j}$ là hệ số log-odds Good/Bad; chiều tác động hiệu dụng của biến thô lên rủi ro được kiểm tra bằng \(\operatorname{sign}(-\tilde\beta_j\cdot\operatorname{sign}(\Delta WoE_j/\Delta x_j))=\operatorname{sign}(\gamma_j)\). Tương đương, khi ${x}_{j}$ tăng, điểm thành phần `points_{j,b}` phải biến thiên ngược chiều với ${\gamma }_{j}$, theo chiều đơn điệu của ánh xạ WoE đã học. Dấu WoE theo từng bin phải được xác định từ bảng binning thực tế; không áp đặt ${\beta }_{j}>0$ cho mọi biến nếu chiều WoE khác nhau. Khi dùng scikit-learn với `y=1` là Bad trên mô hình WoE, ${\beta }_{0}=-{\beta }_{0}^{sk},\ {\beta }_{j}=-{\beta }_{j}^{sk}$ để chuyển sang quy ước log-odds Good/Bad. Với baseline thô, không đổi dấu: so trực tiếp hệ số ước lượng với ${\gamma }_{j}$. Sai khác dấu là tín hiệu cần điều tra binning, đa cộng tuyến, regularization, cỡ mẫu và seed; không ép dấu máy móc.

## 3.5. Hiệu chỉnh xác suất (Calibration)

AUC cao chỉ phản ánh xếp hạng, không bảo đảm xác suất khớp tần suất vỡ hụi. Vì $P{D}_{u}$ đi vào Expected Loss, calibration phải đánh giá/fit trên validation.

- Đánh giá bằng reliability curve 10 bin, Brier score và ECE.  
- Nếu lệch, ưu tiên Platt/sigmoid calibration. Viết phép biến đổi theo log-odds tốt/xấu: \[ \\ln\\frac{1-PD\_u^{cal}}{PD\_u^{cal}}=a\\ln\\frac{1-PD\_u^{raw}}{PD\_u^{raw}}+b,\\quad a\>0. \] Khi đó scorecard vẫn cộng điểm với ${\tilde{\beta }}_{0}=a{\beta }_{0}+b$, ${\tilde{\beta }}_{j}=a{\beta }_{j}$. Nếu thư viện fit sigmoid theo chiều xác suất Bad, phải đổi dấu/intercept đúng quy ước trước khi dùng; không chép thẳng hệ số thư viện. Tính phân rã cộng điểm được bảo toàn chính xác chỉ khi calibration affine theo log-odds và $a>0$.  
- Isotonic chỉ đối chiếu khi validation đủ lớn vì dễ overfit mẫu nhỏ; hàm bậc thang phi tuyến không biểu diễn chính xác bằng scorecard cộng điểm tuyến tính. Cấu hình chính dùng Platt nếu cần calibration.

## 3.6. Chuyển PD thành Hụi Score

Odds tốt/xấu: $odd{s}_{u}=(1-P{D}_{u})/P{D}_{u}$.

\[ \\boxed{S\_u^{raw}=A+\\frac{PDO}{\\ln2}\\ln\\frac{odds\_u}{odds\_0},\\qquad S\_u=\\operatorname{clip}(\\operatorname{round}(S\_u^{raw}),0,100)} \]

Tham số `[ĐÃ CHỐT]`: $A=60$ là điểm neo; $odd{s}_{0}=20$, tương ứng \(PD_0=1/21\approx4.7619\%\); $PDO=10$ là số điểm tăng khi odds tốt/xấu tăng gấp đôi. Vì $\ln (2)$ tăng thêm khi odds gấp đôi, Score tăng đúng PDO.

\[ \\boxed{PD(S)=\\frac{1}{1+odds\_0e^{(S-A)\\ln2/PDO}}} \]

| $P{D}_{u}$ 12 tháng | 1% | 2% | 5% | 10% | 20% | 30% |
| :---- | ----: | ----: | ----: | ----: | ----: | ----: |
| Score chính xác | 83,07 | 72,93 | 59,26 | 48,48 | 36,78 | 29,00 |
| **Score làm tròn** | **83** | **73** | **59** | **48** | **37** | **29** |

## 3.7. Scorecard phân rã điểm và giải thích

Gọi \((\tilde\beta_0,\tilde\beta_1,\dots,\tilde\beta_m)\) là hệ số log-odds tốt/xấu sau Platt (nếu không calibration thì bằng hệ số gốc). Phân bổ intercept và hằng số thang đo đều cho $m$ đặc trưng:

\[ points\_{j,b}=\\frac{PDO}{\\ln2}\\left(\\tilde\\beta\_jWoE\_{j,b}+\\frac{\\tilde\\beta\_0}{m}\\right)+\\frac{A-\\frac{PDO}{\\ln2}\\ln odds\_0}{m}. \]

\[ \\boxed{S\_u^{raw}=\\sum\_{j=1}^m points\_{j,b\_j(u)},\\qquad S\_u=\\operatorname{clip}(\\operatorname{round}(S\_u^{raw}),0,100)} \]

Trong đó ${b}_{j}(u)$ là bin của người dùng ở đặc trưng $j$. Cộng điểm ở dạng số thực rồi mới làm tròn và clip; nếu UI hiển thị điểm thành phần nguyên, phải có quy tắc phân bổ phần dư để tổng hiển thị khớp Score.

### Mã lý do và gợi ý cải thiện

\[ LossPoints\_{u,j}=\\max\_b points\_{j,b}-points\_{j,b\_j(u)},\\qquad \\Delta S\_{u,j}=S\_u^{(j\\rightarrow b\_{better})}-S\_u. \]

Chọn 3 đặc trưng có `LossPoints` lớn nhất làm mã lý do. Chỉ gợi ý thay đổi có thể thực hiện bằng hành vi (đóng đúng hạn, giảm gánh nặng, tăng bộ đệm thanh khoản); không dùng thuộc tính bất biến. Tính $\Delta S$ trực tiếp từ `scorecard.json`.

---

# 4\. THUẬT TOÁN A — EAD, EXPECTED LOSS VÀ NGƯỠNG TỐI THIỂU

## 4.1. EAD theo kỳ nhận

\[ \\boxed{EAD\_{g,k}=c\_g(N\_g-k)} \]

Trong đó:

- ${c}_{g}$: tiền góp mỗi kỳ;  
- ${N}_{g}$: tổng số kỳ;  
- $k$: kỳ nhận;  
- ${N}_{g}-k$: số kỳ còn phải góp sau khi nhận.

Trường hợp xấu nhất:

\[ EAD\_g=EAD\_{g,1}=c\_g(N\_g-1). \]

EAD được chọn thay cho bát hụi ${N}_{g}{c}_{g}$ vì nó biểu diễn nghĩa vụ còn lại sau khi đã nhận. Đây là proxy giản lược; chưa mô hình hóa đầy đủ dòng tiền, thu hồi, nộp thay, tương quan vỡ hụi hay tranh chấp.

## 4.2. Expected Loss

\[ \\boxed{EL=PD\\times EAD\\times LGD} \]

- $PD$: xác suất vỡ nghĩa vụ trong chân trời xét.  
- $EAD$: số tiền phơi nhiễm.  
- $LGD$: tỷ lệ tổn thất không thu hồi được, \[0,1\].  
- $EL$: tổn thất kỳ vọng, VNĐ.

Ví dụ minh họa: $PD=0.05$, $EAD=10,000,000$, $LGD=0.6$ thì $EL=300,000$ VNĐ.

**Vì sao dùng tích này?** Nó tách ba nguồn rủi ro: xác suất xảy ra, quy mô tiền chịu rủi ro và tỷ lệ mất mát sau thu hồi. Người có PD thấp vẫn có thể không phù hợp với EAD lớn; dây nhỏ có thể chịu PD cao hơn trong cùng ngân sách.

## 4.3. Ngân sách tổn thất ${B}_{0}$

Chính sách yêu cầu:

\[ EL\\le B\_0. \]

Suy ra:

\[ PD\\le\\frac{B\_0}{EAD\_gLGD}. \]

Đặc tả bổ sung trần xác suất:

\[ \\boxed{ PD\_g^{max}= \\min\\left(PD\_{cap},\\frac{B\_0}{EAD\_gLGD}\\right) } \]

- ${B}_{0}$: ngân sách tổn thất kỳ vọng tối đa mỗi chỗ.  
- $P{D}_{cap}$: trần xác suất độc lập.  
- `min`: lấy giới hạn nghiêm ngặt hơn.

PD cap cần thiết vì khi EAD rất nhỏ, tỷ số ngân sách / phơi nhiễm có thể rất lớn; cap ngăn chính sách chấp nhận xác suất quá cao.

**Tham số minh họa trong đặc tả:** ${B}_{0}=300,000$ VNĐ; $LGD=0.6$; \(PD_{cap}=30\%\); ${T}_{min}=35$; ${T}_{max}=90$. Đây là giả định ban đầu, cần backtest; không phải mức đã được chứng minh tối ưu.

## 4.4. Quy đổi chân trời bằng hazard không đổi

Risk Model dự báo PD 12 tháng, còn dây có thời hạn:

\[ M\_g=N\_gp\_g\\quad\\text{(tháng)}. \]

Gọi ${h}_{g}$ là hazard tháng không đổi. Xác suất sống sót mỗi tháng là $1-{h}_{g}$; qua ${M}_{g}$ tháng là $(1-{h}_{g}{)}^{{M}_{g}}$. Do đó:

\[ PD\_g^{max}=1-(1-h\_g)^{M\_g}. \]

Giải ra:

\[ \\boxed{h\_g=1-(1-PD\_g^{max})^{1/M\_g}}. \]

Quy về 12 tháng:

\[ \\boxed{PD\_{12,g}^{max}=1-(1-h\_g)^{12} \=1-(1-PD\_g^{max})^{12/M\_g}}. \]

**Vì sao hazard?** Cho phép so sánh dây 6, 12 hoặc 24 tháng trên cùng chân trời PD 12 tháng, có công thức đóng và không cần huấn luyện một model riêng cho mỗi thời hạn.

**Giới hạn:** hazard không đổi giả định xác suất có điều kiện mỗi tháng không thay đổi. Thực tế rủi ro có thể tăng/giảm theo thời gian, kỳ nhận, mùa vụ, cú sốc thu nhập hoặc vỡ hụi của người khác. Đây là giả định đơn giản hóa của MVP, không phải sự thật đã xác nhận.

## 4.5. Ngưỡng Score của dây

\[ \\boxed{ T\_g^{raw}=S(PD\_{12,g}^{max}),\\qquad T\_g=\\operatorname{clip}(\\operatorname{round}(T\_g^{raw}),T\_{min},T\_{max}) } \]

Do $PD(S)$ giảm khi Score tăng:

- EAD lớn hơn → PD tối đa được phép nhỏ hơn;  
- PD tối đa nhỏ hơn → Score tối thiểu cao hơn;  
- dây dài hơn có thể tạo rủi ro tích lũy lớn hơn theo giả định hazard;  
- ${T}_{min}$ ngăn ngưỡng quá thấp;  
- ${T}_{max}$ giới hạn ngưỡng hiển thị.

Phải phân biệt:

- ${T}_{g}^{raw}=S(P{D}_{12,g}^{max})$: ngưỡng liên tục trước khi làm tròn/kẹp;  
- \(T_g=\operatorname{clip}(\operatorname{round}(T_g^{raw}),T_{min},T_{max})\): ngưỡng nguyên dùng cho Eligibility/UI.

Luật chặn niêm yết kiểm tra trên giá trị thô liên tục: nếu ${T}_{g}^{raw}>{T}_{max}$, đặc tả yêu cầu **không cho niêm yết** (không dùng giá trị sau làm tròn hoặc sau kẹp để bỏ qua điều kiện này) và gợi ý giảm mức góp / quy mô. Không được hiểu việc kẹp về 90 là tự động làm dây quá rủi ro trở nên an toàn.

## 4.6. Ngưỡng theo kỳ nhận và nghiệm biên kỳ cuối

\[ PD\_{g,k}^{max}=\\begin{cases} \\min\\left(PD\_{cap},\\dfrac{B\_0}{EAD\_{g,k}LGD}\\right),\&k\<N\_g\\ (EAD\_{g,k}\>0),\\\[6pt\] PD\_{cap},\&k=N\_g\\ (EAD\_{g,N\_g}=0). \\end{cases} \]

Khi $EAD\rightarrow {0}^{+}$, ${B}_{0}/(EAD\cdot LGD)\rightarrow +\infty$ với ${B}_{0},LGD>0$, nên giới hạn của hàm min bằng $P{D}_{cap}$. Nhánh biên tránh chia 0 và giữ hàm liên tục, không giảm theo $k$.

Giả định hazard tháng không đổi trong thời hạn ${M}_{g}={N}_{g}{p}_{g}$: \[ h\_{g,k}=1-(1-PD\_{g,k}^{max})^{1/M\_g},\\quad PD\_{12,g,k}^{max}=1-(1-h\_{g,k})^{12}. \] \[ \\boxed{T\_{g,k}=\\operatorname{clip}\\left(\\operatorname{round}(S(PD\_{12,g,k}^{max})),T\_{min},T\_{max}\\right)} \]

Khi $k$ tăng, EAD giảm, $P{D}^{max}$ không giảm; vì Score giảm theo PD, ${T}_{g,k}$ không tăng. Vì vậy người có điểm thấp hơn ngưỡng kỳ đầu có thể đủ điều kiện ở kỳ nhận muộn.

## 4.7. Bảng ví dụ ngưỡng (đã kiểm chứng bằng công thức đóng)

Với `[THAM SỐ GIẢ ĐỊNH]`: ${B}_{0}=300.000$ VNĐ, $LGD=0.6$, \(PD_{cap}=30\%\), ${T}_{min}=35$, ${T}_{max}=90$, ${p}_{g}=1$ tháng, làm tròn số nguyên:

| Góp/kỳ ${c}_{g}$ | Số kỳ ${N}_{g}$ | $EA{D}_{g}$ | $P{D}_{12,g}^{max}$ | ${T}_{g}^{raw}$ | ${T}_{g}$ sau kẹp | Trạng thái |
| ----: | ----: | ----: | ----: | ----: | ----: | :---- |
| 200.000 | 6 | 1,0 triệu | 51,00% | 16,20 | **35** (sàn) | Hợp lệ |
| 500.000 | 12 | 5,5 triệu | 9,09% | 50,00 | **50** | Hợp lệ |
| 1.000.000 | 12 | 11,0 triệu | 4,55% | 60,70 | **61** | Hợp lệ |
| 2.000.000 | 12 | 22,0 triệu | 2,27% | 71,04 | **71** | Hợp lệ |
| 5.000.000 | 12 | 55,0 triệu | 0,91% | 84,46 | **84** | Hợp lệ |
| 2.000.000 | 24 | 46,0 triệu | 0,55% | 91,90 | **90** (trần) | **Chặn niêm yết** (${T}_{g}^{raw}>90$) |

Dây 2.000.000 VNĐ × 12 kỳ, ${p}_{g}=1$, có dãy ngưỡng theo $k=1,\ldots ,12$, với nhánh biên $EA{D}_{g,12}=0$: \[ T\_{g,1:12}=(71,70,68,66,64,62,59,56,51,45,35,35). \]

## 4.8. Hàm ngược mức góp tối đa ${c}^{max}(S,N,p)$

Với Score nguyên $S$, cấu trúc $(N,p)$, thời hạn $M=Np$, khi tính mức góp tối đa cho màn tạo dây/gợi ý dây được phép niêm yết:

1. Nếu $S<{T}_{min}$, trả ${c}^{max}=0$.  
2. Nếu $S\geq {T}_{min}$, đặt điểm hiệu dụng ${S}_{eff}=\min\limits_{}(S,{T}_{max})$, rồi tính: \[ PD\_M=1-(1-PD(S\_{eff}))^{M/12}. \]  
3. Nếu $P{D}_{M}>P{D}_{cap}$ hoặc $N\leq 1$, trả ${c}^{max}=0$. Ngược lại: \[ \\boxed{c^{max}(S,N,p)=\\frac{B\_0}{PD\_M\\cdot LGD\\cdot(N-1)}}. \]

Việc kẹp ${S}_{eff}$ bảo đảm không dùng điểm cao hơn trần niêm yết để suy ra mức góp quá lớn; Eligibility và luật chặn niêm yết vẫn kiểm tra riêng ${T}_{g}^{raw}>{T}_{max}$. Mở rộng kỳ nhận $k<N$: thay $N-1$ bằng $N-k$. Hàm phụ thuộc đồng thời $(S,N,p)$, không phải hằng số chỉ phụ thuộc người dùng; dùng cho màn tạo dây và lọc nhanh theo kỳ 1\.

## 4.9. Hiệu chỉnh ${B}_{0}$ và backtest

Đặc tả đặt mục tiêu nội bộ:

- người dùng trung vị đủ điều kiện với khoảng 40–60% số dây;  
- tổn thất trung bình mỗi chỗ không vượt ${B}_{0}$.

\[ \\widehat{Loss}*{seat}= \\frac{1}{\|\\mathcal P\|} \\sum*{(u,g,k)\\in\\mathcal P} \\mathbb 1\[default\_u\]c\_g(N\_g-k)LGD. \]

\(\mathcal P\) là tập ghép cặp người–dây–kỳ nhận. So sánh không lọc và có Eligibility. Grid search ${B}_{0}\in \{100k,\ldots ,1tr\}$, kiểm tra độ nhạy theo $LGD$ và $P{D}_{cap}$.

Để tránh lạc quan, chọn ${B}_{0}$ trên validation; test chỉ dùng đánh giá cuối.

---

# 5\. ELIGIBILITY ENGINE — QUYẾT ĐỊNH ĐỦ ĐIỀU KIỆN

## 5.1. Đầu ra

\[ E(u,g,k)\\in {\\texttt{ELIGIBLE},\\texttt{NOT\_ELIGIBLE},\\texttt{REVIEW\_REQUIRED}}. \]

Hàm trả thêm `reasons[]`, `gap`, `score`, `threshold`.

## 5.2. Năm luật theo thứ tự

**Luật 1 — Dây đang mở, còn chỗ và chưa tham gia.** Người dùng phải chưa là thành viên của dây đó; backend áp dụng khóa duy nhất `(user_id, group_id)` để ngăn gửi yêu cầu tham gia trùng lặp. Không đạt: `NOT_ELIGIBLE`, mã `CLOSED`, `FULL` hoặc `ALREADY_JOINED`.

**Luật 2 — Giới hạn số dây.**

\[ active\_groups\_u\<3. \]

Không đạt: `NOT_ELIGIBLE`, mã `MAX_GROUPS`.

**Luật 3 — Khả năng chi trả.**

\[ \\boxed{ \\frac{ \\text{nghĩa vụ hiện có} \+\\sum\\text{góp hụi/tháng hiện tại} \+c\_g/p\_g }{ \\text{dòng tiền vào/tháng} } \\le0.30 } \]

Không đạt: `NOT_ELIGIBLE`, mã `AFFORDABILITY`.

Tử số là tổng nghĩa vụ sau khi tham gia; mẫu số là dòng tiền vào tháng. ${c}_{g}/{p}_{g}$ là tiền góp quy đổi tháng nếu ${p}_{g}$ có đơn vị tháng/kỳ. Mọi thành phần phải cùng đơn vị VNĐ/tháng. Mốc 30% là policy nội bộ MVP, không phải hằng số phổ quát.

**Luật 4 — Hồ sơ mỏng.**

\[ tenure\_months\<3 \\quad\\text{hoặc}\\quad n^{payment\_periods}\<3. \]

Nếu hồ sơ mỏng **và** ${T}_{g,k}>50$, trả `REVIEW_REQUIRED`, mã `THIN_FILE`. REVIEW biểu thị thiếu bằng chứng đủ mạnh để tự động quyết định với dây có ngưỡng cao; không phải kết luận người dùng vỡ nợ.

**Luật 5 — Score.**

\[ S\_u\\ge T\_{g,k}. \]

Đạt: `ELIGIBLE`. Không đạt: `NOT_ELIGIBLE`, mã `SCORE_BELOW`, khoảng thiếu:

\[ gap=T\_{g,k}-S\_u. \]

Biên bằng nhau được xem là đạt: $S=T\Rightarrow ELIGIBLE$; $S=T-1\Rightarrow NOT\_ELIGIBLE$.

Các luật được kiểm tra theo thứ tự, dừng ở luật đầu tiên không đạt. Điều này tạo quyết định tất định và mã lý do chính rõ ràng.

## 5.3. Chủ hụi và dây gần đủ

Chủ hụi nhận bát đầu tiên theo thỏa thuận mặc định, nên:

\[ S\_{o\_g}\\ge T\_{g,1}=T\_g. \]

Nếu ngưỡng thô vượt ${T}_{max}$, không cho niêm yết và gợi ý mức góp tối đa.

Near-miss chỉ gồm dây trượt duy nhất luật `SCORE_BELOW` với gap ≤ 10 điểm; hiển thị riêng có khóa. Mỗi dây near-miss hiển thị kèm ngưỡng ${T}_{g,k}$ tại kỳ nhận muộn nhất còn trống mà người dùng có thể tham gia (nếu tồn tại kỳ như vậy). Near-miss không phải quyền tham gia và không được đưa vào Top-K chính.

---

# 6\. THUẬT TOÁN B — K-MEANS PHÂN KHÚC NHU CẦU

## 6.1. Vai trò

K-Means được dùng đúng ba việc:

1. Persona / nhãn nhóm nhu cầu.  
2. Bộ trọng số mặc định \(\mathbf w_s\) của Recommendation.  
3. Prior phổ biến theo phân khúc ${f}_{seg}$ cho cold-start.

Không dùng K-Means để dự báo rủi ro.

## 6.2. Ma trận đặc trưng

\[ X\_{seg}\\in\\mathbb R^{n\\times d} \]

được tạo từ \(\mathbf z_u\):

- log-transform biến tiền;  
- StandardScaler; cân nhắc RobustScaler nếu còn ngoại lai;  
- one-hot `goal`;  
- nhân one-hot với $1/\sqrt{L}$, $L$ là số mức;  
- không đưa ${S}_{u}$ vào.

K-Means dùng khoảng cách Euclid nên cần chuẩn hóa: nếu không, biến tiền có thang lớn sẽ lấn át các biến \[0,1\]. Log-space khiến khác biệt tương đối giữa các mức góp có ý nghĩa hơn.

## 6.3. Hàm mục tiêu

\[ \\boxed{ \\min\_{{C\_k}*{k=1}^{K}} \\sum*{k=1}^{K}\\sum\_{\\mathbf x\_i\\in C\_k} \|\\mathbf x\_i-\\boldsymbol\\mu\_k\|\_2^2 } \]

- $K$: số cụm.  
- ${C}_{k}$: cụm thứ $k$.  
- \(\boldsymbol\mu_k\): tâm cụm.
- \(\mathbf x_i\): vector sở thích đã chuẩn hóa.

Mục tiêu giảm tổng bình phương khoảng cách trong cụm để người cùng cụm có sở thích tương đối giống nhau.

## 6.4. Chọn K và kiểm tra ổn định

Đặc tả thử $K\in \{3,4,5,6\}$, `n_init=20`, `random_state=42`. Chọn K dựa trên:

- Elbow / inertia;  
- silhouette;  
- khả năng diễn giải persona.

\[ silhouette(i)=\\frac{b(i)-a(i)}{\\max(a(i),b(i))}, \]

với $a(i)$ là khoảng cách trung bình đến điểm trong cụm mình; $b(i)$ là khoảng cách trung bình nhỏ nhất đến cụm khác.

Bootstrap 10 lần; mục tiêu ARI ≥ 0.8. Sau khi chọn cụm, profiling bằng median ở đơn vị gốc và đặt tên sau khi xem dữ liệu. Không đặt tên trước rồi ép dữ liệu theo tên.

---

# 7\. THUẬT TOÁN B — RECOMMENDATION

## 7.1. Nguyên tắc kiến trúc

\[ \\boxed{\\text{Eligibility trước}\\rightarrow\\text{Recommendation sau}} \]

Recommendation chỉ xếp hạng dây đã đủ điều kiện. Không một điểm phù hợp cao nào được phép ghi đè điều kiện an toàn.

## 7.2. Tập ứng viên

Ở chế độ mặc định (ngưỡng chung ${T}_{g}={T}_{g,1}$): \[ \\mathcal G\_u^{elig}=\\left{g\\in\\mathcal G:E(u,g)=\\texttt{ELIGIBLE}\\ \\land\\ c\_g\\le c^{max}(S\_u,N\_g,p\_g)\\right}. \]

Điều kiện ${c}_{g}\leq {c}^{max}({S}_{u},{N}_{g},{p}_{g})$ là lọc sơ bộ tương đương với ngân sách tổn thất $P{D}_{M}({S}_{u}){c}_{g}({N}_{g}-1)LGD\leq {B}_{0}$, khi ${S}_{u}\geq {T}_{min}$, $P{D}_{M}\leq P{D}_{cap}$, ${N}_{g}>1$, $LGD>0$, và trước khi xét biên kẹp/làm tròn. Quyết định cuối cùng vẫn dựa trên `E(u,g) == ELIGIBLE`; cmax không thay thế năm luật Eligibility.

> **Khi bật chọn kỳ nhận $k>1$:** Không dùng ${c}^{max}({S}_{u},{N}_{g},{p}_{g})$ tính cho kỳ 1 để lọc cứng trước `eligibility(u,g,slot=k)`, vì có thể loại nhầm dây đủ điều kiện ở kỳ muộn. Khi đó tập ứng viên là \(\mathcal G_u^{elig}=\{(g,k):E(u,g,k)=\texttt{ELIGIBLE}\}\).

## 7.3. Hàm phù hợp tổng hợp

\[ \\boxed{ R(u,g)=\\sum\_jw\_{s(u),j}f\_j(u,g) } \]

với:

\[ f\_j\\in\[0,1\],\\quad w\_{s,j}\\ge0,\\quad\\sum\_jw\_{s,j}=1. \]

$R\in [0,1]$ là điểm xếp hạng, **không phải xác suất tham gia**.

## 7.4. Sáu thành phần phù hợp

### (1) Mức góp

\[ \\boxed{ f\_{amt}= \\exp\\left( \-\\frac{(\\ln c\_g-\\ln c\_u^{pref})^2}{2\\sigma\_a^2} \\right),\\quad\\sigma\_a=\\ln2 } \]

Log-space đo chênh lệch tương đối. Gaussian bằng 1 khi mức góp khớp, giảm dần khi lệch xa, luôn thuộc (0,1\]. ${\sigma }_{a}=\ln 2$ là tham số khởi đầu biểu diễn độ rộng quanh mức mong muốn; cần kiểm chứng.

### (2) Thời hạn

\[ \\boxed{ f\_{dur}= \\exp\\left( \-\\frac{(M\_g-D\_u^{pref})^2}{2\\sigma\_d^2} \\right),\\quad\\sigma\_d=4\\text{ tháng} } \]

Hàm đối xứng vì thời hạn quá ngắn hoặc quá dài đều có thể không phù hợp. ${\sigma }_{d}$ điều khiển tốc độ giảm khi lệch thời hạn.

### (3) Mục tiêu

\[ \\boxed{ f\_{goal}= \\exp\\left(-\\frac{\\max(0,M\_g-H\_u)}{\\tau}\\right), \\quad\\tau=3 } \]

Chỉ phạt khi dây kết thúc muộn hơn mốc mục tiêu. Dây kết thúc sớm không bị phạt. Đây là hàm bất đối xứng có chủ đích vì ${H}_{u}$ được hiểu như hạn chót.

### (4) Biên an toàn

\[ \\boxed{ f\_{safe}=\\sigma\\left(\\frac{S\_u-T\_g}{5}\\right) } \]

Chia 5 điều chỉnh độ nhạy sigmoid theo chênh lệch Score. Nếu $S=T$, thành phần bằng 0.5; Score dư càng lớn thì thành phần tiến gần 1\.

**Nhất quán kỳ nhận:** nếu Eligibility xét ${T}_{g,k}$, ${f}_{safe}$ nên dùng chính ${T}_{g,k}$, không dùng ${T}_{g}$ trường hợp xấu nhất một cách không nhất quán.

### (5) Chất lượng dây

\[ \\boxed{ f\_{qual}= clip\\left( 0.5\\frac{S\_{o\_g}-T\_g}{100-T\_g} \+0.5fill\_g,\\ 0,\\ 1 \\right) } \]

Hai thành phần có trọng số bằng nhau:

- chủ hụi vượt ngưỡng bao nhiêu;  
- tỷ lệ lấp đầy dây.

Kẹp \[0,1\] để cùng thang với các thành phần khác. ${T}_{max}=90$ làm mẫu số $100-{T}_{g}$ dương. Fill rate là tín hiệu hoàn thiện / khả thi vận hành, không phải xác suất an toàn tín dụng.

### (6) Prior phân khúc

\[ \\boxed{ f\_{seg}= \\frac{\#join\_{s,b(g)}+1}{\#join\_s+\|B\|} } \]

- $s=s(u)$: phân khúc.  
- $b(g)$: bucket loại dây.  
- \(\#join_{s,b(g)}\): lượt tham gia loại dây đó trong phân khúc.
- \(\#join_s\): tổng lượt tham gia trong phân khúc.  
- $|B|$: số bucket.

Cộng 1 và $|B|$ là Laplace smoothing, tránh xác suất 0 ở bucket chưa có quan sát và ổn định hơn với dữ liệu thưa. Cần chốt định nghĩa bucket, cửa sổ thống kê và mẫu số.

> **Lưu ý thang đo của ${f}_{seg}$:** Vì ${f}_{seg}$ là phân phối xác suất có tổng bằng 1 trên $|B|$ bucket, giá trị thường nhỏ hơn 5 thành phần còn lại khi $|B|$ lớn. Trên validation, kiểm tra nên giữ nguyên hay chuẩn hóa về $[0,1]$ bằng cách chia cho $\max\limits_{b\in B}{f}_{seg}(s,b)$. Nếu chuẩn hóa, dùng thống nhất ở huấn luyện và suy luận; đây là thay đổi định nghĩa feature, không phải biến đổi trung tính.

## 7.5. Trọng số theo phân khúc

\[ \\mathbf w\_s=(w\_{s,amt},w\_{s,dur},w\_{s,goal},w\_{s,safe},w\_{s,qual},w\_{s,seg}) \]

với ${w}_{s,j}\geq 0$ và tổng bằng 1\. Nhóm chưa chốt bộ số cụ thể trong đặc tả; trọng số được tinh chỉnh bằng grid search trên simplex bước 0.1 để tối đa NDCG@5 trên validation. Ví dụ nhóm thận trọng có thể đặt ${w}_{safe}$ cao hơn, nhưng không được biến ví dụ thành trọng số chính thức.

Grid bước 0.1 hữu hạn, dễ tái lập, phù hợp MVP; đổi lại có thể bỏ lỡ nghiệm tối ưu nằm giữa các điểm lưới.

Không dùng Collaborative Filtering vì dữ liệu tương tác mô phỏng thưa và cold-start cao; content-based tận dụng được sở thích và thuộc tính dây, đồng thời giải thích trực tiếp được.

---

# 8\. MMR — ĐA DẠNG HÓA TOP-K

Nếu chỉ sort theo $R(u,g)$, Top-5 có thể toàn dây giống nhau. MMR cân bằng độ phù hợp và mức mới lạ:

\[ \\boxed{ g^\*=\\arg\\max\_{g\\in\\mathcal C\\setminus\\mathcal L} \\left\[ \\lambda R(u,g)-(1-\\lambda) \\max\_{g'\\in\\mathcal L}sim(g,g') \\right\],\\quad\\lambda=0.7 } \]

- \(\mathcal C\): ứng viên đủ điều kiện.
- \(\mathcal L\): dây đã chọn vào danh sách.  
- $R(u,g)$: relevance.  
- $sim(g,g')$: độ giống dây.  
- $\lambda =0.7$: ưu tiên relevance nhưng vẫn phạt trùng lặp.

Similarity theo đặc tả:

- 1 nếu cùng bucket mức góp và thời hạn;  
- 0.5 nếu trùng một trong hai;  
- 0 nếu không trùng bucket nào.

Khi \(\mathcal L\) rỗng, max trên tập rỗng chưa xác định; vòng đầu phải chọn ứng viên có $R$ cao nhất. Từ vòng hai mới áp dụng penalty.

Mỗi dây được giải thích bằng hai thành phần có đóng góp ${w}_{j}{f}_{j}$ lớn nhất. Bất biến bắt buộc:

\[ \\forall g\\in TopK(u),\\quad E(u,g)=\\texttt{ELIGIBLE}. \]

---

# 9\. KIẾN TRÚC TỔNG THỂ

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

&nbsp;

| Lớp | Đầu vào | Phương pháp | Đầu ra | Bản chất |
| :---- | :---- | :---- | :---- | :---- |
| Risk Estimation | \(\mathbf x_u\) | WoE \+ LR \+ calibration | $P{D}_{u}$ | Dự báo ML |
| Score Transformation | $P{D}_{u}$ | PDO / log-odds | ${S}_{u}$ | Ánh xạ toán học |
| Exposure | $c,N,p,k$ | EAD | $EA{D}_{g,k}$ | Mô hình nghiệp vụ |
| Risk Policy | PD, EAD, LGD, B0 | Expected Loss \+ hazard | ${T}_{g,k}$ | Chính sách |
| Eligibility | Score, threshold, trạng thái, affordability | Decision rules | Status \+ reason | Luật cứng |
| Segmentation | \(\mathbf z_u\) | K-Means | $s(u)$ | Phân cụm |
| Ranking | Sở thích, dây, segment | Weighted fit | $R(u,g)$ | Xếp hạng |
| Diversification | Candidate ranking | MMR | Top-K | Tối ưu danh sách |

Ba câu hỏi phải tách biệt:

- Risk: người này có xác suất vỡ nghĩa vụ bao nhiêu?  
- Eligibility: với dây và kỳ nhận này, người đó có được tham gia không?  
- Recommendation: trong các dây đã được phép, dây nào phù hợp nhất?

Điểm phù hợp không bao giờ được ghi đè điều kiện an toàn.

---

# 10\. BẢNG THAM SỐ ĐÃ ĐẶT TRONG ĐẶC TẢ

## 10.1. Risk Score

| Tham số | Giá trị | Ý nghĩa |
| :---- | ----: | :---- |
| $A$ | 60 | Điểm neo |
| $odd{s}_{0}$ | 20 | Odds tại điểm neo |
| $PDO$ | 10 | Điểm tăng khi odds gấp đôi |
| Score range | 0–100 | Miền điểm |
| Beta smoothing | $\alpha =4,\ \beta =1$ | Làm trơn tỷ lệ đúng hạn |
| Winsorize | p1–p99 | Fit ngưỡng trên train, áp dụng cho validation/test |
| `burden_ratio` cap | 3 | Trần đặc trưng |
| `buffer_months` cap | 12 | Trần đặc trưng |
| Số bin | 3–6 | Binning |
| IV | 0.02–0.5 | Vùng sàng lọc tham khảo |
| Correlation | 0.7 | Ngưỡng rà biến trùng |
| CV | 5-fold | Chọn C |
| Train/Valid/Test | 60/20/20 | Chia tập |

## 10.2. Risk Policy

| Tham số | Giá trị khởi đầu |
| :---- | ----: |
| ${B}_{0}$ | 300.000 VNĐ |
| $LGD$ | 0.6 |
| $P{D}_{cap}$ | 30% |
| ${T}_{min}$ | 35 |
| ${T}_{max}$ | 90 |
| ${p}_{g}$ | 0.5 hoặc 1 tháng |
| P2 — Cờ nhắc UBND cấp xã | ${N}_{g}{c}_{g}\geq 100.000.000$ VNĐ hoặc chủ hụi tổ chức $\geq 2$ dây |
| P3 — Xử lý vỡ hụi | Chủ hụi nộp thay phần thành viên không góp; ghi sổ hụi điện tử |

## 10.3. Eligibility

| Tham số | Giá trị |
| :---- | ----: |
| Số dây đang chạy tối đa | 3 |
| Affordability cap | 30% |
| Tuổi tài khoản hồ sơ mỏng | \< 3 tháng |
| Số kỳ thanh toán hồ sơ mỏng | \< 3 |
| REVIEW khi | Hồ sơ mỏng và $T>50$ |
| Near-miss | Gap ≤ 10 |

## 10.4. Recommendation

| Tham số | Giá trị |
| :---- | ----: |
| ${\sigma }_{a}$ | $\ln 2$ |
| ${\sigma }_{d}$ | 4 tháng |
| $\tau$ | 3 |
| Hệ số sigmoid an toàn | 5 |
| Chất lượng chủ hụi / fill | 0.5 / 0.5 |
| Laplace pseudo-count | 1 |
| K-Means K | 3–6 |
| `n_init` | 20 |
| `random_state` | 42 |
| Bootstrap | 10 |
| ARI mục tiêu | ≥ 0.8 |
| MMR $\lambda$ | 0.7 |
| Top-K | 5 |
| Grid weight step | 0.1 |

---

# 11\. KIỂM ĐỊNH VÀ TIÊU CHÍ CHẤP NHẬN

## 11.1. Risk Model

| Hạng mục | Phép đo | Mục tiêu nội bộ |
| :---- | :---- | :---- |
| Phân biệt | AUC | ≥ 0.75 |
| Phân biệt | Gini $=2AUC-1$, KS | Báo cáo |
| Calibration | Brier score | So với baseline |
| Calibration | Reliability curve 10 bin | Gần đường chéo |
| Calibration | ECE | ≤ 0.03 |
| Khôi phục truth — baseline thô | \(\operatorname{sign}(\hat\beta_j^{raw})=\operatorname{sign}(\gamma_j)\) | Cùng dấu 100% |
| Khôi phục truth — WoE Scorecard | \(\operatorname{sign}(-\tilde\beta_j\,\operatorname{sign}(\Delta WoE_j/\Delta x_j))=\operatorname{sign}(\gamma_j)\) | Cùng chiều tác động hiệu dụng 100% |
| Ổn định | PSI giữa 3 seed | \< 0.1 |

Brier:

\[ Brier=\\frac1n\\sum\_{i=1}^{n}(\\hat p\_i-y\_i)^2. \]

Chỉ số KS giữa hai phân phối tích lũy của nhóm Bad và Good: \[ KS=\\max\_t\\left\|F\_{\\text{bad}}(t)-F\_{\\text{good}}(t)\\right\|. \]

ECE (dạng phân loại nhị phân cho xác suất vỡ hụi $PD$):

\[ ECE=\\sum\_{q=1}^{Q}\\frac{\|B\_q\|}{n}\\left\|\\bar y\_{B\_q}-\\bar{\\hat p}\_{B\_q}\\right\|, \]

trong đó ${\bar{y}}_{{B}_{q}}=\frac{1}{|{B}_{q}|}\sum\limits_{i\in {B}_{q}}^{}{y}_{i}$ là tỷ lệ vỡ hụi thực tế và ${\bar{\hat{p}}}_{{B}_{q}}=\frac{1}{|{B}_{q}|}\sum\limits_{i\in {B}_{q}}^{}{\hat{p}}_{i}$ là xác suất vỡ hụi dự báo trung bình trong bin ${B}_{q}$. Baseline Brier/AUC là `Pipeline(StandardScaler, LogisticRegression)` trên đặc trưng rủi ro thô chưa binning.

PSI:

\[ PSI=\\sum\_i(p\_i-q\_i)\\ln\\frac{p\_i}{q\_i}. \]

Cần smoothing khi bin có tỷ lệ 0 và ghi rõ cách chia bin.

## 11.2. Kiểm thử tính chất

- ${S}_{u}\in [0,100]$.  
- $PD(S)$ giảm khi Score tăng.  
- $EA{D}_{g,k}$ giảm khi $k$ tăng.  
- ${T}_{g,k}$ không tăng khi kỳ nhận muộn hơn, theo mô hình hiện tại.  
- ${T}_{g}$ tăng theo ${c}_{g}$, ${N}_{g}$ trong miền không bị cap/floor làm phẳng.  
- Hàm thuần tất định.  
- Thiếu inflow / balance không tạo NaN hoặc Inf.  
- EAD bằng 0 có nhánh riêng.

## 11.3. Eligibility boundary tests

| Tình huống | Kết quả |
| :---- | :---- |
| Dây đóng | NOT\_ELIGIBLE / CLOSED |
| Dây đầy | NOT\_ELIGIBLE / FULL |
| Đã có 3 dây | NOT\_ELIGIBLE / MAX\_GROUPS |
| Gánh nặng đúng 30% | Qua affordability |
| Gánh nặng \> 30% | NOT\_ELIGIBLE / AFFORDABILITY |
| Hồ sơ mỏng và $T>50$ | REVIEW\_REQUIRED / THIN\_FILE |
| $S=T$ | ELIGIBLE nếu qua luật trước |
| $S=T-1$ | NOT\_ELIGIBLE / SCORE\_BELOW |
| Thiếu inflow | Không NaN; áp dụng policy |
| Near-miss gap ≤ 10 | Chỉ hiện khu near-miss |

## 11.4. Recommendation

\[ NDCG@K=\\frac1{IDCG@K}\\sum\_{i=1}^{K} \\frac{2^{rel\_i}-1}{\\log\_2(i+1)}. \]

\[ rel\_i= \\begin{cases} 2,\&join\\ 1,\&save\\ 0,\&khác. \\end{cases} \]

Đánh giá NDCG@5, Precision@5, HitRate@5, coverage, diversity và cold-start. Baseline: random trong tập đủ điều kiện, popular nhất, mức góp gần nhất. Tỷ lệ vi phạm Eligibility phải bằng 0\. Đánh giá trên lựa chọn mô phỏng phải được ghi rõ là mô phỏng.

---

# 12\. GIẢ ĐỊNH VÀ GIỚI HẠN CẦN CÔNG KHAI

## 12.1. Giả định nghiệp vụ

1. Hụi không lãi, không hoa hồng.  
2. $N$ người tương ứng $N$ kỳ.  
3. Mỗi người một phần.  
4. Mỗi kỳ mỗi người góp $c$, một người nhận $Nc$.  
5. Người đã nhận vẫn tiếp tục góp đến kỳ cuối.  
6. Chủ hụi nhận kỳ 1 theo thỏa thuận mặc định.  
7. MoMo là nền tảng, không làm chủ hụi / giữ tiền / nộp thay.  
8. MVP chỉ mô phỏng.  
9. **P2 — Thông báo UBND cấp xã:** kích hoạt cờ nhắc khi $Po{t}_{g}={N}_{g}{c}_{g}\geq 100.000.000$ VNĐ hoặc chủ hụi tổ chức từ 2 dây trở lên; đây là cảnh báo tuân thủ, không phải điều kiện chặn niêm yết.  
10. **P3 — Xử lý vỡ hụi:** theo giả định vận hành, chủ hụi nộp thay phần thành viên không góp và ghi nhận giao dịch trong sổ hụi điện tử; MoMo không bồi hoàn. Vì chủ hụi nhận bát đầu tiên, chủ hụi phải đạt ${S}_{{o}_{g}}\geq {T}_{g,1}$ để kiểm soát rủi ro ở vị trí có EAD lớn nhất.

## 12.2. Giả định mô hình

1. Nhãn vỡ hụi có thể sinh từ cửa sổ tháng 13–24.  
2. Dữ liệu mô phỏng có biến ẩn và `truth.json`.  
3. WoE \+ Logistic Regression đủ làm baseline minh bạch.  
4. Hazard không đổi theo thời gian.  
5. LGD cố định trong cấu hình cơ sở.  
6. EL \= PD × EAD × LGD là proxy quản trị rủi ro.  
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
- $R(u,g)$ là điểm phù hợp, không phải xác suất tham gia.  
- NDCG trên dữ liệu mô phỏng không chứng minh hiệu quả thương mại ngoài đời.

---

# 13\. CÁC ĐIỂM CẦN KHÓA CHÍNH XÁC TRONG CODE

Các mục này không tự ý thay đổi mô hình; chúng làm rõ chỗ đặc tả cần quy ước thống nhất.

1. **Good / bad và dấu WoE:** chốt good \= không vỡ, bad \= vỡ; nếu đảo WoE thì dấu hệ số kỳ vọng cũng đảo. Khi dùng scikit-learn với `y=1` là Bad trên mô hình WoE, đổi về log-odds Good/Bad bằng ${\beta }_{0}=-{\beta }_{0}^{sk},\ {\beta }_{j}=-{\beta }_{j}^{sk}$; baseline đặc trưng thô dự báo Bad thì đối chiếu trực tiếp dấu với ${\gamma }_{j}$.  
2. **Tên PD theo chân trời:** phân biệt `pd_max_lifetime`, `hazard_monthly`, `pd_max_12m`; tránh dùng chung tên.  
3. **EAD bằng 0:** kỳ cuối $EA{D}_{g,{N}_{g}}=0$ áp dụng nhánh giải tích $P{D}_{g,{N}_{g}}^{max}=P{D}_{cap}$, không thực hiện phép chia cho 0\.  
4. **Ngưỡng theo kỳ:** nếu Eligibility dùng ${T}_{g,k}$, ${f}_{safe}$ và lý do đề xuất cũng phải dùng cùng ngưỡng.  
5. **Affordability:** tất cả nghĩa vụ phải cùng đơn vị VNĐ/tháng; ${c}_{g}/{p}_{g}$ chỉ đúng khi ${p}_{g}$ tính theo tháng/kỳ.  
6. **${f}_{qual}$:** xác định xử lý khi chủ hụi thiếu Score; dây vượt trần thô không được đi vào Recommendation.  
7. **Cold-start:** chốt bucket $b(g)$, tập $B$, cửa sổ tương tác, định nghĩa `save_rate`.  
8. **Chọn tham số:** dùng validation để chọn ${B}_{0}$, trọng số, K và sigma; test để đánh giá cuối.  
9. **Làm tròn:** Score, threshold, tiền và gap cần có quy tắc thống nhất giữa backend và giao diện.  
10. **Missing data:** không thay giá trị thiếu bằng 0 một cách tùy tiện; phải có bin missing / policy rõ ràng.

---

# 14\. GIẢI THÍCH NGẮN CÁC THUẬT NGỮ

| Thuật ngữ | Diễn giải |
| :---- | :---- |
| PD | Xác suất vỡ nghĩa vụ trong 12 tháng |
| EAD | Nghĩa vụ còn phơi nhiễm khi vỡ hụi |
| LGD | Tỷ lệ phơi nhiễm không thu hồi được |
| EL | Tổn thất kỳ vọng \= PD × EAD × LGD |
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

# 15\. KẾT LUẬN — LOGIC TOÀN BỘ MÔ HÌNH

Đây không phải một mô hình ML đơn lẻ mà là hệ thống quyết định nhiều tầng:

1. **Risk estimation:** WoE \+ Logistic Regression \+ calibration ước lượng PD 12 tháng.  
2. **Explainable score:** PDO chuyển PD thành Hụi Score 0–100; scorecard phân rã điểm theo từng đặc trưng.  
3. **Exposure-aware policy:** EAD theo kỳ nhận, Expected Loss và ngân sách ${B}_{0}$ tạo ngưỡng riêng cho dây / vị trí nhận.  
4. **Hard eligibility:** trạng thái dây, số dây, affordability, hồ sơ mỏng và Score quyết định quyền tham gia.  
5. **Preference segmentation:** K-Means phân khúc theo nhu cầu, không trộn biến rủi ro.  
6. **Fit ranking:** tổng có trọng số các thành phần phù hợp.  
7. **Diversification:** MMR tạo Top-K đa dạng mà không phá điều kiện an toàn.

Điểm đóng góp lý thuyết quan trọng nhất là **ngưỡng tham gia được suy ra từ phơi nhiễm của dây và kỳ nhận**, thay vì đặt một ngưỡng cố định cho mọi dây.

\[ \\boxed{ Estimate\\ Risk \\rightarrow Quantify\\ Exposure \\rightarrow Set\\ Threshold \\rightarrow Check\\ Eligibility \\rightarrow Rank\\ Safe\\ Options \\rightarrow Diversify } \]

**Thông điệp bảo vệ:** Hệ thống không dùng AI để “chọn người tốt” một cách mơ hồ. Hệ thống ước lượng xác suất vỡ nghĩa vụ, lượng hóa nghĩa vụ còn phơi nhiễm, đặt ngân sách tổn thất minh bạch, suy ra điểm tối thiểu từ ngân sách đó, kiểm tra khả năng chi trả, rồi mới đề xuất các dây vừa đủ điều kiện vừa phù hợp nhu cầu.

---

# PHỤ LỤC A — CÔNG THỨC TẬP TRUNG

**1\. Cơ chế sinh dữ liệu mô phỏng (Risk & Choice)**

\[ \\text{archetype}*u\\sim\\mathrm{Cat}(\\boldsymbol\\pi),\\quad r\_u\\mid\\text{archetype}u=a\\sim\\mathcal N(\\mu\_a,1),\\quad \\ln(\\text{inflow}u)\\sim\\mathcal N(\\mu{inc}-0.3r\_u,0.5^2) \] \[ \\Pr(Y\_u=1)=\\sigma(\\gamma\_0+\\sum\_j\\gamma\_j\\tilde x{uj}+0.5r\_u),\\qquad \\Pr(u\\text{ chọn }g)=\\frac{\\exp(U^\**{ug})}{\\sum\_{g'\\in\\mathcal C\_u}\\exp(U^\*\_{ug'})} \]

**2\. Risk Model, Calibration & Hụi Score (A1–A2)**

\[ WoE\_{j,b}=\\ln\\frac{%good\_b}{%bad\_b},\\qquad IV\_j=\\sum\_b(%good\_b-%bad\_b)WoE\_{j,b} \] \[ \\ln\\frac{1-PD\_u}{PD\_u}=\\beta\_0+\\sum\_j\\beta\_jWoE\_j(x\_{uj})\\Longleftrightarrow 1-PD\_u=\\sigma(\\beta\_0+\\sum\_j\\beta\_jWoE\_j(x\_{uj})) \] \[ \\tilde\\beta\_0=a\\beta\_0+b,\\qquad \\tilde\\beta\_j=a\\beta\_j\\quad(a\>0) \] \[ S\_u^{raw}=A+\\frac{PDO}{\\ln2}\\ln\\frac{(1-PD\_u)/PD\_u}{odds\_0},\\quad S\_u=\\operatorname{clip}(\\operatorname{round}(S\_u^{raw}),0,100),\\quad PD(S)=\\frac{1}{1+odds\_0e^{(S-A)\\ln2/PDO}} \] \[ points\_{j,b}=\\frac{PDO}{\\ln2}\\left(\\tilde\\beta\_jWoE\_{j,b}+\\frac{\\tilde\\beta\_0}{m}\\right)+\\frac{A-\\frac{PDO}{\\ln2}\\ln odds\_0}{m},\\quad S\_u^{raw}=\\sum\_jpoints\_{j,b\_j(u)},\\quad S\_u=\\operatorname{clip}(\\operatorname{round}(S\_u^{raw}),0,100) \]

**3\. Phơi nhiễm, ngưỡng và hàm ngược (A3)**

\[ EAD\_{g,k}=c\_g(N\_g-k),\\quad EAD\_g=c\_g(N\_g-1),\\quad EL=PD\\times EAD\\times LGD \] \[ PD\_{g,k}^{max}=\\begin{cases}\\min(PD\_{cap},B\_0/(EAD\_{g,k}LGD)),\&k\<N\_g\\PD\_{cap},\&k=N\_g\\end{cases} \] \[ h\_{g,k}=1-(1-PD\_{g,k}^{max})^{1/M\_g},\\quad PD\_{12,g,k}^{max}=1-(1-h\_{g,k})^{12},\\quad T\_{g,k}^{raw}=S(PD\_{12,g,k}^{max}),\\quad T\_{g,k}=\\operatorname{clip}(\\operatorname{round}(T\_{g,k}^{raw}),T\_{min},T\_{max}) \] \[ c^{max}(S,N,p)=\\begin{cases}\\dfrac{B\_0}{PD\_M\\cdot LGD\\cdot(N-1)},\&S\\ge T\_{min},\\ S\_{eff}=\\min(S,T\_{max}),\\ PD\_M\\le PD\_{cap},\\ N\>1,\\ LGD\>0,\\0,&\\text{otherwise},\\end{cases}\\quad PD\_M=1-(1-PD(S\_{eff}))^{Np/12} \]

**4\. Phân khúc, xếp hạng và đa dạng hóa (B)**

\[ \\min\_{{C\_k}*{k=1}^{K}}\\sum*{k=1}^{K}\\sum\_{\\mathbf x\_i\\in C\_k}\|\\mathbf x\_i-\\boldsymbol\\mu\_k\|*2^2 \] \[ R(u,g)=\\sum\_jw*{s(u),j}f\_j(u,g),\\qquad w\_{s,j}\\ge0,\\quad\\sum\_jw\_{s,j}=1 \] \[ g^\*=\\arg\\max\_{g\\in\\mathcal C\\setminus\\mathcal L}\\left\[\\lambda R(u,g)-(1-\\lambda)\\max\_{g'\\in\\mathcal L}\\mathrm{sim}(g,g')\\right\],\\qquad\\lambda=0.7 \]

# PHỤ LỤC B — CHECKLIST TRƯỚC KHI BẢO VỆ

- [ ] Mọi biến có định nghĩa, đơn vị và cửa sổ thời gian.  
- [ ] Không có feature từ cửa sổ kết quả.  
- [ ] Good/bad và dấu WoE thống nhất.  
- [ ] Binning và WoE chỉ fit trên train.  
- [ ] Calibration trên validation.  
- [ ] Test được khóa đến đánh giá cuối.  
- [ ] Score nằm trong \[0,100\]; PD(S) giảm khi Score tăng.  
- [ ] EAD giảm khi kỳ nhận muộn hơn.  
- [ ] EAD bằng 0 có nhánh xử lý.  
- [ ] Affordability dùng thống nhất VNĐ/tháng.  
- [ ] ${T}_{g}^{raw}>{T}_{max}$ thì không niêm yết.  
- [ ] Eligibility chạy trước Recommendation.  
- [ ] Không có dây không đủ điều kiện trong Top-K.  
- [ ] ${f}_{safe}$ dùng đúng ngưỡng theo kỳ.  
- [ ] K-Means không dùng biến rủi ro.  
- [ ] Trọng số Recommendation không âm, tổng bằng 1\.  
- [ ] MMR xử lý trường hợp danh sách đã chọn rỗng.  
- [ ] NDCG đánh giá trên lựa chọn test ẩn.  
- [ ] Mọi kết quả mô phỏng được gọi đúng là mô phỏng.  
- [ ] Tham số giả định được phân biệt với kết quả đã kiểm chứng.