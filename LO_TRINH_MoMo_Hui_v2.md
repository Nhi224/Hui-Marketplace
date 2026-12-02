# LỘ TRÌNH MoMo HỤI MARKETPLACE — v2 (Đội 23KDL · TD26-CR39PQ)

> **Phiên bản:** 02/12/2026 · **Hạn nộp:** 23:59:59 ngày 03/12/2026 (GMT+7) · **Mục tiêu nộp:** bản đủ 4 phần lúc 18:00 và bản cuối trước 21:00 ngày 03/12 **Cách đọc:** Phần 0 cho biết đã quyết những gì. Phần 1 mô tả bài toán và công thức. Phần 2 trình bày 6 phase, mỗi phase chia thành các bước có phụ thuộc rõ ràng. **Hiển thị:** công thức viết bằng LaTeX, sơ đồ viết bằng Mermaid. Mở file bằng GitHub, Obsidian, Typora hoặc VS Code (cài thêm *Markdown Preview Mermaid Support*).

---

## Mục lục

- [Phần 0 — Tóm tắt và các quyết định then chốt](#phần-0--tóm-tắt-và-các-quyết-định-then-chốt)  
- [Phần 1 — Bài toán của nhóm](#phần-1--bài-toán-của-nhóm)  
  - [1.8 Luật chơi hụi trong dự án](#18-luật-chơi-hụi-trong-dự-án)  
- [Phần 2 — Lộ trình 6 phase](#phần-2--lộ-trình-6-phase)  
  - [Bản đồ phụ thuộc và lịch](#21-bản-đồ-phụ-thuộc-song-song-và-lịch-theo-giờ)  
  - [Phase 1](#phase-1--chốt-sản-phẩm-và-ba-hợp-đồng) · [Phase 2](#phase-2--dữ-liệu-mô-phỏng-và-đặc-trưng) · [Phase 3](#phase-3--hụi-score-và-điểm-tối-thiểu-của-dây-hụi-thuật-toán-a) · [Phase 4](#phase-4--phân-khúc-và-đề-xuất-dây-hụi-thuật-toán-b) · [Phase 5](#phase-5--ứng-dụng-tích-hợp-và-triển-khai) · [Phase 6](#phase-6--kiểm-định-hệ-thống-đóng-băng-và-nộp-bài)  
- [Phần 3 — Nguyên tắc không đánh đổi và checklist nộp bài](#phần-3--nguyên-tắc-không-đánh-đổi-và-checklist-nộp-bài)

---

## Phần 0 — Tóm tắt và các quyết định then chốt

Còn khoảng **42 giờ** đến hạn nộp nên lộ trình này nén 6 phase vào 2 ngày, giữ 4 giờ dự phòng. Thể lệ cấm sửa sản phẩm, slide và mã nguồn sau hạn nộp (Điều 10, Điều 31), vì vậy **mọi việc phải xong trước hạn**. Không có giai đoạn "làm tiếp cho chung kết".

| \# | Quyết định | Chọn | Lý do |
| :---- | :---- | :---- | :---- |
| 1 | Chủ đề dự thi | **Chống lừa đảo** (vỡ hụi, giật hụi) kết hợp **Trợ lý AI tài chính** | Đề bắt buộc sản phẩm thuộc ít nhất 1 trong 3 chủ đề. Lộ trình tham khảo chưa gắn chủ đề nào |
| 2 | AI là phần cốt lõi | Hụi Score là **scorecard Logistic Regression** học từ dữ liệu. Đề xuất là **mô hình xếp hạng** có K-Means hỗ trợ | Đề yêu cầu AI tạo ra giá trị chính. Một bộ trọng số tự đặt tay khó bảo vệ trước giám khảo |
| 3 | Điểm tối thiểu của dây hụi | **Công thức tổn thất kỳ vọng** $PD\times EAD\times LGD\leq {B}_{0}$, giải ra ngưỡng điểm | Có cơ sở tài chính, tăng đơn điệu theo giá trị và thời gian, giải thích được bằng một câu |
| 4 | Kiến trúc | Python là **nguồn sự thật duy nhất**. Tính trước ra artifact, FastAPI đọc artifact, giao diện Next.js \+ shadcn/ui | Ít thành phần chuyển động nên ổn định. Không dùng Postgres, không vẽ Figma |
| 5 | Dữ liệu | Dữ liệu mô phỏng sinh từ **mô hình có biến ẩn**, tách **cửa sổ quan sát** và **cửa sổ kết quả** | Có nhãn để huấn luyện, không rò rỉ nhãn, kiểm chứng được mô hình học đúng |
| 6 | Đóng băng | **Dừng thêm tính năng lúc 14:00 ngày 03/12.** Tắt auto-deploy ngay sau khi nộp | Bảo vệ bản nộp. Link phải chạy ổn định đến hết 11/12 |

**Những điểm đã sửa so với lộ trình tham khảo**

| Vấn đề trong bản tham khảo | Cách xử lý trong bản v2 |
| :---- | :---- |
| Lịch mẫu 10 ngày, không khớp hạn nộp 03/12 | Lịch theo giờ, có 6 cổng kiểm soát (G1–G6) |
| Chưa gắn chủ đề dự thi, chưa chứng minh "AI cốt lõi", chưa tính 4 sản phẩm nộp | Gắn ở Phần 0, Phase 1 và Phase 6 |
| Ngưỡng ${T}_{g}={T}_{min}+({T}_{max}-{T}_{min}){R}_{g}$ với ${R}_{g}$ chưa được định nghĩa | Công thức đóng dựa trên tổn thất kỳ vọng (Bước 3.4) |
| Phân vân giữa Weighted Scoring và Logistic Regression | Chốt scorecard WoE \+ LR. Trọng số chuyên gia chỉ là phương án dự phòng |
| **Lặp việc:** kiểm định Risk (P3-B6 và P6-B1), đánh giá Recommendation (P4-B7 và P6-B3), feature engineering (P2-B5 và P4-B1), EDA (3 lần) | Mỗi việc làm **đúng một lần** trong phase của nó. Phase 6 chỉ tổng hợp bằng chứng và kiểm thử toàn hệ thống |
| Phase 1 quá nặng (BPMN, JTBD, Use Case, State Diagram) | Chỉ giữ PRD 1 trang và 3 hợp đồng (dữ liệu, công thức, API) |
| Thiếu nghiệp vụ hụi: rủi ro theo kỳ nhận, khả năng chi trả, người dùng mới chưa có lịch sử | Bổ sung $EAD$ theo kỳ nhận, luật trần gánh nặng 30%, xử lý hồ sơ mỏng bằng làm trơn Beta và trạng thái REVIEW |
| Vai trò của K-Means mơ hồ | Giao 3 việc cụ thể (Bước 4.2) |
| Thiếu rủi ro triển khai | Máy chủ không ngủ, ping định kỳ, ảnh chụp dữ liệu dự phòng, tài khoản demo, đóng băng sau nộp |
| Postgres, SQLAlchemy, Figma: tốn thời gian mà không thêm điểm | Artifact tĩnh \+ SQLite cho thao tác demo. Thiết kế thẳng bằng component |

---

## Phần 1 — Bài toán của nhóm

**Một câu:** MoMo Hụi Marketplace là sàn hụi trong MoMo, nơi AI **(A)** chấm Hụi Score cho từng người và tự đặt **điểm tối thiểu** cho từng dây hụi theo giá trị và thời gian của dây, rồi **(B)** đề xuất những dây hụi an toàn và hợp nhất với từng người chơi. Mục đích là chặn vỡ hụi và giật hụi **trước khi** người chơi mất tiền.

### 1.1 Vấn đề thật nằm ở đâu

- **Cơ chế hụi (hụi không lãi):** $N$ người, mỗi kỳ mỗi người góp $c$ đồng, mỗi kỳ một người nhận cả "bát hụi" $N\cdot c$. Người nhận sớm thực chất đang **vay** của những người nhận muộn.  
- **Rủi ro cốt lõi:** người nhận ở kỳ $k$ vẫn còn nợ dây hụi $(N-k)\cdot c$ đồng. Nếu họ bỏ ngang, những người nhận muộn mất tiền. Chủ hụi thường nhận bát đầu tiên nên mang mức phơi nhiễm lớn nhất, và "ôm hụi bỏ trốn" là kiểu lừa đảo kinh điển.  
- **Ba bên cùng gặp khó:**

| Bên | Khó khăn | Sản phẩm giải quyết bằng |
| :---- | :---- | :---- |
| Người chơi | Không biết dây nào an toàn, dây nào hợp túi tiền | Nhãn đủ hoặc chưa đủ điều kiện, Top-K đề xuất kèm lý do |
| Chủ hụi | Không biết ai đáng tin để nhận vào | Điểm tối thiểu tự động theo quy mô dây, Hụi Score của từng thành viên |
| Nền tảng | Cần kiểm soát rủi ro tự động, nhất quán, giải thích được | Chính sách tham số hóa (${B}_{0},LGD$), mã lý do, báo cáo kiểm định |

### 1.2 Phát biểu bài toán

Ký hiệu:

- $\mathcal{U}$: tập người dùng. $\mathcal{G}$: tập dây hụi.  
- Dây $g$: mức góp mỗi kỳ ${c}_{g}$ (VNĐ), số phần ${N}_{g}$ (bằng số kỳ), độ dài kỳ ${p}_{g}$ (tháng), số chỗ trống, chủ hụi ${o}_{g}$.  
- Người $u$: vector đặc trưng rủi ro $\mathbf{x}_u$ (lịch sử thanh toán, dòng tiền, nghĩa vụ hiện có) và vector sở thích $\mathbf{z}_u$ (mức góp mong muốn, thời hạn, mục tiêu).

Cần xây dựng bốn ánh xạ:

$$
\begin{aligned}
&\text{(1) Hụi Score:} && S:\ \mathbf{x}_u \mapsto S_u\in[0,100],\quad S_u \text{ đơn điệu giảm theo } PD_u=\Pr(\text{vỡ nợ trong 12 tháng}\mid \mathbf{x}_u)\\
&\text{(2) Điểm tối thiểu:} && T:\ (c_g, N_g, p_g) \mapsto T_g\in[T_{min},T_{max}];\quad \text{mở rộng } T_{g,k} \text{ theo kỳ nhận } k\\
&\text{(3) Điều kiện:} && E(u,g)\in\{\texttt{ELIGIBLE},\ \texttt{NOT\_ELIGIBLE},\ \texttt{REVIEW\_REQUIRED}\} \text{ kèm mã lý do}\\
&\text{(4) Đề xuất:} && \mathrm{TopK}(u)=\operatorname*{arg\,top\text{-}K}_{g\,\in\,\mathcal{G}_u^{elig}} R(u,g),\qquad \mathcal{G}_u^{elig}=\{g: E(u,g)=\texttt{ELIGIBLE}\}
\end{aligned}
$$

&nbsp;

|  | Nội dung |
| :---- | :---- |
| **Đầu vào** | `users` (hồ sơ, dòng tiền), `payments_monthly` (lịch sử thanh toán 24 tháng), `user_prefs` (sở thích), `hui_groups` ($c,N,p$, chỗ trống, chủ hụi), `interactions` (xem, lưu, tham gia), `policy.yaml` (tham số chính sách) |
| **Đầu ra** | ${S}_{u}$ kèm điểm thành phần và mã lý do; bảng ${T}_{g}$ (và ${T}_{g,k}$); ma trận Eligibility; Top-K kèm lý do; ứng dụng web chạy thật có tài khoản demo; báo cáo kiểm định; 4 sản phẩm nộp bài |

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa | Đơn vị |
| :---- | :---- | :---- |
| ${c}_{g},\ {N}_{g},\ {p}_{g}$ | Mức góp mỗi kỳ, số phần (= số kỳ), độ dài một kỳ | VNĐ, phần, tháng |
| $M_g=N_g\,p_g$ | Thời gian dây chạy | tháng |
| $k$ | Kỳ nhận hụi (1 \= nhận đầu tiên) | — |
| $P{D}_{u}$ | Xác suất người $u$ vỡ nợ trong 12 tháng | 0–1 |
| ${S}_{u}$ | Hụi Score | 0–100 |
| $EA{D}_{g,k}$ | Phơi nhiễm khi vỡ nợ của người nhận ở kỳ $k$ | VNĐ |
| $LGD$ | Tỷ lệ tổn thất khi vỡ nợ (phần không thu hồi được) | 0–1 |
| ${B}_{0}$ | Ngân sách tổn thất kỳ vọng tối đa mỗi chỗ ngồi | VNĐ |
| ${T}_{g},\ {T}_{g,k}$ | Điểm tối thiểu của dây; điểm tối thiểu theo kỳ nhận | 0–100 |
| $R(u,g)$ | Điểm phù hợp giữa người $u$ và dây $g$ | 0–1 |
| $s(u)$ | Phân khúc K-Means của người $u$ | nhãn |

### 1.3 Thuật toán A — Hụi Score và điểm tối thiểu

**A1. Từ xác suất sang điểm.** Dùng thang chuẩn của ngành chấm điểm tín dụng. $PDO$ (*points to double the odds*) là số điểm cần thêm để tỷ lệ tốt/xấu tăng gấp đôi.

$$
S_u=\operatorname{clip}\!\left(A+\frac{PDO}{\ln 2}\,\ln\frac{odds_u}{odds_0},\ 0,\ 100\right),\qquad odds_u=\frac{1-PD_u}{PD_u}
$$

&nbsp;

Cấu hình khởi đầu: $A=60$ tại $odd{s}_{0}=20$ (tức $PD\approx4{,}8\%$), $PDO=10$. Ánh xạ ngược:

$$PD(S)=\frac{1}{1+odd{s}_{0}\cdot {e}^{(S-A)\ln 2/PDO}}$$

&nbsp;

| $P{D}_{u}$ (12 tháng) | 1% | 2% | 5% | 10% | 20% | 30% |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| ${S}_{u}$ | 83 | 73 | 59 | 49 | 37 | 29 |

**A2. Scorecard: điểm cộng từ từng đặc trưng.** Logistic Regression trên biến đã mã hóa WoE:

$$
\ln\frac{1-PD_u}{PD_u}= \beta_0+\sum_{j=1}^{m}\beta_j\,\mathrm{WoE}_j(x_{uj}),\qquad
\mathrm{WoE}_{j,b}=\ln\frac{\%\text{tốt trong bin }b}{\%\text{xấu trong bin }b}
$$

&nbsp;

$$
\text{points}_{j,b}=\frac{PDO}{\ln 2}\left(\beta_j\,\mathrm{WoE}_{j,b}+\frac{\beta_0}{m}\right)+\frac{A-\frac{PDO}{\ln 2}\ln odds_0}{m},\qquad S_u=\sum_{j}\text{points}_{j,b_j(u)}
$$

&nbsp;

Nhờ vậy điểm **phân rã chính xác** thành điểm của từng đặc trưng. Giải thích bằng scorecard trực tiếp, không cần SHAP.

**A3. Điểm tối thiểu của dây hụi (đóng góp chính của nhóm).** Nền tảng chấp nhận tổn thất kỳ vọng tối đa ${B}_{0}$ đồng cho mỗi chỗ ngồi. Mức phơi nhiễm khi vỡ nợ (*Exposure at Default*) của người nhận ở kỳ $k$ là phần còn nợ:

$$
EAD_{g,k}=c_g\,(N_g-k),\qquad EAD_g := EAD_{g,1}=c_g\,(N_g-1)\ \ (\text{trường hợp xấu nhất})
$$

&nbsp;

Điều kiện an toàn $PD\cdot EAD\cdot LGD\leq {B}_{0}$ cho xác suất vỡ nợ tối đa được phép **trong suốt thời gian dây chạy** ($LGD$: tỷ lệ tổn thất khi vỡ nợ):

$$
PD^{max}_{g}=\min\!\left(PD_{cap},\ \frac{B_0}{EAD_g\cdot LGD}\right)
$$

&nbsp;

Quy xác suất này về chuẩn 12 tháng (chuẩn của mô hình) bằng giả định **hazard không đổi**, với thời gian dây chạy $M_g=N_g\,p_g$ tháng:

$$
h_g=1-\left(1-PD^{max}_{g}\right)^{1/M_g},\qquad PD^{max}_{12,g}=1-(1-h_g)^{12}
$$

&nbsp;

$$
\boxed{\,T_g=\operatorname{clip}\big(S(PD^{max}_{12,g}),\ T_{min},\ T_{max}\big)\,}
$$

&nbsp;

Trong đó $S(\cdot )$ là công thức A1. Giá trị (${c}_{g}$, qua $EAD$) và thời gian (${N}_{g}$ qua $EAD$, ${M}_{g}$ qua quy đổi hazard) **đều làm ngưỡng tăng**, theo dạng log chứ không tuyến tính. Thay $EA{D}_{g}$ bằng $EA{D}_{g,k}$ sẽ được ngưỡng theo kỳ nhận ${T}_{g,k}$.

*Ví dụ* với ${B}_{0}=300.000$ đ, $LGD=0,6$, $PD_{cap}=30\%$, ${T}_{min}=35$, ${T}_{max}=90$. Đây là tham số giả định, sẽ hiệu chỉnh ở Bước 3.5; các con số dưới đây đã chạy kiểm tra bằng code.

| Mức góp/kỳ ${c}_{g}$ | Số kỳ (tháng) | $EA{D}_{g}$ | $P{D}_{12}^{max}$ | ${T}_{g}$ |
| :---- | :---- | :---- | :---- | :---- |
| 200.000 đ | 6 | 1,0 triệu | 51% | **35** (sàn) |
| 500.000 đ | 12 | 5,5 triệu | 9,1% | **50** |
| 1.000.000 đ | 12 | 11 triệu | 4,5% | **61** |
| 2.000.000 đ | 12 | 22 triệu | 2,3% | **71** |
| 5.000.000 đ | 12 | 55 triệu | 0,9% | **85** |
| 2.000.000 đ | 24 | 46 triệu | 0,5% | **90** (trần: chủ hụi phải giảm quy mô) |

Với dây 2 triệu × 12 kỳ, ngưỡng theo kỳ nhận ${T}_{g,k}$ là $71,\,70,\,68,\,66,\,64,\,62,\,59,\,56,\,51,\,45,\,35,\,35$. **Người điểm thấp vẫn được tham gia nếu chọn nhận muộn.** Đây là điểm sáng tạo dễ trình bày nhất.

**A4. Quyết định Eligibility** (kiểm tra theo thứ tự, dừng ở luật đầu tiên không đạt):

| Thứ tự | Kiểm tra | Không đạt → |
| :---- | :---- | :---- |
| 1 | Dây đang mở và còn chỗ | `NOT_ELIGIBLE` · `CLOSED` / `FULL` |
| 2 | Người dùng có dưới 3 dây đang chạy | `NOT_ELIGIBLE` · `MAX_GROUPS` |
| 3 | Gánh nặng sau khi tham gia: $\dfrac{\text{nghĩa vụ hiện có}+\sum\text{góp hụi/tháng}+c_g/p_g}{\text{dòng tiền vào/tháng}}\le 30\%$ | `NOT_ELIGIBLE` · `AFFORDABILITY` |
| 4 | Hồ sơ mỏng (tuổi tài khoản dưới 3 tháng hoặc dưới 3 kỳ thanh toán) **và** ${T}_{g}>50$ | `REVIEW_REQUIRED` · `THIN_FILE` |
| 5 | ${S}_{u}\geq {T}_{g}$ (hoặc ${S}_{u}\geq {T}_{g,k}$ với kỳ $k$ đã chọn) | `NOT_ELIGIBLE` · `SCORE_BELOW`, kèm khoảng thiếu ${T}_{g}-{S}_{u}$ |
| — | Qua tất cả | `ELIGIBLE` |

Luật cho chủ hụi: chủ hụi nhận bát đầu tiên nên phải có ${S}_{{o}_{g}}\geq {T}_{g,1}={T}_{g}$. Nếu ${T}_{g}$ chưa kẹp đã vượt ${T}_{max}$ thì **không cho niêm yết** và gợi ý mức góp tối đa (Bước 3.4).

### 1.4 Thuật toán B — Đề xuất dây hụi

Hai tầng: **lọc cứng**, sau đó **xếp hạng mềm**.

$$
\mathcal{G}^{elig}_u=\{g\in\mathcal{G}:\ E(u,g)=\texttt{ELIGIBLE},\ c_g\le c^{max}_u\},\qquad
R(u,g)=\sum_{j} w_{s(u),j}\,f_j(u,g),\quad \sum_j w_{s(u),j}=1,\ f_j\in[0,1]
$$

&nbsp;

Trong đó $s(u)$ là phân khúc K-Means của người $u$. Các thành phần phù hợp:

| ${f}_{j}$ | Ý nghĩa | Công thức |
| :---- | :---- | :---- |
| ${f}_{amt}$ | Mức góp gần mức mong muốn (so trong không gian log) | $\exp\!\Big(-\dfrac{(\ln c_g-\ln c^{pref}_u)^2}{2\sigma_a^2}\Big),\ \sigma_a=\ln 2$ |
| ${f}_{dur}$ | Thời hạn gần thời hạn mong muốn | $\exp\!\Big(-\dfrac{(M_g-D^{pref}_u)^2}{2\sigma_d^2}\Big),\ \sigma_d=4$ tháng |
| ${f}_{goal}$ | Dây kết thúc trước mốc mục tiêu của người dùng | $\exp\!\big(-\max(0,\ M_g-H_u)/\tau\big),\ \tau=3$ |
| ${f}_{safe}$ | Biên an toàn: điểm dư so với ngưỡng | $\sigma\!\big((S_u-T_g)/5\big)$ |
| ${f}_{qual}$ | Chất lượng dây (điểm chủ hụi, tỷ lệ lấp đầy) | $0{,}5\,\frac{S_{o_g}-T_g}{100-T_g}+0{,}5\,\text{fill}_g$, kẹp về $[0,1]$ |
| ${f}_{seg}$ | Mức phổ biến của loại dây trong phân khúc (dùng khi người dùng chưa có lịch sử) | $\dfrac{\#\text{tham gia}_{s,b(g)}+1}{\#\text{tham gia}_{s}+\lvert B\rvert}$ (làm trơn Laplace) |

Sau đó **đa dạng hóa** bằng MMR để Top-K không toàn những dây giống hệt nhau:

$$
g^{*}=\arg\max_{g\in\mathcal{C}\setminus\mathcal{L}}\Big[\lambda R(u,g)-(1-\lambda)\max_{g'\in\mathcal{L}}\mathrm{sim}(g,g')\Big],\quad \lambda=0{,}7
$$

&nbsp;

**Nguyên tắc kiến trúc bắt buộc:** $\boxed{\text{Eligibility trước}\ \rightarrow\ \text{Recommendation sau}}$. Một dây không đủ điều kiện không bao giờ xuất hiện trong danh sách "có thể tham gia". Dây "gần đủ" chỉ hiện ở khu riêng, gắn khóa và ghi rõ còn thiếu bao nhiêu điểm.

### 1.5 Luồng tổng thể

```mermaid
flowchart LR
  U[Người dùng chọn tài khoản demo] --> F[Đặc trưng x_u, z_u]
  F --> S[Hụi Score S_u<br/>scorecard WoE + LR]
  F --> K[Phân khúc K-Means s_u]
  G[Dây hụi c, N, p] --> T[Điểm tối thiểu T_g, T_g,k<br/>tổn thất kỳ vọng]
  S --> E{Eligibility<br/>5 luật theo thứ tự}
  T --> E
  E -->|ELIGIBLE| R[Xếp hạng R u,g<br/>+ MMR]
  K --> R
  E -->|NOT / REVIEW| X[Lý do + khoảng thiếu + gợi ý]
  R --> APP[Ứng dụng: Dành cho bạn, Marketplace, Chi tiết dây]
  X --> APP
```

&nbsp;

### 1.6 Mục tiêu, gắn với 3 tiêu chí chấm (Điều 18\)

| Tiêu chí chấm | Nhóm chứng minh bằng | Mục tiêu nội bộ (nhóm tự đặt) |
| :---- | :---- | :---- |
| **Sáng tạo** | Điểm tối thiểu tự tính theo phơi nhiễm; ngưỡng theo kỳ nhận; đề xuất chỉ trong vùng an toàn | Giải thích được bằng một câu trên màn chi tiết dây |
| **Chất lượng và hoàn thiện** | App chạy thật, ổn định, có tài khoản demo, xử lý đủ trạng thái lỗi và trạng thái trống | 0 lỗi trên 15 kịch bản kiểm thử; p95 API dưới 500 ms; link sống đến hết 11/12 |
| **Tiềm năng tác động** | Chuẩn hóa hụi trên ví điện tử; thay dữ liệu thật mà không sửa kiến trúc | Pipeline chạy lại bằng `make all`; tham số chính sách tách khỏi mô hình |
| *(Kỹ thuật)* Hụi Score | Kiểm định trên tập test tách riêng | AUC ≥ 0,75; dấu hệ số đúng 100%; PSI giữa các seed dưới 0,1 |
| *(Kỹ thuật)* Chính sách ngưỡng | Backtest tổn thất mô phỏng | Tổn thất trung bình mỗi chỗ ≤ ${B}_{0}$ khi áp dụng chính sách |
| *(Kỹ thuật)* Đề xuất | So với baseline trên dữ liệu lựa chọn mô phỏng | 0 vi phạm Eligibility; NDCG@5 cao hơn baseline tốt nhất |

### 1.7 Phạm vi MVP (MoSCoW)

- **Must:** chọn tài khoản demo (không mật khẩu); trang Hụi Score có giải thích; Marketplace có nhãn đủ/chưa đủ điều kiện và "còn thiếu X điểm"; chi tiết dây có giải thích điểm tối thiểu; "Dành cho bạn" Top-5 kèm lý do; tham gia mô phỏng **sau khi đồng ý thỏa thuận (P1)**; "Hụi của tôi" có **sổ hụi điện tử (P1)**; **cờ thông báo 100 triệu (P2)**.  
- **Should:** màn **tạo dây hụi**, kéo thanh trượt $c,N$ thì ${T}_{g}$ cập nhật ngay; **chọn kỳ nhận** theo ${T}_{g,k}$; gợi ý "làm gì để tăng điểm"; **mô phỏng một kỳ vỡ hụi, chủ hụi nộp thay (P3)**.  
- **Could:** trợ lý chat LLM giải thích kết quả, luôn có câu mẫu dự phòng khi API lỗi; sinh mẫu văn bản thông báo UBND cấp xã (P2).  
- **Won't:** tiền thật, eKYC thật, cổng thanh toán, hụi có lãi (đấu giá), **nút rút khỏi dây** (P4: chỉ hiển thị điều khoản). MVP chỉ làm **hụi không lãi**, thứ tự nhận theo L5.

### 1.8 Luật chơi hụi trong dự án

**Một câu:** dự án chơi theo **hụi không lãi**, bám khung của Nghị định 19/2019/NĐ-CP về họ, hụi, biêu, phường. **MoMo là nền tảng** (sàn kết nối, trợ lý, trọng tài rủi ro): MoMo **không làm chủ hụi, không giữ tiền hụi, không nộp thay**.

> Phần căn cứ pháp lý dưới đây là cách nhóm đọc văn bản Nghị định để thiết kế sản phẩm, **không phải tư vấn pháp lý**. Trước khi triển khai thật cần luật sư thẩm định, nhất là vai trò của nền tảng trong việc thu, chi tiền.

**Vì sao MoMo không làm chủ hụi**

1. **Pháp lý:** chủ hụi phải là người đủ 18 tuổi, có năng lực hành vi dân sự đầy đủ (Điều 6), tức một cá nhân. Một doanh nghiệp gom tiền của nhiều người dễ rơi vào "huy động vốn trái pháp luật", điều Nghị định cấm (Điều 3).  
2. **Rủi ro:** theo mặc định, chủ hụi phải nộp thay thành viên không góp (Điều 18). Nếu MoMo làm chủ hụi, mỗi người nhận sớm thành một khoản vay MoMo phải bảo lãnh, và sản phẩm thành khoản vay tiêu dùng đội lốt hụi.  
3. **Sáng tạo:** với vai trò nền tảng, thuật toán giải bài toán mới: tự đặt ngưỡng an toàn cho các dây hụi do cộng đồng tạo ra. Với vai trò chủ hụi, thuật toán chỉ còn là chấm điểm tín dụng thông thường.  
4. **Tác động:** mỗi chủ hụi là một "nhà cung cấp" trên sàn. Mô hình mở rộng được mà MoMo không phải bỏ vốn hay giữ rủi ro.

#### 1.8.1 Vai trò các bên

| Bên | Là ai | Được làm | Phải làm |
| :---- | :---- | :---- | :---- |
| **MoMo (nền tảng)** | Doanh nghiệp vận hành app | Niêm yết dây; chấm Hụi Score; tính điểm tối thiểu; chặn hoặc cho tham gia; đề xuất; sinh thỏa thuận và sổ hụi điện tử | Minh bạch điểm, ngưỡng, lý do. **Không** thu giữ tiền, **không** làm chủ hụi, **không** nộp thay |
| **Chủ hụi** | Cá nhân từ 18 tuổi, đủ năng lực hành vi dân sự, Hụi Score $\geq {T}_{g}$ | Tạo dây; thu phần hụi; giao bát cho người nhận; đòi lại phần đã nộp thay | Nộp thay thành viên không góp (mặc định); giữ sổ hụi; thông báo UBND cấp xã khi chạm ngưỡng (P2) |
| **Thành viên** | Cá nhân từ 18 tuổi, qua 5 luật điều kiện (A4) | Nhận bát đúng kỳ; xem sổ hụi | Góp đúng hạn; **tiếp tục góp đến kỳ cuối** kể cả sau khi đã nhận |

#### 1.8.2 Luật vận hành (L1–L9)

| Mã | Luật | Giá trị trong MVP | Căn cứ |
| :---- | :---- | :---- | :---- |
| **L1** | Loại hụi | Hụi không lãi, không hoa hồng: người nhận bát không trả lãi, không trả hoa hồng | NĐ 19/2019, Điều 4 |
| **L2** | Cấu trúc dây | $N$ phần \= $N$ kỳ; mỗi người giữ **1 phần**; mỗi kỳ cả $N$ người góp $c$; một người nhận bát $N\cdot c$; kỳ dài $p\in \{0,5;\ 1\}$ tháng | Điều 4 (phần họ, kỳ mở họ). "1 phần/người" là đơn giản hóa của dự án |
| **L3** | Cân bằng tiền | Ai cũng góp tổng $N\cdot c$ và nhận đúng $N\cdot c$. Người nhận ở kỳ $k$ còn nợ dây $(N-k)\cdot c$ | Hệ quả toán học; là cơ sở của $EAD$ trong A3 |
| **L4** | Chủ hụi | Người dùng cá nhân; nhận kỳ 1 theo thỏa thuận mặc định; cần ${S}_{{o}_{g}}\geq {T}_{g,1}={T}_{g}$ | Điều 6; ngưỡng là luật của dự án |
| **L5** | Thứ tự nhận | Must: theo thứ tự tham gia. Should: chọn kỳ còn trống với ${S}_{u}\geq {T}_{g,k}$. Cách xếp thứ tự ghi trong thỏa thuận | Điều 19: thứ tự do các bên thỏa thuận (bốc thăm, biểu quyết, lựa chọn…) |
| **L6** | Điều kiện tham gia | 5 luật theo thứ tự ở A4 (còn chỗ, tối đa 3 dây, gánh nặng ≤ 30%, hồ sơ mỏng, điểm) | Luật của dự án; thành viên đủ 18 tuổi theo Điều 5 |
| **L7** | Điểm tối thiểu và niêm yết | ${T}_{g}$ tính theo A3; ${T}_{g}$ chưa kẹp vượt 90 thì **không cho niêm yết**, gợi ý ${c}^{max}$ | Luật của dự án |
| **L8** | Định nghĩa vỡ hụi | 2 kỳ liên tiếp không góp, hoặc trễ quá 60 ngày | Luật của dự án (dùng làm nhãn và để mô phỏng) |
| **L9** | Tiền | MVP chỉ mô phỏng, không có giao dịch thật | Phạm vi MVP |

#### 1.8.3 Bốn luật bổ sung vào PRD (P1–P4)

| Mã | Luật | Cách sản phẩm thực hiện | Mức MVP | Căn cứ |
| :---- | :---- | :---- | :---- | :---- |
| **P1** | **Thỏa thuận bằng văn bản và sổ hụi điện tử** | Trước khi bấm tham gia, app hiện thỏa thuận sinh tự động từ dữ liệu dây: chủ hụi, số người, phần hụi, kỳ mở, thứ tự nhận, trách nhiệm nộp thay, điều khoản rút khỏi và chấm dứt. Người dùng phải tick "Tôi đồng ý"; `POST /join` bắt buộc gửi kèm `agreement_version`. Sổ hụi ghi từng kỳ: ngày góp, số tiền từng thành viên góp, người nhận, số tiền nhận, khoản nộp thay | **Must** | Điều 7 (thỏa thuận lập thành văn bản); Điều 12 (sổ họ) |
| **P2** | **Cờ thông báo chính quyền** | Khi bát một kỳ $N\cdot c\geq 100.000.000$ đ, hoặc chủ hụi tổ chức từ 2 dây trở lên, app hiện banner nhắc chủ hụi thông báo bằng văn bản cho UBND cấp xã. **Không chặn** niêm yết. Ví dụ: 5 triệu × 20 người chạm đúng ngưỡng | **Must** (banner); Could (sinh mẫu văn bản thông báo) | Điều 14 |
| **P3** | **Xử lý khi có người vỡ hụi** | Chủ hụi nộp thay phần của người không góp, rồi có quyền đòi lại từ người đó. Sổ hụi ghi dòng "Chủ hụi nộp thay"; người vỡ hụi chuyển trạng thái `DEFAULTED` và bị trừ điểm ở lần chấm sau. **MoMo không bồi hoàn** | **Should**: mô phỏng 1 kịch bản bằng `POST /demo/simulate-default` | Điều 18 (nộp thay là mặc định, trừ khi có thỏa thuận khác) |
| **P4** | **Rút khỏi dây** | Thỏa thuận ghi rõ: thành viên đã nhận bát muốn rút phải góp nốt các phần chưa góp; thành viên chưa nhận bát rút theo thỏa thuận. App **chỉ hiển thị điều khoản**, không có nút rút | **Won't** (chỉ hiển thị điều khoản) | Điều khoản về rút khỏi dây họ của NĐ 19/2019 |

**Nguồn tham khảo:** [Nghị định 19/2019/NĐ-CP — văn bản tại VCCI](https://vanban.vcci.com.vn/nghi-dinh-192019nd-cp-ve-ho-hui-bieu-phuong) · [Thư viện Pháp luật](https://thuvienphapluat.vn/van-ban/Tien-te-Ngan-hang/Nghi-dinh-19-2019-ND-CP-quy-dinh-ve-ho-hui-bieu-phuong-386324.aspx) · [VKSND tối cao: quy định về tổ chức họ, hụi](https://vksndtc.gov.vn/tin-tuc/quy-dinh-ve-to-chuc-ho-hui-bieu-phuong-t752.html?Page=11)

---

## Phần 2 — Lộ trình 6 phase

### 2.1 Bản đồ phụ thuộc, song song và lịch theo giờ

**Phân vai.** **A** là Risk Lead (Phase 3), **B** là Recommendation Lead (Phase 4), **C** là Product & Engineering Lead (Phase 5). Phase 1, 2 và 6 làm chung theo phân công trong từng bước.

**Phụ thuộc ở cấp phase**

| Phase | Phụ thuộc vào | Chạy song song với | Được dùng bởi | Người chính | Khung giờ |
| :---- | :---- | :---- | :---- | :---- | :---- |
| P1 Hợp đồng | — | — | P2, P3, P4, P5, P6 | Cả nhóm | 02/12 08:00–10:00 |
| P2 Dữ liệu | P1 (1.2, 1.3) | P5 (5.1–5.3) | P3, P4, P5 (dữ liệu demo) | A \+ B | 02/12 10:00–14:00 |
| P3 Thuật toán A | P1 (1.3), P2 (2.4, 2.5) | P4, P5 | P4 (4.3, 4.6), P5 (5.5), P6 (6.1) | A | 02/12 14:00–20:00; 03/12 06:30–10:00 |
| P4 Thuật toán B | P2 (2.5), P3 (3.6 v0 → 3.8) | P3, P5 | P5 (5.5), P6 (6.1) | B | 02/12 14:00–20:00; 03/12 06:30–10:00 |
| P5 Ứng dụng | P1 (1.1, 1.4, 1.5); P3 \+ P4 chỉ từ 5.5 | P2, P3, P4 | P6 (6.2, 6.5, 6.6) | C | 02/12 10:00–23:00; 03/12 06:30–12:00 |
| P6 Kiểm định và nộp | P3 (3.7), P4 (4.6), P5 (5.6) | P5 (5.6) trong buổi sáng 03/12 | Vòng chung kết | Cả nhóm | 03/12 10:00–21:00 |

**Đường găng (critical path):** 1.1 → 1.2 → 2.1 → 2.3 → 2.4 → 3.1 → 3.2 → 3.3 → 3.6 → 5.5 → 5.6 → 6.2 → 6.3 → 6.5 → 6.8. Trễ ở bất kỳ bước nào trên đường này đều làm trễ ngày nộp. Khi thiếu người, ưu tiên dồn sức vào đường này.

**Quy tắc song song**

1. Phase 1 là phase duy nhất **chặn tất cả**. Sau cổng G1, ba người tách nhánh.  
2. **Phase 5 không chờ Phase 3 và 4\.** C dựng app trên fixtures đúng hợp đồng API, đến G3 thì thay bằng engine thật.  
3. **Phase 3 và Phase 4 chạy song song.** Phase 4 dùng hàm Eligibility giả (cùng chữ ký) cho đến khi A bàn giao `eligibility()` v0 ở Bước 3.6.  
4. Phase 2 chia đôi: A sinh `users` và `payments`, B sinh `user_prefs`, `hui_groups` và `interactions`. Hai phần độc lập nhờ chỉ dùng chung dải `user_id` cố định.  
5. Phase 6 bắt đầu sớm một phần (slide từ 10:00 ngày 03/12) nhưng **video chỉ quay sau khi đóng băng** (G5).

```mermaid
flowchart TB
  subgraph P1[Phase 1 · Hợp đồng · cả nhóm]
    s11[1.1 PRD + kịch bản demo] --> s12[1.2 Hợp đồng dữ liệu]
    s11 --> s13[1.3 Hợp đồng công thức]
    s11 --> s15[1.5 Repo]
    s12 --> s14[1.4 Hợp đồng API + fixtures]
    s13 --> s14
  end
  subgraph P2[Phase 2 · Dữ liệu · A và B]
    s21[2.1 Sinh users + payments · A] --> s23[2.3 Kiểm tra chất lượng]
    s22[2.2 Sinh groups + prefs + interactions · B] --> s23
    s23 --> s24[2.4 Đặc trưng rủi ro · A]
    s23 --> s25[2.5 Đặc trưng sở thích + dây · B]
  end
  subgraph P3[Phase 3 · Thuật toán A · A]
    s31[3.1 Chia tập + baseline] --> s32[3.2 Binning WoE] --> s33[3.3 LR → scorecard + hiệu chỉnh]
    s34[3.4 Hàm ngưỡng T_g] --> s35[3.5 Hiệu chỉnh B0 + backtest]
    s33 --> s35
    s33 --> s36[3.6 Eligibility + giải thích]
    s34 --> s36
    s35 --> s37[3.7 Kiểm định Risk]
    s36 --> s37 --> s38[3.8 Xuất artifact]
  end
  subgraph P4[Phase 4 · Thuật toán B · B]
    s41[4.1 Ma trận phân khúc] --> s42[4.2 K-Means] --> s44[4.4 Hàm R u,g + tinh chỉnh w]
    s43[4.3 Ứng viên + lọc cứng] --> s44 --> s45[4.5 MMR + lý do] --> s46[4.6 Đánh giá đề xuất] --> s47[4.7 Xuất artifact]
  end
  subgraph P5[Phase 5 · Ứng dụng · C]
    s51[5.1 Khung + deploy thử] --> s52[5.2 API trên fixtures]
    s53[5.3 Hệ thống giao diện] --> s54[5.4 Dựng màn hình]
    s52 --> s54 --> s55[5.5 Tích hợp engine thật] --> s56[5.6 Triển khai bền vững]
  end
  subgraph P6[Phase 6 · Kiểm định và nộp · cả nhóm]
    s61[6.1 Tổng hợp bằng chứng] --> s64[6.4 Slide]
    s62[6.2 Kiểm thử E2E] --> s63[6.3 Đóng băng + sửa lỗi] --> s65[6.5 Video]
    s63 --> s66[6.6 Hướng dẫn 1 trang]
    s63 --> s67[6.7 README + zip]
    s64 --> s68[6.8 Nộp + khóa]
    s65 --> s68
    s66 --> s68
    s67 --> s68
  end
  s12 --> s21
  s12 --> s22
  s13 --> s21
  s13 --> s34
  s24 --> s31
  s25 --> s41
  s25 --> s34
  s36 -. eligibility v0 .-> s43
  s15 --> s51
  s14 --> s52
  s11 --> s53
  s38 --> s55
  s47 --> s55
  s37 --> s61
  s46 --> s61
  s56 --> s62
```

&nbsp;

**Lịch theo giờ** (giả định bắt đầu 08:00 ngày 02/12; nếu bắt đầu muộn hơn, dời tất cả các mốc nhưng **giữ nguyên G5 và G6**):

```mermaid
gantt
  title Lịch 02/12 – 03/12/2026 (GMT+7)
  dateFormat YYYY-MM-DD HH:mm
  axisFormat %d/%m %H:%M
  section Cả nhóm
  P1 Hợp đồng · G1 10h                  :p1, 2026-12-02 08:00, 2h
  Tích hợp E2E v1 · G4 23h              :int, 2026-12-02 20:00, 3h
  Ngủ                                    :crit, 2026-12-02 23:30, 7h
  P6 Kiểm thử E2E + sửa lỗi              :p62, 2026-12-03 12:00, 2h
  Đóng băng tính năng G5                 :milestone, 2026-12-03 14:00, 0h
  Video + hướng dẫn + README             :p65, 2026-12-03 14:00, 4h
  Nộp bản đủ 4 phần                      :milestone, 2026-12-03 18:00, 0h
  Kiểm tra cuối + nộp lại · G6 21h      :p68, 2026-12-03 18:00, 3h
  section A · Risk
  P2 users + payments + đặc trưng rủi ro :a2, 2026-12-02 10:00, 4h
  P3 Hụi Score + ngưỡng + Eligibility    :a3, 2026-12-02 14:00, 6h
  P3 Hiệu chỉnh + kiểm định Risk         :a37, 2026-12-03 06:30, 210m
  P6 Slide (Risk) + bằng chứng           :a6, 2026-12-03 10:00, 2h
  section B · Recommendation
  P2 groups + prefs + interactions       :b2, 2026-12-02 10:00, 4h
  P4 K-Means + đề xuất                   :b4, 2026-12-02 14:00, 6h
  P4 Đánh giá đề xuất                    :b46, 2026-12-03 06:30, 210m
  P6 Slide (Rec) + bằng chứng            :b6, 2026-12-03 10:00, 2h
  section C · Product
  P5 Khung + deploy thử + API fixtures   :c1, 2026-12-02 10:00, 4h
  P5 Giao diện 7 màn hình                :c4, 2026-12-02 14:00, 6h
  P5 Hoàn thiện UI + triển khai bền vững :c6, 2026-12-03 06:30, 330m
```

&nbsp;

| Cổng | Thời điểm | Điều kiện qua cổng | Nếu trượt |
| :---- | :---- | :---- | :---- |
| **G1** | 02/12 10:00 | `PRD.md`, `models.py`, `policy.yaml`, fixtures đã merge | Không tách nhánh; cả nhóm xử lý phần còn thiếu |
| **G2** | 02/12 14:00 | Dữ liệu đã qua kiểm tra chất lượng; 3 file đặc trưng đã đóng băng | Dùng bản dữ liệu đơn giản hơn (ít kịch bản), không trễ Phase 3 và 4 |
| **G3** | 02/12 20:00 | `huiscore` và `huirec` xuất được artifact v0 | Engine dùng baseline (LR thô hoặc trọng số chuyên gia); bản đẹp hơn để sáng mai |
| **G4** | 02/12 23:00 | Luồng E2E chạy trên **link thật** | Sửa lỗi deploy là việc đầu tiên sáng 03/12 |
| **G5** | 03/12 14:00 | Đóng băng tính năng; chỉ sửa lỗi | Cắt các mục Should và Could chưa xong |
| **G6** | 03/12 21:00 | Đã nộp bản cuối; đã tắt auto-deploy; đã gắn tag release | Hạn cứng 23:59:59, không có gia hạn |

---

### Phase 1 — Chốt sản phẩm và ba hợp đồng

**02/12, 08:00–10:00 · cả nhóm**

|  |  |
| :---- | :---- |
| **Mục tiêu** | Thống nhất phạm vi, định nghĩa và giao diện giữa các module. Sau G1 không đổi, trừ khi cả nhóm đồng ý |
| **Đầu vào** | Contest Brief (đề bài, 3 chủ đề, tiêu chí chấm, 4 sản phẩm nộp); ý tưởng Hụi Marketplace; Phần 1 của tài liệu này |
| **Đầu ra** | `PRD.md` (1 trang); `schema.md` \+ `models.py` (Pydantic); `policy.yaml`; hợp đồng API \+ `fixtures/*.json`; repo khung |
| **Phụ thuộc** | Không |
| **Được dùng bởi** | Phase 2 (schema, nhãn), Phase 3 (policy), Phase 4 (policy, schema), Phase 5 (API, fixtures), Phase 6 (kịch bản demo) |

**Bước 1.1 — PRD 1 trang và kịch bản demo** · cả nhóm · 30 phút

- **Mục tiêu:** chốt người dùng, vấn đề, chủ đề dự thi, MVP và luồng demo 3 phút.  
- **Đầu vào:** Contest Brief, Phần 1\. **Phụ thuộc:** không.  
- **Đầu ra:** `PRD.md` gồm 6 mục. **Dùng bởi:** 1.2, 1.3, 1.4, 1.5, 5.3, 6.5.  
  1. Câu vấn đề.  
  2. 3 persona: người góp hụi, chủ hụi, người mới chưa có lịch sử.  
  3. **Vai trò các bên** (bảng 1.8.1): MoMo là nền tảng, không làm chủ hụi.  
  4. **Luật chơi L1–L9** (bảng 1.8.2).  
  5. **Bốn luật bổ sung P1–P4** (bảng 1.8.3), mỗi luật có mức MoSCoW, màn hình thể hiện và endpoint liên quan.  
  6. Bảng MoSCoW và kịch bản demo 8–10 bước, trong đó có cảnh đồng ý thỏa thuận (P1) và cờ 100 triệu (P2).  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Demo-first:** viết kịch bản video 3 phút trước, rồi suy ngược ra tính năng nào là Must.  
  2. **Câu vấn đề theo mẫu:** "\[Ai\] cần \[gì\] vì \[rủi ro\]; hiện tại \[cách cũ\] dẫn tới \[hậu quả\]".  
  3. **MoSCoW** có cột *Won't* viết rõ để chặn phình phạm vi.  
  4. **Bảng truy vết luật → tính năng:** mỗi luật L/P trỏ tới màn hình, endpoint và kịch bản kiểm thử thể hiện nó. Không luật nào chỉ nằm trên giấy.

**Bước 1.2 — Hợp đồng dữ liệu** · B \+ C · 40 phút · song song với 1.3

- **Mục tiêu:** một định nghĩa duy nhất cho mọi bảng, cột, kiểu, đơn vị và miền giá trị.  
- **Đầu vào:** PRD. **Phụ thuộc:** 1.1.  
- **Đầu ra:** `schema.md` và `models.py` cho 5 bảng dữ liệu mô phỏng và 2 bảng sinh lúc chạy app (`memberships`, `ledger` cho sổ hụi P1). **Dùng bởi:** 2.1, 2.2, 2.3, 1.4, 5.2.

| Bảng | Khóa | Cột chính |
| :---- | :---- | :---- |
| `users` | `user_id` (1…5000) | `tenure_months`, `ekyc_level`, `inflow_month_avg`, `obligations_month`, `balance_avg`, `archetype` (ẩn, chỉ dùng để kiểm tra) |
| `payments_monthly` | `user_id`, `month` (1…24) | `due_amount`, `paid_amount`, `days_late`, `status` ∈ {on\_time, late, missed} |
| `user_prefs` | `user_id` | `pref_contribution`, `pref_duration_m`, `goal` ∈ {tích lũy, cần vốn, linh hoạt}, `goal_horizon_m`, `max_contribution` |
| `hui_groups` | `group_id` | `contribution`, `n_slots`, `period_m`, `filled`, `status`, `organizer_id`, `start_month` |
| `interactions` | `user_id`, `group_id`, `event` | `event` ∈ {view, save, join}, `ts` |
| `memberships` *(sinh lúc chạy app, SQLite)* | `user_id`, `group_id` | `slot_k`, `agreement_version`, `joined_at`, `status` ∈ {active, defaulted, completed} |
| `ledger` *(sổ hụi, sinh lúc chạy app)* | `group_id`, `period`, `user_id`, `type` | `type` ∈ {contribute, payout, cover\_by\_organizer}, `amount`, `date` |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Pydantic model làm hợp đồng chạy được:** dữ liệu sai kiểu thì báo lỗi ngay.  
  2. **Data dictionary dạng bảng:** tên, ý nghĩa, kiểu, đơn vị, miền, cách xử lý thiếu, thuật toán dùng.  
  3. **ERD tối giản**, khóa `user_id` và `group_id`. Quy ước: tiền tính bằng VNĐ số nguyên, thời gian tính bằng tháng.

**Bước 1.3 — Hợp đồng công thức và tham số chính sách** · A · 30 phút · song song với 1.2

- **Mục tiêu:** chốt định nghĩa vỡ nợ, thang điểm, công thức ngưỡng và luật Eligibility trong **một file cấu hình**.  
- **Đầu vào:** PRD, công thức A1–A4 và B. **Phụ thuộc:** 1.1.  
- **Đầu ra:** `policy.yaml` và bảng quyết định A4. **Dùng bởi:** 2.1 (nhãn), 3.3, 3.4, 3.6, 4.3, 5.2.

```yaml
label:   {obs_window: [1, 12], perf_window: [13, 24], default: "2 kỳ liên tiếp missed OR days_late > 60"}
scale:   {A: 60, odds0: 20, PDO: 10, clip: [0, 100]}
threshold: {B0: 300000, LGD: 0.6, PD_cap: 0.30, T_min: 35, T_max: 90, exposure: "worst_slot"}
eligibility: {max_burden: 0.30, max_active_groups: 3, thin_file: {tenure_lt: 3, review_if_T_gt: 50}}
recommend: {K: 5, mmr_lambda: 0.7, sigma_amount: 0.693, sigma_duration: 4, tau_goal: 3}
rules:   {hui_type: "khong_lai", shares_per_member: 1, organizer_slot: 1, slot_order: "join_order",   # L1, L2, L4, L5
          notify_pot_vnd: 100000000, notify_organizer_groups_ge: 2,                              # P2
          default_cover: "organizer", platform_covers: false, withdrawal: "terms_only"}           # P3, P4
```

&nbsp;

- **Kỹ thuật, theo ưu tiên:**  
  1. **Config-as-code:** mọi con số chính sách nằm trong `policy.yaml`, code không chứa hằng số rời.  
  2. **Decision table:** thứ tự kiểm tra và mã lý do như bảng A4.  
  3. **Luật chơi cũng là cấu hình:** L1–L9 và P1–P4 có tham số trong khối `rules`, để thay đổi luật không phải sửa code.  
  4. Ghi rõ giả định và đơn vị ngay cạnh tham số.

**Bước 1.4 — Hợp đồng API và dữ liệu mẫu** · C · 30 phút

- **Mục tiêu:** frontend dựng được toàn bộ màn hình trước khi có engine thật.  
- **Đầu vào:** `models.py`, `policy.yaml`. **Phụ thuộc:** 1.2, 1.3.  
- **Đầu ra:** endpoint có kiểu dữ liệu đầy đủ và `fixtures/*.json` cho 5 tài khoản demo. **Dùng bởi:** 5.2, 5.4, 4.3 (chữ ký hàm).

| Endpoint | Trả về |
| :---- | :---- |
| `GET /users/{id}/score` | ${S}_{u}$, điểm từng đặc trưng, 3 mã lý do, cờ `thin_file` |
| `GET /groups?user_id=&filters` | Danh sách dây kèm ${T}_{g}$, trạng thái Eligibility, khoảng thiếu |
| `GET /groups/{id}?user_id=` | Chi tiết dây, $EAD$, ${T}_{g}$, ${T}_{g,k}$ theo từng kỳ, giải thích |
| `GET /eligibility?user_id=&group_id=&slot=` | Trạng thái, mã lý do, khoảng thiếu |
| `GET /groups/{id}/agreement` | Văn bản thỏa thuận sinh từ dữ liệu dây kèm `agreement_version` (P1, P4) |
| `GET /groups/{id}/ledger` | Sổ hụi điện tử: góp, nhận, nộp thay theo từng kỳ (P1, P3) |
| `GET /users/{id}/recommendations?k=5` | Top-K, $R(u,g)$, 2 lý do mỗi dây; khu "gần đủ điều kiện" tách riêng |
| `POST /groups/{id}/join` | Kết quả tham gia. Server kiểm tra lại Eligibility và **bắt buộc** `agreement_version` khớp bản hiện hành (P1) |
| `POST /threshold/preview` | ${T}_{g}$ và ${T}_{g,k}$ cho $(c,N,p)$ bất kỳ, kèm cờ `notify_required` (P2) (màn tạo dây) |
| `POST /demo/simulate-default` | Mô phỏng một thành viên vỡ hụi: ghi sổ "chủ hụi nộp thay", đổi trạng thái `DEFAULTED` (P3, Should) |
| `POST /demo/reset`, `GET /health` | Đặt lại demo; kiểm tra sống |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Contract-first:** viết response model Pydantic trước, FastAPI tự sinh OpenAPI.  
  2. **Fixtures JSON đúng hợp đồng** làm dữ liệu giả cho frontend.  
  3. **Chữ ký hàm Python khớp API:** `score(uid)`, `threshold(c, N, p, slot=None)`, `eligibility(uid, gid, slot=None)`, `recommend(uid, k)`.

**Bước 1.5 — Repo và quy trình làm việc** · C · 10 phút · song song với 1.2–1.4

- **Mục tiêu:** một repo, một lệnh chạy, không ai sửa đè lên ai.  
- **Đầu vào:** phân công. **Phụ thuộc:** 1.1.  
- **Đầu ra:** monorepo `data/`, `huiscore/` (A), `huirec/` (B), `api/` \+ `web/` (C), `reports/`, `Makefile` với `make data | train | test | serve | all`. **Dùng bởi:** mọi phase.  
- **Kỹ thuật, theo ưu tiên:**  
  1. Mỗi người một thư mục; merge nhỏ, thường xuyên, qua pull request.  
  2. `random_state` cố định ở mọi nơi để kết quả chạy lại giống hệt.  
  3. GitHub Actions chạy `pytest` mỗi lần push.

---

### Phase 2 — Dữ liệu mô phỏng và đặc trưng

**02/12, 10:00–14:00 · A và B song song**

|  |  |
| :---- | :---- |
| **Mục tiêu** | Bộ dữ liệu mô phỏng **có logic nhân quả** (không random độc lập), có nhãn vỡ nợ không rò rỉ, đủ kịch bản biên; đặc trưng được tính **một lần** cho cả hai thuật toán |
| **Đầu vào** | `models.py`, `policy.yaml` (định nghĩa nhãn, cửa sổ) |
| **Đầu ra** | `data/raw/*.parquet`, `data/processed/{risk_features, pref_features, group_features}.parquet`, `feature_dictionary.md`, `data_quality.md`, script sinh dữ liệu |
| **Phụ thuộc** | Phase 1: Bước 1.2 và 1.3 |
| **Được dùng bởi** | Phase 3 (2.4 \+ phần dây của 2.5), Phase 4 (2.5), Phase 5 (dữ liệu demo thật thay fixtures) |
| **Cổng ra G2 (14:00)** | 3 file đặc trưng đóng băng; `data_quality.md` không còn lỗi chặn |

Quy mô: 5.000 người, 150 dây, 24 tháng thanh toán (khoảng 120.000 dòng), khoảng 30.000 tương tác.

**Bước 2.1 — Sinh người dùng, lịch sử thanh toán và nhãn** · A · 2 giờ

- **Mục tiêu:** dữ liệu người dùng có tương quan hợp lý và nhãn vỡ nợ sinh từ một **mô hình biết trước**, để sau đó kiểm chứng được mô hình học lại đúng.  
- **Đầu vào:** `users`, `payments_monthly` trong `models.py`; nhãn trong `policy.yaml`. **Phụ thuộc:** 1.2, 1.3.  
- **Đầu ra:** `users.parquet`, `payments_monthly.parquet`, `truth.json` (hệ số thật của mô hình sinh). **Dùng bởi:** 2.3, 2.4, 3.7 (so hệ số).  
- **Cách sinh** (mô hình biến ẩn):

$$
\text{archetype}\sim\mathrm{Cat}(\boldsymbol\pi),\quad r_u\sim\mathcal N(\mu_{arch},1)\ \ (\text{rủi ro ẩn})
$$

&nbsp;

$$
\ln(\text{inflow}_u)\sim\mathcal N(\mu_{inc}-0{,}3\,r_u,\ 0{,}5^2),\quad
\Pr(\text{trễ}_{u,t})=\sigma(\alpha_0+\alpha_1 r_u+\alpha_2\,\text{burden}_u+\varepsilon_t)
$$

&nbsp;

$$
\Pr(\text{default}_u=1)=\sigma\!\Big(\gamma_0+\textstyle\sum_j\gamma_j\,\tilde x_{uj}+0{,}5\,r_u\Big),\quad \tilde x \text{ lấy từ tháng 1–12}
$$

&nbsp;

Chỉnh ${\gamma }_{0}$ để tỷ lệ vỡ nợ chung khoảng 8%. Hành vi tháng 13–24 sinh theo nhãn (người vỡ nợ có 2 kỳ missed liên tiếp), nên **nhãn chỉ nhìn thấy được trong cửa sổ kết quả**. Thêm kịch bản: 10% hồ sơ mỏng (tuổi tài khoản dưới 3 tháng), 5% thiếu `inflow`, 2% ngoại lai.

- **Kỹ thuật, theo ưu tiên:**  
  1. **Lấy mẫu có điều kiện theo archetype** (lognormal cho tiền, Beta cho tỷ lệ, Bernoulli cho sự kiện) bằng `numpy.random.default_rng(seed)`.  
  2. **Liên kết logistic với hệ số biết trước** để sinh nhãn: cho ground truth kiểm chứng ở 3.7.  
  3. **Tách cửa sổ quan sát và cửa sổ kết quả** (point-in-time) để chặn rò rỉ nhãn.  
  4. *(Chỉ khi cần thêm tương quan)* Gaussian copula: `multivariate_normal` rồi biến đổi về phân phối biên.

**Bước 2.2 — Sinh dây hụi, sở thích và tương tác** · B · 2 giờ · song song với 2.1

- **Mục tiêu:** dây hụi đa dạng về giá trị và thời gian; sở thích và lựa chọn của người dùng có "sự thật ẩn" để đánh giá đề xuất.  
- **Đầu vào:** `user_prefs`, `hui_groups`, `interactions` trong `models.py`; dải `user_id` 1…5000. **Phụ thuộc:** 1.2.  
- **Đầu ra:** `user_prefs.parquet`, `hui_groups.parquet`, `interactions.parquet`, `choice_truth.json`. **Dùng bởi:** 2.3, 2.5, 4.6.  
- **Cách sinh:** $c\in\{100\text{k},200\text{k},500\text{k},1\text{tr},2\text{tr},5\text{tr}\}$ có trọng số; $N\in \{6,10,12,15,20,24\}$; $p\in \{0,5;\ 1\}$ tháng. Lựa chọn của người dùng sinh từ **mô hình lựa chọn rời rạc** với tiện ích ẩn ${U}^{*}$ có **dạng hàm khác** $R(u,g)$ (ví dụ dạng bậc thang theo ngân sách) cộng nhiễu Gumbel. Nhờ vậy đánh giá ở 4.6 không bị vòng lặp tự khẳng định.

$$
\Pr(u \text{ chọn } g)=\frac{\exp(U^*_{ug})}{\sum_{g'\in\mathcal C_u}\exp(U^*_{ug'})}
$$

&nbsp;

- **Kỹ thuật, theo ưu tiên:**  
  1. **Mô hình lựa chọn rời rạc (multinomial logit, Gumbel-max)** để sinh view, save, join.  
  2. **Sinh có điều kiện:** `pref_contribution` tương quan với `inflow` (log-log, nhiễu 0,3).  
  3. **Tách sự thật ẩn khỏi mô hình** (${U}^{*}\ne R$) và lưu `choice_truth.json` để chấm 4.6.

**Bước 2.3 — Kiểm tra chất lượng dữ liệu (EDA làm một lần duy nhất)** · A và B, mỗi người phần của mình · 45 phút

- **Mục tiêu:** chứng minh dữ liệu đúng hợp đồng và đúng logic nghiệp vụ trước khi tính đặc trưng.  
- **Đầu vào:** dữ liệu thô từ 2.1, 2.2. **Phụ thuộc:** 2.1, 2.2.  
- **Đầu ra:** `data_quality.md` (bảng kiểm tra đạt/không đạt) và 6 biểu đồ: phân phối inflow, tỷ lệ vỡ nợ theo archetype, tỷ lệ trễ theo tháng, phân phối $c$ và $N$, ma trận tương quan, số tương tác mỗi người. **Dùng bởi:** 2.4, 2.5, 6.1.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Kiểm tra bằng code** (`pandera` hoặc `assert`): miền giá trị, khóa ngoại, `filled ≤ n_slots`, không có thanh toán trước ngày đến hạn khi bị đánh `missed`.  
  2. **Kiểm tra logic nhân quả:** tỷ lệ vỡ nợ phải tăng đơn điệu theo archetype rủi ro. Nếu không, mô hình sinh đang sai.  
  3. `describe()` và 6 biểu đồ cố định. Không làm EDA lại ở Phase 3 hay Phase 4\.

**Bước 2.4 — Đặc trưng rủi ro** · A · 1 giờ

- **Mục tiêu:** biến dữ liệu thô tháng 1–12 thành đặc trưng có ý nghĩa nghiệp vụ, bền với hồ sơ mỏng.  
- **Đầu vào:** dữ liệu sạch. **Phụ thuộc:** 2.3.  
- **Đầu ra:** `risk_features.parquet` (kèm cột `default` từ tháng 13–24) và phần rủi ro của `feature_dictionary.md`. **Dùng bởi:** 3.1.

| Đặc trưng | Định nghĩa | Hướng tác động lên rủi ro |
| :---- | :---- | :---- |
| `on_time_rate_s` | $\dfrac{\#\text{đúng hạn}+\alpha}{\#\text{kỳ}+\alpha+\beta}$, với $\alpha =4,\ \beta =1$ (làm trơn Beta) | Giảm |
| `max_days_late_12m` | $\max_t \text{days\_late}_t$ | Tăng |
| `n_missed_12m` | Số kỳ `missed` | Tăng |
| `log_inflow` | $\ln(\text{inflow\_month\_avg}+1)$ | Giảm |
| `inflow_cv` | Độ lệch chuẩn / trung bình của inflow 12 tháng | Tăng |
| `burden_ratio` | obligations / inflow, cắt ở 3 | Tăng |
| `buffer_months` | balance\_avg / obligations, cắt ở 12 | Giảm |
| `tenure_months` | Tuổi tài khoản | Giảm |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Tổng hợp theo cửa sổ** (`groupby` trên tháng 1–12).  
  2. **Làm trơn Beta–Binomial** cho tỷ lệ: người có 2 kỳ đúng hạn không được 100% như người có 12 kỳ.  
  3. **Đặc trưng tỷ lệ với mẫu số an toàn** (cộng 1, cắt trần) và **winsorize p1–p99**.  
  4. **Không dùng** tuổi, giới tính, vùng miền (công bằng và tuân thủ).

**Bước 2.5 — Đặc trưng sở thích và đặc trưng dây hụi** · B · 1 giờ · song song với 2.4

- **Mục tiêu:** đặc trưng cho phân khúc, xếp hạng và tính ngưỡng.  
- **Đầu vào:** dữ liệu sạch. **Phụ thuộc:** 2.3.  
- **Đầu ra:** `pref_features.parquet` (`log_pref_c`, `pref_duration_m`, one-hot `goal`, `goal_horizon_m`, `n_views`, `n_saves`, `save_rate`, `avg_c_viewed_log`) và `group_features.parquet` (`log_c`, `N`, `p`, $M=N\,p$, pot $=N\,c$, $EAD=c(N-1)$, `fill_rate`, `organizer_id`). **Dùng bởi:** 3.4, 3.5, 4.1, 4.3, 4.4.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Biến đổi log cho tiền** (so sánh tương đối: 200k so với 400k giống 1tr so với 2tr).  
  2. **One-hot** cho biến phân loại ít mức.  
  3. **Đặc trưng hành vi đếm** từ `interactions`, làm trơn khi người dùng chưa có tương tác.

---

### Phase 3 — Hụi Score và điểm tối thiểu của dây hụi (Thuật toán A)

**02/12 14:00–20:00 và 03/12 06:30–10:00 · A (B phản biện ở 3.7)**

|  |  |
| :---- | :---- |
| **Mục tiêu** | Tính ${S}_{u}$ đã hiệu chỉnh xác suất; tính ${T}_{g}$, ${T}_{g,k}$ bằng công thức tổn thất kỳ vọng; ra quyết định Eligibility có giải thích; chứng minh chính sách giữ tổn thất trong ngân sách |
| **Đầu vào** | `risk_features.parquet`, `group_features.parquet`, `policy.yaml`, `truth.json` |
| **Đầu ra** | Gói `huiscore/` (`score`, `threshold`, `eligibility`, `explain`); `scorecard.json`; `user_scores.parquet`; `group_thresholds.parquet`; `risk_report.md`; unit test |
| **Phụ thuộc** | Phase 1 (1.3), Phase 2 (2.4, phần dây của 2.5) |
| **Được dùng bởi** | Phase 4 (`eligibility()` ở 4.3), Phase 5 (5.5), Phase 6 (6.1) |

**Bước 3.1 — Chia tập và baseline** · 30 phút

- **Mục tiêu:** tạo thước đo để mọi cải tiến sau so sánh được.  
- **Đầu vào:** `risk_features.parquet`. **Phụ thuộc:** 2.4.  
- **Đầu ra:** `train/valid/test` 60/20/20 phân tầng theo nhãn; AUC của baseline. **Dùng bởi:** 3.2, 3.3, 3.7.  
- **Kỹ thuật, theo ưu tiên:**  
  1. `train_test_split(stratify=y, random_state=42)`; **test khóa lại đến 3.7**.  
  2. Baseline: `Pipeline(StandardScaler, LogisticRegression)` trên đặc trưng thô.  
  3. Ghi lại AUC và Brier của baseline.

**Bước 3.2 — Phân bin WoE đơn điệu và chọn biến** · 1 giờ

- **Mục tiêu:** mỗi đặc trưng thành 3–6 bin **đơn điệu** về rủi ro, có bin riêng cho giá trị thiếu; loại biến yếu và biến trùng.  
- **Đầu vào:** tập train. **Phụ thuộc:** 3.1.  
- **Đầu ra:** bảng bin (biên, số lượng, tỷ lệ xấu, WoE, IV) và danh sách 6–8 biến cuối cùng kèm lý do. **Dùng bởi:** 3.3.

$$
IV_j=\sum_b\big(\%\text{tốt}_b-\%\text{xấu}_b\big)\,\mathrm{WoE}_{j,b}
$$

&nbsp;

- **Kỹ thuật, theo ưu tiên:**  
  1. **`optbinning.OptimalBinning(monotonic_trend="auto_asc_desc")`**. Dự phòng: chia theo phân vị 5 bin rồi gộp bin kề nhau cho đến khi tỷ lệ xấu đơn điệu.  
  2. **Lọc theo IV:** giữ $0,02\leq IV\leq 0,5$. IV trên 0,5 cần soát lại vì có thể rò rỉ nhãn.  
  3. **Lọc tương quan** $|\rho |>0,7$: giữ biến có IV cao hơn hoặc dễ giải thích hơn.  
  4. **Kiểm tra theo nghiệp vụ:** chiều tác động phải khớp cột "Hướng" ở 2.4.

**Bước 3.3 — Logistic Regression, scorecard và hiệu chỉnh xác suất** · 1,5 giờ

- **Mục tiêu:** mô hình xác suất **đã hiệu chỉnh**, vì ${T}_{g}$ dùng trực tiếp giá trị $PD$, quy ra điểm theo A1–A2.  
- **Đầu vào:** WoE của train và valid. **Phụ thuộc:** 3.2.  
- **Đầu ra:** `scorecard.json` (biên bin → điểm), hàm `score(uid)` trả về điểm tổng, điểm từng đặc trưng và mã lý do. **Dùng bởi:** 3.5, 3.6, 3.7.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **`LogisticRegression(C, penalty="l2")`** trên WoE, chọn $C$ bằng 5-fold CV theo AUC. Mọi ${\beta }_{j}$ phải cùng dấu (trên WoE thì ${\beta }_{j}>0$). Sai dấu thì bỏ biến đó.  
  2. **Hiệu chỉnh xác suất:** vẽ reliability curve trên tập valid. Lệch thì dùng Platt scaling (`CalibratedClassifierCV(method="sigmoid", cv="prefit")`). Isotonic chỉ dùng khi valid đủ lớn.  
  3. **Quy điểm theo PDO** (A2), làm tròn đến số nguyên.  
  4. **Mã lý do:** 3 đặc trưng có $\max_b \text{points}_{j,b}-\text{points}_{j,b_j(u)}$ lớn nhất, tức nơi người dùng mất nhiều điểm nhất.  
  5. *(Dự phòng nếu LR không ổn trước G3)* trọng số chuyên gia trên điểm thành phần chuẩn hóa, giữ nguyên định dạng `scorecard.json`.

**Bước 3.4 — Hàm điểm tối thiểu ${T}_{g}$ và ${T}_{g,k}$** · 45 phút · **làm song song với 3.2–3.3** (chỉ cần `policy.yaml`)

- **Mục tiêu:** hàm thuần, đóng, tất định: $(c,N,p,k)\mapsto T$; kèm hàm ngược để gợi ý cho chủ hụi.  
- **Đầu vào:** `policy.yaml`, `group_features.parquet`. **Phụ thuộc:** 1.3, 2.5.  
- **Đầu ra:** `threshold(c, N, p, slot=None)`, `max_contribution(S, N, p)`, `group_thresholds.parquet`. **Dùng bởi:** 3.5, 3.6, 5.2 (`/threshold/preview`).  
- **Hàm ngược** cho màn tạo dây và gợi ý "bạn có thể tham gia dây tối đa bao nhiêu": với điểm $S$ cho trước, giải ${T}_{g}\leq S$ theo $c$. Lấy $P{D}_{12}=PD(S)$, đổi về $P{D}_{M}=1-(1-P{D}_{12}{)}^{M/12}$, khi đó

$${c}^{max}(S,N,p)=\frac{{B}_{0}}{P{D}_{M}\cdot LGD\cdot (N-1)}$$

&nbsp;

- **Kỹ thuật, theo ưu tiên:**  
  1. **Công thức tổn thất kỳ vọng dạng đóng** (A3). Không cần huấn luyện, không cần dữ liệu.  
  2. **Quy đổi hazard không đổi** giữa các độ dài thời gian.  
  3. **Kẹp sàn và trần**, cộng luật từ chối niêm yết khi $T$ chưa kẹp vượt ${T}_{max}$.  
  4. Hàm ngược dạng đóng để giao diện phản hồi tức thời.

**Bước 3.5 — Hiệu chỉnh tham số chính sách và backtest tổn thất** · 1 giờ

- **Mục tiêu:** chọn ${B}_{0}$ (và kiểm độ nhạy theo $LGD$) để chính sách vừa an toàn vừa không loại quá nhiều người. Đồng thời **chứng minh chính sách hoạt động**: đây là bằng chứng mạnh nhất cho tiêu chí "Tiềm năng tác động".  
- **Đầu vào:** `score()` trên tập test, `threshold()`, dây hụi. **Phụ thuộc:** 3.3, 3.4.  
- **Đầu ra:** giá trị ${B}_{0}$ chốt trong `policy.yaml`, bảng độ nhạy, biểu đồ tổn thất mỗi chỗ có và không có chính sách. **Dùng bởi:** 3.7, 6.1.  
- **Mục tiêu hiệu chỉnh:** người dùng ở trung vị đủ điều kiện với 40–60% số dây; tổn thất mô phỏng trung bình mỗi chỗ không vượt ${B}_{0}$.

$$
\widehat{\text{Loss}}_{\text{chỗ}}=\frac{1}{|\mathcal P|}\sum_{(u,g,k)\in\mathcal P}\mathbb 1[\text{default}_u]\cdot c_g\,(N_g-k)\cdot LGD
$$

&nbsp;

Trong đó $\mathcal P$ là các ghép cặp mô phỏng (người test, dây, kỳ nhận) dưới hai kịch bản: **không lọc** và **lọc bằng $E(u,g)$**.

- **Kỹ thuật, theo ưu tiên:**  
  1. **Grid search 1 chiều** trên $B_0\in\{100\text{k},\dots,1\text{tr}\}$.  
  2. **Backtest Monte Carlo** dùng nhãn thật của tập test (mô hình chưa từng thấy).  
  3. **Phân tích độ nhạy** (bảng hoặc biểu đồ tornado) cho ${B}_{0}$, $LGD$, $P{D}_{cap}$.

**Bước 3.6 — Eligibility engine và giải thích** · 1 giờ · **bàn giao v0 cho B ngay khi xong**

- **Mục tiêu:** hàm quyết định thuần theo bảng A4, kèm lời giải thích người dùng đọc hiểu.  
- **Đầu vào:** `score()`, `threshold()`, `policy.yaml`. **Phụ thuộc:** 3.3, 3.4.  
- **Đầu ra:** `eligibility(uid, gid, slot=None)` trả về `{status, reasons[], gap, score, threshold}`; `explain(uid)` trả về điểm từng đặc trưng, 3 lý do và gợi ý cải thiện. **Dùng bởi:** 4.3 (v0), 3.7, 5.5.  
- **Giải thích "làm gì để tăng điểm"** bằng phản thực tế đơn giản: thay đặc trưng thành bin tốt kế tiếp, tính lại điểm, chỉ đề xuất đặc trưng người dùng **thay đổi được** (ví dụ "Đóng đúng hạn thêm 3 kỳ: \+6 điểm").  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Decision table → hàm thuần** (không trạng thái, cùng đầu vào cho cùng đầu ra).  
  2. **Mã lý do từ scorecard** (3.3) và câu mẫu tiếng Việt cho từng mã.  
  3. **Phản thực tế một bước** trên các đặc trưng thay đổi được.

**Bước 3.7 — Kiểm định Risk engine (làm một lần duy nhất; B phản biện)** · 1,5 giờ · 03/12 sáng

- **Mục tiêu:** chứng minh mô hình đúng, ổn định và hàm quyết định không có lỗi logic.  
- **Đầu vào:** tập test, `truth.json`, toàn bộ `huiscore/`. **Phụ thuộc:** 3.5, 3.6.  
- **Đầu ra:** `risk_report.md` và `tests/test_huiscore.py`. **Dùng bởi:** 3.8, 6.1, 6.4.

| Nhóm | Phép kiểm | Ngưỡng đạt |
| :---- | :---- | :---- |
| Phân biệt | AUC, Gini $=2\,AUC-1$, KS | AUC ≥ 0,75 |
| Hiệu chỉnh | Brier score, reliability curve 10 bin | Đường gần chéo; ECE ≤ 0,03 |
| Đúng bản chất | So $\hat{\beta }$ với `truth.json` | Cùng dấu 100% |
| Ổn định | PSI của phân phối điểm giữa 3 seed sinh dữ liệu | PSI \< 0,1 |
| Tính chất (property-based) | $S\in [0,100]$; ${T}_{g}$ tăng theo $c$ và $N$; ${T}_{g,k}$ giảm theo $k$; tất định | 100% qua |
| Biên | $S={T}_{g}$ → ELIGIBLE; $S={T}_{g}-1$ → NOT\_ELIGIBLE; thiếu `inflow` không gây NaN; hồ sơ mỏng → REVIEW | 100% qua |

- **Kỹ thuật, theo ưu tiên:**  
  1. **`pytest`** cho kiểm thử biên và kịch bản.  
  2. **`hypothesis`** (property-based testing) cho tính đơn điệu và miền giá trị.  
  3. `sklearn.metrics` (`roc_auc_score`, `brier_score_loss`), `calibration_curve`; tự viết hàm PSI và KS (khoảng 10 dòng mỗi hàm).

**Bước 3.8 — Xuất artifact** · 15 phút

- **Mục tiêu:** bàn giao bản đóng băng cho Phase 5\.  
- **Đầu vào:** mọi thứ đã qua 3.7. **Phụ thuộc:** 3.7.  
- **Đầu ra:** `artifacts/scorecard.json`, `policy.yaml` (đã chốt ${B}_{0}$), `user_scores.parquet`, `group_thresholds.parquet`, tag `huiscore-v1`. **Dùng bởi:** 5.5, 4.6 (Eligibility bản cuối).  
- **Kỹ thuật:** `make train` sinh lại toàn bộ từ dữ liệu thô; hash phiên bản lưu trong artifact.

---

### Phase 4 — Phân khúc và đề xuất dây hụi (Thuật toán B)

**02/12 14:00–20:00 và 03/12 06:30–10:00 · B (A phản biện ở 4.6)**

|  |  |
| :---- | :---- |
| **Mục tiêu** | Top-K dây hụi **trong tập đủ điều kiện**, phù hợp nhu cầu, đa dạng, có lý do; tốt hơn baseline trên dữ liệu lựa chọn ẩn |
| **Đầu vào** | `pref_features.parquet`, `group_features.parquet`, `interactions.parquet`, `choice_truth.json`, `eligibility()` (v0 rồi v1), `policy.yaml` |
| **Đầu ra** | Gói `huirec/` (`segment`, `recommend`), `segments.json` (tâm cụm, tên, trọng số), `rec_report.md`, unit test |
| **Phụ thuộc** | Phase 2 (2.5), Phase 3 (3.6 bản v0 cho 4.3; 3.8 cho 4.6) |
| **Được dùng bởi** | Phase 5 (5.5), Phase 6 (6.1) |

**Bước 4.1 — Ma trận đặc trưng phân khúc** · 30 phút

- **Mục tiêu:** chỉ mô tả **nhu cầu và hành vi**, không mô tả rủi ro, để phân khúc sở thích không trở thành phân khúc rủi ro trá hình.  
- **Đầu vào:** `pref_features.parquet`. **Phụ thuộc:** 2.5.  
- **Đầu ra:** ma trận ${X}_{seg}$ đã chuẩn hóa và scaler đã fit. **Dùng bởi:** 4.2.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Biến đổi log rồi `StandardScaler`**, vì K-Means dùng khoảng cách Euclid.  
  2. **`RobustScaler`** thay thế nếu còn ngoại lai sau winsorize.  
  3. **One-hot `goal`** nhân hệ số $1/\sqrt{\#\text{mức}}$ để biến phân loại không lấn át biến số.  
  4. **Không đưa ${S}_{u}$ vào** phân khúc.

**Bước 4.2 — K-Means: phân khúc khách hàng với 3 vai trò cụ thể** · 1 giờ

- **Mục tiêu:** 3–6 phân khúc **diễn giải được và ổn định**, dùng vào đúng 3 việc:  
  1. **Nhãn persona** trên app ("Bạn thuộc nhóm *Tích lũy an toàn*").  
  2. **Bộ trọng số mặc định $\mathbf w_s$** cho $R(u,g)$ theo phân khúc (ví dụ nhóm thận trọng có ${w}_{safe}$ cao hơn).  
  3. **Tiền nghiệm cho người mới** qua ${f}_{seg}$ (mức phổ biến của loại dây trong phân khúc).  
- **Đầu vào:** ${X}_{seg}$. **Phụ thuộc:** 4.1.  
- **Đầu ra:** `segments.json` (tâm cụm theo đơn vị gốc, tên, mô tả, $\mathbf w_s$), nhãn phân khúc từng người. **Dùng bởi:** 4.4.

$$
\min_{\{C_k\}}\sum_{k=1}^{K}\sum_{\mathbf x_i\in C_k}\lVert\mathbf x_i-\boldsymbol\mu_k\rVert^2,\qquad
s(i)=\frac{b(i)-a(i)}{\max\{a(i),b(i)\}}
$$

&nbsp;

- **Kỹ thuật, theo ưu tiên:**  
  1. **`KMeans(n_clusters=K, n_init=20, random_state=42)`** với $K\in\{3,\dots,6\}$.  
  2. **Chọn $K$** theo silhouette cộng elbow (inertia), **rồi chọn $K$ diễn giải được** trong số các giá trị gần tốt nhất.  
  3. **Ổn định:** Adjusted Rand Index giữa 10 lần bootstrap, cần ARI ≥ 0,8.  
  4. **Profiling:** trung vị từng đặc trưng theo cụm ở **đơn vị gốc**, đặt tên **sau** khi xem số liệu.  
  5. *(Chỉ để đối chiếu, không bắt buộc)* Agglomerative (Ward).

**Bước 4.3 — Sinh ứng viên và lọc cứng** · 45 phút · có thể bắt đầu với Eligibility giả

- **Mục tiêu:** tập ứng viên $\mathcal C_u$ mà **mọi phần tử đều tham gia được**, cộng một khu "gần đủ" tách riêng.  
- **Đầu vào:** dây hụi, `eligibility()`. **Phụ thuộc:** 2.5, 3.6 (v0; trước đó dùng hàm giả cùng chữ ký).  
- **Đầu ra:** `candidates(uid)` trả về `{eligible: [...], near_miss: [...]}`. Near-miss là dây trượt duy nhất luật `SCORE_BELOW` với khoảng thiếu ≤ 10 điểm, kèm ${T}_{g,k}$ ở kỳ muộn nhất có thể vào. **Dùng bởi:** 4.4.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Lọc theo thứ tự rẻ trước, đắt sau:** trạng thái dây → đã tham gia chưa → `max_contribution` → `eligibility()`.  
  2. **Vector hóa bằng pandas/numpy** trên ma trận người × dây (5.000 × 150 \= 750.000 cặp, dưới 1 giây).  
  3. **Trường hợp rỗng** trả về trạng thái rõ ràng, kèm near-miss và gợi ý tăng điểm từ `explain()`.

**Bước 4.4 — Hàm điểm phù hợp $R(u,g)$ và tinh chỉnh trọng số** · 1,5 giờ

- **Mục tiêu:** xếp hạng các ứng viên theo mức phù hợp, mỗi thành phần ${f}_{j}\in [0,1]$ giải thích được (công thức ở mục 1.4).  
- **Đầu vào:** $\mathcal C_u$, sở thích, phân khúc, ${S}_{u}$, ${T}_{g}$. **Phụ thuộc:** 4.2, 4.3.  
- **Đầu ra:** `score_fit(uid, gid)` trả về $R$ và từng ${f}_{j}$; trọng số $\mathbf w_s$ đã tinh chỉnh trong `segments.json`. **Dùng bởi:** 4.5.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Content-based với kernel Gaussian trong không gian log** cho mức góp và thời hạn.  
  2. **Tổng có trọng số của các thành phần đã chuẩn hóa về $[0,1]$**, trọng số mặc định theo phân khúc.  
  3. **Tinh chỉnh trọng số bằng grid search trên simplex** (bước 0,1) để tối đa NDCG@5 trên **tập valid** của lựa chọn mô phỏng. Tập test dành cho 4.6.  
  4. *(Chỉ khi vượt baseline rõ rệt)* ranker LR pointwise trên đặc trưng ${f}_{j}$ với nhãn join.  
  5. **Không dùng collaborative filtering:** dữ liệu tương tác mô phỏng thưa và người mới chiếm tỷ lệ lớn.

**Bước 4.5 — Đa dạng hóa và sinh lý do** · 45 phút

- **Mục tiêu:** Top-K không trùng lặp kiểu "5 dây 500k × 12 kỳ"; mỗi dây có 2 lý do bằng tiếng Việt.  
- **Đầu vào:** danh sách đã xếp theo $R$. **Phụ thuộc:** 4.4.  
- **Đầu ra:** `recommend(uid, k=5)` trả về `[{group_id, R, reasons[2], f_j}]` và `near_miss`. **Dùng bởi:** 4.6, 4.7.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **MMR** với $\lambda =0,7$; $\mathrm{sim}(g,g')=1$ nếu cùng bucket mức góp **và** cùng bucket thời hạn, $0,5$ nếu trùng một trong hai, ngược lại 0\.  
  2. **Lý do theo mẫu câu:** lấy 2 thành phần có ${w}_{j}{f}_{j}$ lớn nhất, ví dụ "Mức góp 500.000 đ sát mức bạn muốn", "Bạn dư 12 điểm so với yêu cầu".  
  3. **Assert trong code:** mọi `group_id` trả về đều có `eligibility(...).status == ELIGIBLE`.

**Bước 4.6 — Đánh giá đề xuất (làm một lần duy nhất; A phản biện)** · 1,5 giờ · 03/12 sáng

- **Mục tiêu:** chứng minh đề xuất tốt hơn các cách đơn giản và **không bao giờ vi phạm điều kiện**.  
- **Đầu vào:** người dùng test, `choice_truth.json`, `eligibility()` bản cuối (3.8). **Phụ thuộc:** 4.5, 3.8.  
- **Đầu ra:** `rec_report.md`, `tests/test_huirec.py`. **Dùng bởi:** 4.7, 6.1, 6.4.

$$
\mathrm{NDCG@K}=\frac{1}{\mathrm{IDCG@K}}\sum_{i=1}^{K}\frac{2^{rel_i}-1}{\log_2(i+1)},\qquad rel_i=\begin{cases}2 & \text{join}\\ 1 & \text{save}\\ 0 & \text{khác}\end{cases}
$$

&nbsp;

| Nhóm | Phép kiểm | So với |
| :---- | :---- | :---- |
| Chất lượng | NDCG@5, Precision@5, HitRate@5 | (1) ngẫu nhiên trong tập đủ điều kiện, (2) phổ biến nhất, (3) mức góp gần nhất |
| An toàn | Tỷ lệ vi phạm Eligibility trên **toàn bộ** 5.000 người | Phải bằng 0 |
| Bao phủ, đa dạng | Coverage (% dây từng được đề xuất), độ đa dạng trong danh sách | Trước và sau MMR |
| Người mới | NDCG@5 riêng nhóm không có tương tác | Baseline phổ biến nhất |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Đánh giá offline trên lựa chọn ẩn tách riêng** (test chưa dùng ở 4.4).  
  2. **So với baseline đơn giản trước tiên.** Nếu không thắng baseline thì quay lại 4.4, không thêm độ phức tạp.  
  3. **Ghi rõ giới hạn:** đây là đánh giá trên hành vi mô phỏng, không phải bằng chứng về sở thích thật.

**Bước 4.7 — Xuất artifact** · 15 phút

- **Đầu vào:** mọi thứ đã qua 4.6. **Phụ thuộc:** 4.6.  
- **Đầu ra:** `artifacts/segments.json`, `topk_cache.parquet` (Top-K tính sẵn cho 5.000 người), hàm `recommend()` chạy trực tiếp cho người dùng mới hoặc sau khi tham gia dây. Gắn tag `huirec-v1`. **Dùng bởi:** 5.5.

---

### Phase 5 — Ứng dụng, tích hợp và triển khai

**02/12 10:00–23:00 và 03/12 06:30–12:00 · C (A và B tham gia tích hợp 20:00–23:00)**

|  |  |
| :---- | :---- |
| **Mục tiêu** | App web đẹp, mobile-first, chạy thật trên link công khai, **không phụ thuộc máy local**, ổn định đến hết 11/12; thể hiện rõ giá trị của hai thuật toán |
| **Đầu vào** | `PRD.md`, hợp đồng API, fixtures, `policy.yaml`; artifact từ 3.8 và 4.7 |
| **Đầu ra** | Backend FastAPI và frontend Next.js đã deploy; 5 tài khoản demo; nút đặt lại demo; tài liệu API (OpenAPI) |
| **Phụ thuộc** | Phase 1 (1.1, 1.4, 1.5); Phase 3 và 4 chỉ cần từ bước 5.5 |
| **Được dùng bởi** | Phase 6 (6.2, 6.5, 6.6) |

**Kiến trúc chốt**

```mermaid
flowchart LR
  subgraph Vercel
    W[Next.js App Router<br/>Tailwind + shadcn/ui + Recharts]
  end
  subgraph Render_Railway_Fly[Render · Railway · Fly.io, gói không ngủ]
    API[FastAPI + Pydantic]
    HS[huiscore/]
    HR[huirec/]
    DB[(SQLite: memberships demo)]
    AR[(artifacts/: scorecard.json, policy.yaml,<br/>user_scores, group_thresholds, topk_cache)]
  end
  W -- HTTPS JSON --> API
  API --> HS --> AR
  API --> HR --> AR
  API --> DB
  UR[UptimeRobot ping /health 5 phút] --> API
```

&nbsp;

**Bước 5.1 — Khung repo và deploy thử ngay từ đầu** · 1 giờ · 02/12 10:00

- **Mục tiêu:** loại rủi ro triển khai **từ ngày đầu**, không để đến phút cuối.  
- **Đầu vào:** repo khung. **Phụ thuộc:** 1.5.  
- **Đầu ra:** `/health` trả về OK trên URL công khai; trang Next.js trống trên Vercel gọi được API (CORS đã mở). **Dùng bởi:** 5.2, 5.6.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Vercel** cho frontend (tự build từ GitHub).  
  2. **Render Starter, Railway hoặc Fly.io**, chọn gói **không tự ngủ**: gói miễn phí ngủ sau khi không có truy cập, giám khảo sẽ phải chờ 30–60 giây.  
  3. Biến môi trường `NEXT_PUBLIC_API_URL`; CORS chỉ cho domain Vercel.

**Bước 5.2 — Backend API trên fixtures** · 2 giờ

- **Mục tiêu:** API đúng hợp đồng, trả fixtures, xử lý lỗi chuẩn.  
- **Đầu vào:** `models.py`, hợp đồng API, fixtures. **Phụ thuộc:** 1.4, 5.1.  
- **Đầu ra:** đủ 12 endpoint ở 1.4; `POST /join` ghi vào SQLite; `POST /demo/reset` nạp lại dữ liệu gốc. **Dùng bởi:** 5.4, 5.5.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **FastAPI \+ Pydantic response\_model**: hợp đồng được kiểm tra ở mọi response.  
  2. **Nạp artifact một lần khi khởi động** (`lifespan` hoặc `functools.lru_cache`), trả từ bộ nhớ.  
  3. **Exception handler** trả lỗi theo một định dạng JSON thống nhất; log có `request_id`.  
  4. **`POST /join` kiểm tra Eligibility lại ở server** và chống gửi trùng (khóa duy nhất `user_id`, `group_id`).

**Bước 5.3 — Hệ thống giao diện** · 1,5 giờ · song song với 5.2

- **Mục tiêu:** giao diện thống nhất, đẹp mà không cần Figma.  
- **Đầu vào:** PRD, kịch bản demo. **Phụ thuộc:** 1.1.  
- **Đầu ra:** design tokens (màu, chữ, bo góc), khung mobile 390 px căn giữa trên desktop, các component: `ScoreGauge`, `GroupCard` (badge trạng thái, "còn thiếu X điểm"), `ThresholdExplainer`, `ReasonList`, `SlotPicker`, `EmptyState`, `ErrorState`, `Skeleton`. **Dùng bởi:** 5.4.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **shadcn/ui \+ Tailwind:** component đẹp sẵn, chỉnh token là đồng bộ toàn app.  
  2. **Recharts** cho đồng hồ điểm và biểu đồ ngưỡng theo kỳ nhận.  
  3. **Bảng màu gợi nhớ ví điện tử** (hồng đậm làm màu nhấn). Không dùng logo MoMo chính thức nếu chưa được phép.  
  4. **UX writing:** mọi con số đi kèm một câu tiếng Việt giải thích (ví dụ "Dây này cần 71 điểm vì người nhận sớm có thể còn nợ 22 triệu").

**Bước 5.4 — Dựng 7 màn hình trên fixtures** · 6 giờ · 02/12 14:00–20:00

- **Mục tiêu:** toàn bộ luồng demo bấm được trên dữ liệu giả trước G3.  
- **Đầu vào:** component từ 5.3, API fixtures từ 5.2. **Phụ thuộc:** 5.2, 5.3.  
- **Đầu ra:** các màn hình theo thứ tự ưu tiên. **Dùng bởi:** 5.5.

| \# | Màn hình | Thể hiện thuật toán | Mức |
| :---- | :---- | :---- | :---- |
| 1 | Chọn tài khoản demo (5 persona) | Tài khoản dùng thử cho giám khảo | Must |
| 2 | Hụi Score | Đồng hồ điểm, điểm từng đặc trưng, 3 lý do, gợi ý tăng điểm | Must |
| 3 | Dành cho bạn | Top-5 kèm 2 lý do; khu "gần đủ" có khóa | Must |
| 4 | Marketplace | Lọc theo mức góp và thời hạn; badge đủ, chưa đủ hoặc cần xem xét | Must |
| 5 | Chi tiết dây | $EAD$ → ${T}_{g}$ bằng một câu; biểu đồ ${T}_{g,k}$ theo kỳ; **thỏa thuận \+ ô "Tôi đồng ý"** rồi mới bật nút tham gia (P1); **cờ 100 triệu** (P2) | Must |
| 6 | Hụi của tôi | Dây đã tham gia, lịch góp và lịch nhận; **tab Sổ hụi** ghi góp, nhận, nộp thay (P1, P3) | Must |
| 7 | Tạo dây hụi | Thanh trượt $c,N,p$ → ${T}_{g}$ cập nhật ngay; cảnh báo vượt trần; **banner thông báo UBND khi bát ≥ 100 triệu** (P2) | Should |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Next.js App Router** \+ `fetch` có xử lý loading, error và empty cho **mọi** màn hình.  
  2. **SWR hoặc TanStack Query** để cache, thử lại và tránh nhấp nháy.  
  3. **Debounce 200 ms** cho thanh trượt ở màn 7\.

**Bước 5.5 — Tích hợp engine thật** · 3 giờ · 02/12 20:00–23:00 · cả nhóm

- **Mục tiêu:** thay fixtures bằng `huiscore` và `huirec`; luồng E2E chạy trên link thật (cổng G4).  
- **Đầu vào:** artifact v0 (G3), sau đó v1 (3.8, 4.7). **Phụ thuộc:** 5.4, 3.6 (v0) → 3.8, 4.5 (v0) → 4.7.  
- **Đầu ra:** API dùng engine thật; **contract test** và **parity test** đều đạt. **Dùng bởi:** 5.6.  
- **Kỹ thuật, theo ưu tiên:**  
  1. **Gọi hàm Python trực tiếp trong FastAPI** (một tiến trình, không tách microservice).  
  2. **Parity test:** 20 cặp (người, dây) cố định, output qua API phải trùng output gọi hàm trực tiếp.  
  3. **Contract test:** mọi response hợp lệ theo Pydantic; frontend không tự tính toán gì.

**Bước 5.6 — Triển khai bền vững và dữ liệu demo** · 2 giờ · 03/12 sáng

- **Mục tiêu:** giám khảo mở link lúc nào cũng chạy, kể cả khi một thành phần lỗi.  
- **Đầu vào:** app đã tích hợp. **Phụ thuộc:** 5.5.  
- **Đầu ra:** URL chính thức, 5 tài khoản demo phủ các kịch bản, cơ chế dự phòng. **Dùng bởi:** 6.2, 6.5, 6.6.

| Tài khoản demo | Kịch bản thể hiện |
| :---- | :---- |
| Lan · nhân viên văn phòng | Điểm cao, nhiều dây đủ điều kiện, Top-5 đa dạng |
| Minh · tiểu thương | Điểm sát ngưỡng: thấy "còn thiếu 4 điểm", được vào nếu chọn nhận muộn |
| Hà · mới dùng ví | Hồ sơ mỏng: REVIEW\_REQUIRED với dây lớn, vẫn có dây nhỏ |
| Tuấn · thu nhập thấp | Bị chặn bởi luật gánh nặng 30% dù điểm ổn |
| Chị Tư · chủ hụi | Tạo dây: kéo mức góp lên thì ${T}_{g}$ tăng, bị chặn khi vượt trần; dây 5 triệu × 20 người hiện cờ thông báo (P2); xem sổ hụi khi mô phỏng một thành viên vỡ hụi (P3) |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Instance không ngủ \+ UptimeRobot** ping `/health` mỗi 5 phút, cảnh báo qua email.  
  2. **Ảnh chụp dữ liệu dự phòng ở frontend** (JSON tĩnh của 5 persona): API lỗi thì hiện dữ liệu chụp sẵn kèm thông báo nhỏ, không bao giờ để màn hình trắng.  
  3. **Error boundary** của React cho từng màn hình.  
  4. **Nút "Đặt lại demo"** để mỗi giám khảo bắt đầu từ trạng thái sạch.

---

### Phase 6 — Kiểm định hệ thống, đóng băng và nộp bài

**03/12 10:00–21:00 · cả nhóm**

|  |  |
| :---- | :---- |
| **Mục tiêu** | Sản phẩm ổn định, bằng chứng thuyết phục, nộp đủ 4 phần đúng định dạng, khóa bản nộp |
| **Đầu vào** | App đã triển khai (5.6), `risk_report.md` (3.7), `rec_report.md` (4.6), `data_quality.md` (2.3), kịch bản demo (1.1) |
| **Đầu ra** | Slide PDF (≤ 10 trang, ≤ 10 MB), hướng dẫn PDF (1 trang A4, ≤ 1 MB), mã nguồn `.zip` (≤ 100 MB, có README), video MP4 (≤ 3 phút) trên Drive; bản nộp trên Form |
| **Phụ thuộc** | Phase 3 (3.7), Phase 4 (4.6), Phase 5 (5.6) |
| **Được dùng bởi** | Vòng chung kết (slide đã nộp được dùng lại, **không được sửa**) |

> Phase 6 **không kiểm định lại mô hình**. Việc đó đã làm một lần ở 3.7 và 4.6. Phase 6 chỉ **tổng hợp bằng chứng** và **kiểm thử toàn hệ thống**.

**Bước 6.1 — Tổng hợp bằng chứng** · A \+ B · 1 giờ · 03/12 10:00

- **Mục tiêu:** chọn 4 hình chứng minh mạnh nhất cho slide.  
- **Đầu vào:** `risk_report.md`, `rec_report.md`. **Phụ thuộc:** 3.7, 4.6.  
- **Đầu ra:** 4 hình. **Dùng bởi:** 6.4.  
  1. Bản đồ nhiệt ${T}_{g}$ theo $c\times N$.  
  2. Đường cong hiệu chỉnh xác suất của Hụi Score.  
  3. Tổn thất mỗi chỗ **có và không có** chính sách (3.5).  
  4. NDCG@5 so với 3 baseline, kèm "0 vi phạm điều kiện".  
- **Kỹ thuật:** matplotlib với style thống nhất, xuất PNG 2x; mỗi hình có tiêu đề là **kết luận** chứ không phải tên chủ đề.

**Bước 6.2 — Kiểm thử E2E trên link thật** · C \+ 1 người · 2 giờ · 03/12 12:00

- **Mục tiêu:** mọi kịch bản chính chạy đúng trên URL công khai, trình duyệt ẩn danh, desktop và điện thoại.  
- **Đầu vào:** app ở 5.6. **Phụ thuộc:** 5.6.  
- **Đầu ra:** `qa_report.md` (15 kịch bản đạt hoặc không đạt) và danh sách lỗi P0, P1. **Dùng bởi:** 6.3.

| \# | Kịch bản | Kết quả mong muốn |
| :---- | :---- | :---- |
| 1 | Người đủ điều kiện mở dây | Badge "Đủ điều kiện", nút tham gia bật |
| 2 | Thiếu điểm | Hiện "còn thiếu X điểm" và gợi ý; nút tắt |
| 3 | Thiếu điểm nhưng kỳ muộn đủ | Bộ chọn kỳ chỉ mở các kỳ $k$ có ${T}_{g,k}\leq {S}_{u}$ |
| 4 | Vượt trần gánh nặng 30% | Lý do AFFORDABILITY |
| 5 | Hồ sơ mỏng, dây lớn | REVIEW\_REQUIRED |
| 6 | Dây đã đầy hoặc đã đóng | Không cho tham gia |
| 7 | Gửi tham gia 2 lần | Lần 2 bị từ chối, không tạo bản ghi trùng |
| 8 | Không có dây đủ điều kiện | Trạng thái trống \+ khu "gần đủ" \+ gợi ý |
| 9 | Top-5 | Mọi dây đều ELIGIBLE, mỗi dây 2 lý do |
| 10 | Tạo dây vượt trần | Chặn niêm yết, gợi ý mức góp tối đa |
| 11 | API tắt | Hiện dữ liệu dự phòng, không trắng màn hình |
| 12 | Đặt lại demo | Về trạng thái gốc |
| 13 | Gọi tham gia khi chưa đồng ý thỏa thuận hoặc sai `agreement_version` (P1) | API từ chối, nút tham gia tắt |
| 14 | Dây có bát ≥ 100 triệu hoặc chủ hụi có 2 dây (P2) | Hiện banner nhắc thông báo UBND cấp xã, vẫn cho niêm yết |
| 15 | Mô phỏng vỡ hụi (P3, Should) | Sổ hụi có dòng "chủ hụi nộp thay"; thành viên chuyển `DEFAULTED`; số dư sổ cân bằng |

- **Kỹ thuật, theo ưu tiên:**  
  1. **Checklist thủ công** theo bảng trên, mỗi kịch bản một người làm, một người chứng kiến.  
  2. **Playwright** smoke test 3 luồng chính (nếu còn thời gian).  
  3. **Tải nhẹ:** `hey` hoặc `locust` 20 request/giây trong 1 phút, xác nhận p95 dưới 500 ms.

**Bước 6.3 — Đóng băng tính năng và sửa lỗi** · cả nhóm · G5 lúc 14:00

- **Mục tiêu:** chỉ sửa lỗi, không thêm tính năng.  
- **Đầu vào:** danh sách lỗi từ 6.2. **Phụ thuộc:** 6.2.  
- **Đầu ra:** bản ổn định, tag `rc-1`. **Dùng bởi:** 6.5, 6.6, 6.7.  
- **Kỹ thuật:** phân loại lỗi P0 (chặn demo), P1 (sai số liệu), P2 (thẩm mỹ); chỉ sửa P0, P1; chạy lại toàn bộ `pytest` và 15 kịch bản sau mỗi lần sửa (kiểm thử hồi quy).

**Bước 6.4 — Slide (≤ 10 trang, dùng lại cho chung kết)** · A \+ B · 03/12 10:00–16:00

- **Mục tiêu:** kể đủ câu chuyện vấn đề → giải pháp → bằng chứng → tác động trong 10 trang.  
- **Đầu vào:** PRD, 4 hình từ 6.1, ảnh chụp màn hình từ 5.4. **Phụ thuộc:** 6.1 (ảnh màn hình chụp lại sau 6.3).  
- **Đầu ra:** PDF dưới 10 MB. **Dùng bởi:** 6.8 và vòng chung kết.

| Trang | Nội dung |
| :---- | :---- |
| 1 | Vấn đề: vỡ hụi, giật hụi; ba bên đều thiếu công cụ |
| 2 | Giải pháp: MoMo Hụi Marketplace, chủ đề Chống lừa đảo \+ Trợ lý AI; MoMo là nền tảng, không làm chủ hụi, kèm luật chơi L1–L9 và P1–P4 (1.8) |
| 3 | Luồng sản phẩm (sơ đồ 1.5) |
| 4 | Thuật toán A1–A2: Hụi Score, scorecard có giải thích |
| 5 | Thuật toán A3: điểm tối thiểu từ tổn thất kỳ vọng, ngưỡng theo kỳ nhận |
| 6 | Thuật toán B: lọc cứng → xếp hạng → MMR |
| 7 | Bằng chứng: hiệu chỉnh, backtest tổn thất, NDCG so với baseline |
| 8 | Kiến trúc và độ tin cậy |
| 9 | Tác động và khả năng mở rộng sang dữ liệu thật |
| 10 | Giới hạn (dữ liệu mô phỏng, không phải điểm tín dụng chính thức) và hướng phát triển |

- **Kỹ thuật:** một ý chính mỗi trang, tiêu đề là câu kết luận, công thức tối đa 1 dòng mỗi trang.

**Bước 6.5 — Video demo (MP4, ≤ 3 phút)** · C quay, A lồng tiếng · 03/12 15:00–17:00

- **Mục tiêu:** quay **sản phẩm chạy thật** trên link công khai (yêu cầu của đề).  
- **Đầu vào:** bản `rc-1`, kịch bản demo. **Phụ thuộc:** 6.3.  
- **Đầu ra:** MP4 1080p, **2 phút 45 giây** (đệm 15 giây); tải lên Google Drive của đội, chia sẻ "Bất kỳ ai có đường liên kết – Người xem"; lấy **link đến tệp**, không lấy link thư mục. **Dùng bởi:** 6.8.  
- **Kỹ thuật, theo ưu tiên:**  
  1. OBS Studio (miễn phí) quay cửa sổ trình duyệt; ghi tiếng riêng rồi ghép.  
  2. Theo đúng kịch bản 1.1: Lan → Minh (thiếu điểm, chọn kỳ muộn) → Chị Tư (tạo dây) → Top-5.  
  3. Kiểm tra thời lượng bằng `ffprobe` trước khi tải lên.

**Bước 6.6 — Hướng dẫn sử dụng (1 trang A4, PDF ≤ 1 MB)** · B · 45 phút

- **Đầu vào:** URL, 5 tài khoản demo. **Phụ thuộc:** 5.6, 6.3.  
- **Đầu ra:** PDF gồm link và mã QR, cách chọn tài khoản demo (không cần mật khẩu), 3 luồng nên thử, liên hệ. **Dùng bởi:** 6.8.

**Bước 6.7 — README và mã nguồn `.zip` (≤ 100 MB)** · A · 1 giờ

- **Đầu vào:** repo ở tag `rc-1`. **Phụ thuộc:** 6.3.  
- **Đầu ra:** `README.md` có đủ các mục thể lệ yêu cầu (Điều 12, Điều 28\) và file zip. **Dùng bởi:** 6.8.  
  - Cách chạy (`make all`, `make serve`) và công nghệ sử dụng.  
  - Tài sản có sẵn, thư viện mã nguồn mở và giấy phép (FastAPI MIT, scikit-learn BSD-3, optbinning Apache-2.0, Next.js MIT, shadcn/ui MIT…).  
  - **Công cụ AI đã dùng** (liệt kê trung thực).  
  - **Khai báo dữ liệu:** toàn bộ là dữ liệu mô phỏng do nhóm sinh, không chứa dữ liệu cá nhân thật.  
  - **Luật chơi và căn cứ tham khảo:** tóm tắt L1–L9, P1–P4 và dẫn Nghị định 19/2019/NĐ-CP, ghi rõ không phải tư vấn pháp lý.  
- **Kỹ thuật:** `git archive` để loại `node_modules`, `.venv`, `.env`; kiểm tra kích thước trước khi nộp.

**Bước 6.8 — Nộp và khóa bản nộp** · Trưởng nhóm · 18:00 và trước 21:00

- **Mục tiêu:** một bài nộp hợp lệ, đủ 4 phần; sản phẩm giữ nguyên đến hết 11/12.  
- **Đầu vào:** 4 sản phẩm. **Phụ thuộc:** 6.4, 6.5, 6.6, 6.7.  
- **Đầu ra:** xác nhận nộp trên Form; tag `v1.0-submission`. Bài được chấm là **lần nộp cuối cùng trước hạn**, và mỗi lần nộp phải đủ 4 phần.  
- **Kỹ thuật:**  
  1. Nộp bằng đúng tài khoản Google của Trưởng nhóm, mã đội **TD26-CR39PQ**.  
  2. Ngay sau khi nộp: **tắt auto-deploy** trên Vercel và host backend, khóa nhánh `main`, gia hạn gói máy chủ đến sau 11/12, bật cảnh báo UptimeRobot.  
  3. Từ 04/12 đến 11/12: mỗi ngày mở link kiểm tra **nhưng không sửa gì**.

---

## Phần 3 — Nguyên tắc không đánh đổi và checklist nộp bài

### 3.1 Nguyên tắc

1. **Eligibility trước, Recommendation sau.** Có assert trong code và test trên toàn bộ người dùng.  
2. **Một nguồn sự thật.** Mọi số chính sách nằm trong `policy.yaml`, mọi điểm tính từ `scorecard.json`; frontend không tự tính.  
3. **Hụi Score không phải điểm tín dụng chính thức.** Không dùng tuổi, giới tính, vùng miền.  
4. **Dữ liệu mô phỏng phải nói rõ** trong README và slide; không tuyên bố hiệu quả trên người dùng thật.  
5. **Mỗi phép kiểm định làm một lần**, ở phase của nó, và **người khác phản biện** (B soát Phase 3, A soát Phase 4).  
6. **Baseline trước, phức tạp sau.** Chỉ nâng cấp khi thắng baseline trên tập valid.  
7. **Không thêm tính năng sau 14:00 ngày 03/12. Không sửa link sau khi nộp.**  
8. **MoMo không làm chủ hụi, không giữ tiền hụi, không nộp thay.** Mọi màn hình và slide phải nhất quán với vai trò nền tảng ở 1.8.

### 3.2 Checklist nộp bài

- [ ] Link sản phẩm mở được trong trình duyệt ẩn danh, trên cả desktop và điện thoại  
- [ ] 5 tài khoản demo chạy đúng kịch bản; nút đặt lại demo hoạt động  
- [ ] Hướng dẫn sử dụng: PDF, 1 trang A4, dưới 1 MB, có link và tài khoản dùng thử  
- [ ] Slide: PDF, tối đa 10 trang, dưới 10 MB, nêu rõ vấn đề và giải pháp  
- [ ] Mã nguồn: 1 file `.zip` dưới 100 MB, có README khai báo cách chạy, công nghệ, tài sản có sẵn, thư viện mã nguồn mở, công cụ AI, nguồn dữ liệu  
- [ ] Video: MP4, tối đa 3 phút, quay sản phẩm thật, Drive chia sẻ "Bất kỳ ai có đường liên kết – Người xem", link đến **tệp**  
- [ ] Nộp bằng tài khoản Google của Trưởng nhóm, mã đội TD26-CR39PQ, đủ 4 phần  
- [ ] Đã tắt auto-deploy, gắn tag `v1.0-submission`, gia hạn máy chủ đến sau 11/12  
- [ ] Theo dõi email (cả thư mục Spam) và website; kết quả vào chung kết công bố ngày 08/12