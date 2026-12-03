# PRD — MoMo Hụi Marketplace (Đội 23KDL · TD26-CR39PQ)

| | |
|---|---|
| **Phiên bản** | 1.2 · 03/12/2026 · Bước 1.1 (Phase 1) |
| **Bản gốc** | `AB_WORK/PRD.md` (đội giao thức A+B). `Hui-Marketplace/PRD.md` là bản của C, không sửa |
| **Căn cứ** | `ROADMAP/LO_TRINH_MoMo_Hui_v2.md` (Phần 1, Bước 1.1), `MATH MODELING/MoMo_Hui_Mathematical_Model_PATCHED.md`, `PROJECT_LEDGER.md` (D-02, D-03, D-06) và quyết định kỹ thuật của Trưởng nhóm ngày 03/12 (đề xuất mã D-10, xem `PHASE_LOGS/PHASE_1/PHASE_1_LOG.md`) |
| **Kế thừa** | PRD v1.0 của C (persona, số liệu fixtures, kịch bản gốc). Bản 1.1 bổ sung luồng `/check`, thứ tự Eligibility mới, bảng truy vết đầy đủ. Bản 1.2: khóa "hụi có lãi" ở `/check` (QĐ-L2-7), hiển thị điểm thành phần bằng phần dư lớn nhất (QĐ-L2-5), `MAX_GROUPS` chỉ kiểm bằng pytest (QĐ-L2-6) |
| **Một nguồn sự thật** | Mọi con số chính sách nằm trong `policy.yaml`. PRD chỉ dẫn lại để minh họa; khi lệch, `policy.yaml` thắng |
| **Chủ đề dự thi** | **Chống lừa đảo** (vỡ hụi, giật hụi) kết hợp **Trợ lý AI tài chính** |

---

## 1. Câu vấn đề

> **Người chơi hụi** cần biết **dây hụi nào an toàn và hợp túi tiền** trước khi góp tiền, vì người nhận bát sớm thực chất đang vay của người nhận muộn: người nhận ở kỳ $k$ còn nợ dây $(N-k)\cdot c$ đồng. **Hiện tại** họ chọn dây theo quen biết và lời hứa của chủ hụi, không có thông tin về khả năng trả của các thành viên, **dẫn tới** vỡ hụi và "ôm hụi bỏ trốn" chỉ bị phát hiện khi đã mất tiền.

**Giải pháp một câu.** MoMo Hụi Marketplace là **nền tảng** kết nối dây hụi cộng đồng, nơi AI **(A)** chấm Hụi Score và tự đặt **điểm tối thiểu** cho từng dây và từng kỳ nhận theo ngân sách tổn thất kỳ vọng $PD\times EAD\times LGD\le B_0$, rồi **(B)** chỉ đề xuất những dây người dùng **đã đủ điều kiện** và hợp nhu cầu. Người chưa dùng app vẫn tự kiểm tra được dây hụi ngoài đời của mình ở trang công khai **"Kiểm tra dây hụi của bạn"**.

---

## 2. Persona và tài khoản demo

**Ba persona cốt lõi**

| Persona | Cần gì | Nỗi đau | Sản phẩm trả lời bằng |
|---|---|---|---|
| **Người góp hụi** | Dây an toàn, hợp túi tiền, đúng thời hạn mục tiêu | Không biết thành viên khác có trả nổi không | Nhãn đủ/chưa đủ điều kiện, "còn thiếu X điểm", Top-5 kèm lý do, chọn kỳ nhận muộn |
| **Chủ hụi** | Lập dây nhận được người đáng tin | Không biết đặt điều kiện vào dây ra sao | Điểm tối thiểu tự tính theo quy mô dây, chặn niêm yết khi quá rủi ro, gợi ý mức góp tối đa |
| **Người mới chưa có lịch sử** | Được tham gia mà không bị loại oan | Hồ sơ mỏng bị xem như rủi ro cao | Làm trơn Beta, trạng thái `REVIEW_REQUIRED` thay vì từ chối, vẫn vào được dây nhỏ |

**Năm tài khoản demo** (số liệu khớp `api/fixtures/users_scores.json` và `api/fixtures/groups.json`; đã kiểm lại bằng công thức Mô hình toán ngày 03/12)

| ID | Tài khoản | Điểm | Kịch bản thể hiện | Kết quả mong đợi (theo `policy.yaml`) |
|---|---|---|---|---|
| 1 | **Lan** · nhân viên văn phòng | 82 | Điểm cao, Top-5 đa dạng | Đủ điều kiện với hầu hết dây; đang ở dây 107 |
| 2 | **Minh** · tiểu thương | 67 | Sát ngưỡng, chọn kỳ muộn | Dây 104 ($T_g=71$): `SCORE_BELOW`, `gap = 4`; kỳ 4 ($T_{g,4}=66$) → `ELIGIBLE` |
| 3 | **Hà** · mới dùng ví | 62 | Hồ sơ mỏng | Dây 103 ($T=61$): qua luật điểm, rồi `REVIEW_REQUIRED · THIN_FILE`. Dây 104 ($T=71$): `SCORE_BELOW`, `gap = 9` (luật điểm xét **trước** hồ sơ mỏng). Dây 102 ($T=50$): `ELIGIBLE` |
| 4 | **Tuấn** · thu nhập thấp | 74 | Chặn bởi gánh nặng | Dây 500k: $(1{,}8\text{tr}+0{,}5\text{tr})/7\text{tr}=32{,}9\%>30\%$ → `AFFORDABILITY` dù điểm đủ |
| 5 | **Chị Tư** · chủ hụi | 91 | Tạo dây, P2, P3 | 2tr × 24 kỳ: $T^{raw}=91{,}9>90$ → chặn niêm yết, gợi ý $c^{max}=1.755.451$ đ. 5tr × 20 kỳ × 0,5 tháng: $T^{raw}=89{,}77$, $T=90$, niêm yết được, bát 100 triệu → banner P2. Dây 107: mô phỏng vỡ hụi (P3) |

> Điểm và dữ liệu persona là **mô phỏng**, chỉ để trình diễn. Hụi Score không phải điểm tín dụng chính thức.

---

## 3. Vai trò các bên

MoMo là **nền tảng** (sàn kết nối, trợ lý, trọng tài rủi ro): **không làm chủ hụi, không thu giữ tiền hụi, không nộp thay, không bồi hoàn** (sổ D-02; NĐ 19/2019/NĐ-CP, Điều 3, 6, 18). Đây là cách nhóm đọc Nghị định để thiết kế sản phẩm, **không phải tư vấn pháp lý**.

| Bên | Là ai | Được làm | Phải làm |
|---|---|---|---|
| **MoMo (nền tảng)** | Doanh nghiệp vận hành app | Niêm yết dây; chấm Hụi Score; tính điểm tối thiểu; cho hoặc chặn tham gia; đề xuất; sinh thỏa thuận và sổ hụi điện tử; kiểm tra dây ngoài đời (`/check`) | Minh bạch điểm, ngưỡng, lý do. **Không** thu giữ tiền, **không** làm chủ hụi, **không** nộp thay, **không** lưu dữ liệu nhập ở `/check` |
| **Chủ hụi** | Cá nhân từ 18 tuổi, đủ năng lực hành vi dân sự, $S_{o_g}\ge T_{g,1}=T_g$ | Tạo dây; thu phần hụi; giao bát; đòi lại phần đã nộp thay | Nộp thay thành viên không góp (mặc định, Điều 18); giữ sổ hụi; thông báo UBND cấp xã khi chạm ngưỡng P2 (Điều 14) |
| **Thành viên** | Cá nhân từ 18 tuổi, qua bộ luật Eligibility (mục 4.2) | Nhận bát đúng kỳ; xem sổ hụi | Góp đúng hạn; **tiếp tục góp đến kỳ cuối** kể cả sau khi đã nhận |

---

## 4. Luật vận hành L1–L9 và bộ luật Eligibility

### 4.1 L1–L9

| Mã | Luật | Giá trị trong MVP | Tham số `policy.yaml` | Căn cứ |
|---|---|---|---|---|
| **L1** | Loại hụi | Hụi không lãi, không hoa hồng | `rules.hui_type` | NĐ 19/2019, Điều 4 |
| **L2** | Cấu trúc dây | $N$ phần = $N$ kỳ; 1 phần/người; bát $N\cdot c$; $p\in\{0{,}5;\ 1\}$ tháng | `rules.shares_per_member`, `rules.allowed_period_m` | Điều 4; "1 phần/người" là đơn giản hóa của dự án |
| **L3** | Cân bằng tiền | Ai cũng góp $N\cdot c$ và nhận $N\cdot c$; người nhận kỳ $k$ còn nợ $(N-k)c$ = $EAD_{g,k}$ | — (hệ quả toán học) | Cơ sở của $EAD$ |
| **L4** | Chủ hụi | Nhận kỳ 1; cần $S_{o_g}\ge T_{g,1}$; không tự tham gia dây của mình | `rules.organizer_slot` | Điều 6; ngưỡng là luật của dự án |
| **L5** | Thứ tự nhận | Must: theo thứ tự tham gia. Should: chọn kỳ còn trống với $S_u\ge T_{g,k}$ | `rules.slot_order` | Điều 19 |
| **L6** | Điều kiện tham gia | Bộ luật mục 4.2 (7 mã lý do, thứ tự cố định) | khối `eligibility` | Luật của dự án |
| **L7** | Điểm tối thiểu, niêm yết | $T_{g,k}$ theo Mô hình toán §4.5–4.6; **chặn niêm yết khi $T^{raw}_{g,1}>T_{max}$** (kiểm trên giá trị chưa làm tròn); gợi ý $c^{max}$ | khối `threshold` | Luật của dự án |
| **L8** | Định nghĩa vỡ hụi | 2 kỳ liên tiếp không góp, hoặc trễ quá 60 ngày | khối `label` | Luật của dự án (nhãn Phase 2, mô phỏng P3) |
| **L9** | Tiền | MVP chỉ mô phỏng, không có giao dịch thật | — | Phạm vi MVP |

**Quy ước tính ngưỡng** (Trưởng nhóm chốt 03/12):
- `threshold_raw(c, N, p, slot=1)` trả $T^{raw}_{g,k}$ liên tục. Chỉ dùng cho `can_list` ($T^{raw}_{g,1}\le T_{max}$), trường `t_raw` và đối chiếu số thập phân.
- `threshold(c, N, p, slot=1)` trả số nguyên `clip(round_half_up(t_raw), T_min, T_max)`. Dùng cho Eligibility, `gap`, `T_by_slot`, $f_{safe}$ và giao diện.
- Kỳ cuối $k=N$ ($EAD=0$): $PD^{max}=PD_{cap}$ rồi quy đổi hazard như mọi kỳ khác, **không trả thẳng $T_{min}$**. Ví dụ bắt buộc: 1 triệu × 24 kỳ, $p=1$, kỳ 24 → **40**.
- Làm tròn **nửa lên** (*half-up*) cho Score, ngưỡng và gap (QĐ-3), ghi trong `policy.yaml › rounding`.
- Điểm từng đặc trưng hiển thị trên giao diện là số nguyên phân bổ bằng **phương pháp phần dư lớn nhất**, nên tổng các số hiển thị luôn bằng Score (QĐ-L2-5). Backend trả sẵn `points_display`; giao diện không tự làm tròn.
- `max_contribution(S, N, p, slot=1)` trả số nguyên VNĐ bằng `floor`, có đủ điều kiện biên. **Chỉ dùng để gợi ý** ở `/threshold/preview` và `/check`; **không dùng làm bộ lọc cứng** trong `huirec`.

### 4.2 Bộ luật Eligibility (L6) — 7 mã lý do, thứ tự cố định

Kiểm tra theo thứ tự, **dừng ở luật đầu tiên không đạt**. Chặn cứng trước, xem xét mềm sau. $T_{eff}=$ `threshold(c, N, p, slot=k)`; khi chưa chọn kỳ thì $k=1$, tức $T_{eff}=T_g$.

| # | Mã | Điều kiện không đạt | Trạng thái | HTTP ở `POST /join` |
|---|---|---|---|---|
| 1 | `CLOSED` | Dây không ở trạng thái mở | `NOT_ELIGIBLE` | 422 |
| 2 | `ALREADY_JOINED` | Người dùng đã là thành viên (kể cả chủ hụi với dây của mình) | `NOT_ELIGIBLE` | **409** |
| 3 | `FULL` | Dây đầy, hoặc kỳ `slot` đã có người chọn | `NOT_ELIGIBLE` | 422 |
| 4 | `MAX_GROUPS` | `active_groups ≥ 3` | `NOT_ELIGIBLE` | 422 |
| 5 | `AFFORDABILITY` | Thiếu `inflow_month_avg` hoặc ≤ 0, hoặc $\dfrac{\text{nghĩa vụ/tháng}+\sum\text{góp hụi/tháng}+c_g/p_g}{\text{dòng tiền vào/tháng}}>0{,}30$ | `NOT_ELIGIBLE` | 422 |
| 6 | `SCORE_BELOW` | $S_u<T_{eff}$; trả kèm `gap` $=T_{eff}-S_u$ và `eligible_late_slots` (các kỳ còn trống có $T_{g,k}\le S_u$) | `NOT_ELIGIBLE` | 422 |
| 7 | `THIN_FILE` | Hồ sơ mỏng **và** $T_{eff}>50$. Hồ sơ mỏng: `tenure_months < 3` **hoặc** `n_payment_periods < 3`; khi `n_payment_periods` không có (luồng tự khai `/check`) chỉ xét `tenure_months < 3` | `REVIEW_REQUIRED` | 422 |
| — | — | Qua cả 7 luật | `ELIGIBLE` | 201 |

- Biên: $S=T_{eff}$ → đạt; $S=T_{eff}-1$ → `SCORE_BELOW`. Gánh nặng đúng 30% → đạt.
- **Near-miss:** dây chỉ trượt `SCORE_BELOW` với `gap ≤ 10` hiện ở khu "gần đủ" có khóa, kèm $T_{g,k}$ ở kỳ muộn nhất còn trống mà người dùng vào được. Near-miss **không** nằm trong Top-K.
- **Bất biến số 1:** Eligibility luôn chạy trước Recommendation. Mọi dây trong Top-K có `status == ELIGIBLE`.

---

## 5. Bốn luật bổ sung P1–P4

| Mã | Luật | Cách sản phẩm thực hiện | Mức | Căn cứ |
|---|---|---|---|---|
| **P1** | Thỏa thuận văn bản + sổ hụi điện tử | Thỏa thuận sinh tự động từ dữ liệu dây (chủ hụi, số người, phần hụi, kỳ mở, thứ tự nhận, trách nhiệm nộp thay, điều khoản rút và chấm dứt). Phải tick "Tôi đồng ý" mới bật nút tham gia; `POST /join` bắt buộc `agreement_version` khớp bản hiện hành (`policy.yaml`). Sổ hụi ghi từng kỳ: góp, nhận, nộp thay | **Must** | Điều 7, Điều 12 |
| **P2** | Cờ thông báo chính quyền | Bát $N\cdot c\ge 100.000.000$ đ **hoặc** chủ hụi tổ chức ≥ 2 dây → banner nhắc chủ hụi thông báo bằng văn bản cho UBND cấp xã. **Không chặn** niêm yết | **Must** (banner); Could (mẫu văn bản) | Điều 14 |
| **P3** | Xử lý vỡ hụi | Chủ hụi nộp thay rồi đòi lại; sổ hụi ghi dòng "Chủ hụi nộp thay"; thành viên chuyển `DEFAULTED`. **MoMo không bồi hoàn** | **Should** | Điều 18 |
| **P4** | Rút khỏi dây | Thỏa thuận ghi rõ: đã nhận bát thì phải góp nốt; chưa nhận thì rút theo thỏa thuận. **Chỉ hiển thị điều khoản, không có nút rút** | **Won't** (chỉ điều khoản) | Điều khoản rút khỏi dây họ, NĐ 19/2019 |

---

## 6. Luồng "Kiểm tra dây hụi của bạn" (`/check`, sổ D-06, mức **Must**)

**Mục đích.** Bất kỳ ai, **không cần tài khoản**, kiểm tra dây hụi ngoài đời mình đang chơi hoặc định chơi và nhận lời khuyên ngay. Đây là phần "dùng được ngay hôm nay" của sản phẩm, gắn trực tiếp với chủ đề Chống lừa đảo.

| | Nội dung |
|---|---|
| **Đầu vào: về dây** | $c$ (VNĐ/kỳ), $N$, $p$ (tháng), kỳ nhận $k$ hoặc "chưa biết"; **loại hụi: chỉ hụi không lãi** (lựa chọn "có lãi" hiển thị nhưng bị khóa, kèm dòng "Hiện chỉ phân tích hụi không lãi"; gửi lên vẫn bị API trả 422); chủ hụi có hứa trả lãi hoặc thưởng không, mức %/năm (chỉ dùng cho cờ đỏ 1); có văn bản thỏa thuận không; có được xem sổ hụi không; số dây chủ hụi đang tổ chức |
| **Đầu vào: tự khai** | Thu nhập/tháng; nghĩa vụ trả nợ/tháng; tổng góp các dây khác/tháng; số lần trễ hoặc không trả hóa đơn (12 tháng); số khoản vay trong 12 tháng; mức ổn định thu nhập (ổn định / khá / dao động); số tháng dùng ví |
| **Đầu ra 1 — Mức an toàn của dây** | $EAD$, $T_g$, `t_raw`, đường $T_{g,k}$ theo kỳ, `can_list`; một câu giải thích ("Dây này cần 71 điểm vì người nhận sớm có thể còn nợ 22 triệu") |
| **Đầu ra 2 — Điểm tham khảo của bạn** | `score_from_self_report()` (ánh xạ sang đúng đặc trưng scorecard, PX-01 §7.4), nhãn **"tham khảo, dữ liệu tự khai"**; `gap` so với $T_{g,k}$ của kỳ đã chọn (hoặc $k=1$ nếu "chưa biết"); tỷ lệ gánh nặng $(\text{nợ}+\text{góp hụi khác}+c/p)/\text{thu nhập}$ so với trần 30%; gợi ý $c^{max}$ cho điểm tham khảo |
| **Đầu ra 3 — 6 cờ đỏ** | (1) Lãi hứa > 20%/năm (Điều 21); (2) không có văn bản thỏa thuận (Điều 7); (3) không được xem sổ hụi (Điều 12); (4) bát ≥ 100 triệu hoặc chủ hụi có ≥ 2 dây: nhắc hỏi chủ hụi đã thông báo UBND cấp xã chưa (Điều 14); (5) dây vượt trần $T^{raw}_{g,1}>T_{max}$ (luật dự án); (6) kỳ nhận đã chọn đòi điểm cao hơn điểm tham khảo (luật dự án) |
| **Đầu ra 4 — Lựa chọn an toàn hơn** | 3 dây trên Marketplace hợp hồ sơ tự khai: `recommend_for_profile(profile, k=3)`. Hồ sơ mỏng (dưới 3 tháng dùng ví) chỉ nhận dây có $T_g\le 50$. Vẫn tuân bất biến Eligibility trước |
| **Quyền riêng tư** | Không lưu, không ghi log nội dung form; xử lý trong bộ nhớ, trả kết quả rồi bỏ. Tải lại trang thì dữ liệu nhập biến mất. Ghi rõ ngay trên trang và trong README |
| **Giới hạn phải hiển thị** | Không phải tư vấn pháp lý hay tài chính; điểm không phải điểm tín dụng chính thức. Chỉ phân tích **hụi không lãi** (L1). Loại hụi được hỗ trợ đọc từ `policy.yaml › check.supported_hui_types`; thêm hụi có lãi sau này chỉ cần mở rộng danh sách này và bổ sung công thức $EAD$ riêng, không đổi hợp đồng |
| **Endpoint** | `POST /check`, request = `models.CheckRequest` → `{T, t_raw, T_by_slot, ead, can_list, self_score, gap, burden_ratio, c_max, flags[], safer_groups[], disclaimer}`. **Repo của C chưa có endpoint này** (xem `PHASE_LOGS/PHASE_1/HANDOVER_AB_TO_C.md`) |

---

## 7. MoSCoW, kịch bản demo và bảng truy vết

### 7.1 MoSCoW

| Mức | Hạng mục |
|---|---|
| **Must** | Trang công khai `/check` (D-06); chọn tài khoản demo (không mật khẩu); Hụi Score có giải thích; Marketplace có nhãn đủ/chưa đủ/cần xem xét và "còn thiếu X điểm"; chi tiết dây giải thích $T_g$ và đường $T_{g,k}$; "Dành cho bạn" Top-5 kèm 2 lý do; tham gia sau khi đồng ý thỏa thuận (P1); sổ hụi điện tử (P1); banner P2; đủ 13 endpoint |
| **Should** | Tạo dây với thanh trượt $c, N, p$; chọn kỳ nhận theo $T_{g,k}$; gợi ý "làm gì để tăng điểm"; mô phỏng vỡ hụi (P3) |
| **Could** | Trợ lý chat LLM giải thích kết quả (luôn có câu mẫu dự phòng); sinh mẫu văn bản thông báo UBND (P2) |
| **Won't** | Tiền thật; eKYC thật; cổng thanh toán; hụi có lãi/đấu giá trên Marketplace; nút rút khỏi dây (P4); đăng nhập thật; lưu dữ liệu `/check`; dùng tuổi, giới tính, vùng miền làm biến rủi ro |

### 7.2 Kịch bản demo 3 phút (Demo-first, 10 bước)

| # | Thời điểm | Cảnh | Thể hiện |
|---|---|---|---|
| 1 | 0:00–0:25 | Mở link công khai **`/check`**, không đăng nhập. Nhập dây 2 triệu × 12 kỳ, kỳ 1, lãi hứa 30%/năm, không có văn bản thỏa thuận | $T_g=71$, đường $T_{g,k}$ (71 → 35), điểm tham khảo gắn nhãn "tự khai", cờ đỏ lãi > 20% và thiếu văn bản, 3 dây an toàn hơn (D-06, E2E #16) |
| 2 | 0:25–0:40 | Chọn tài khoản **Lan** → Hụi Score | 82 điểm, điểm từng đặc trưng, 3 lý do (A1–A2) |
| 3 | 0:40–0:55 | "Dành cho bạn" | Top-5 đều đủ điều kiện, mỗi dây 2 lý do (B, bất biến) |
| 4 | 0:55–1:10 | Đổi sang **Minh** → Marketplace | Dây 104 gắn "còn thiếu 4 điểm" |
| 5 | 1:10–1:40 | Mở dây 104 → chọn kỳ 4 ($T_{g,4}=66$) → đọc thỏa thuận, tick "Tôi đồng ý" → tham gia | Ngưỡng theo kỳ nhận (A3, L5); thỏa thuận và `agreement_version` (P1) |
| 6 | 1:40–1:55 | Đổi sang **Hà** | Dây 103: "Cần xem xét bổ sung" (`THIN_FILE`); dây 104: thiếu 9 điểm (`SCORE_BELOW` xét trước); dây 102 tham gia được |
| 7 | 1:55–2:05 | Đổi sang **Tuấn** | Dây 500k bị chặn: gánh nặng 32,9% > 30% (`AFFORDABILITY`) |
| 8 | 2:05–2:20 | Đổi sang **Chị Tư** → Tạo dây 2 triệu × 24 kỳ | $T^{raw}=91{,}9>90$ → không cho niêm yết, gợi ý mức góp tối đa 1.755.451 đ (L7) |
| 9 | 2:20–2:35 | Đặt 5 triệu × 20 kỳ × nửa tháng | $T=90$, niêm yết được, banner nhắc thông báo UBND cấp xã vì bát 100 triệu (P2) |
| 10 | 2:35–2:50 | Hụi của tôi › dây 107 › "Mô phỏng vỡ hụi" | Chủ hụi nộp thay, sổ hụi vẫn cân bằng, MoMo không bồi hoàn (P3) |

### 7.3 Bảng truy vết Luật → Màn hình → Endpoint → Kiểm thử

Màn hình và route theo `PX-02` §6.2. Số kịch bản E2E theo Lộ trình §6.2 (16 kịch bản). Tên test pytest lấy từ `tests/test_api_contract.py` của repo; "**cần bổ sung**" nghĩa là chưa có test tương ứng.

| Luật | Màn hình (route) | Endpoint | E2E | pytest |
|---|---|---|---|---|
| L1 Loại hụi | Chi tiết dây › thỏa thuận (`/groups/[id]`) | `GET /groups/{id}/agreement` | 13 | `test_agreement_has_p1_p3_p4_terms` |
| L2 Cấu trúc dây | Tạo dây (`/create`) | `POST /threshold/preview` (từ chối $p\notin\{0{,}5;1\}$) | 10 | `test_threshold_preview_l7_l4_and_p2` |
| L3 Cân bằng tiền | Hụi của tôi › Sổ hụi (`/my`) | `GET /groups/{id}/ledger` | 15 | `test_ledger_seed_balanced_and_full_pot` |
| L4 Chủ hụi | Tạo dây, Chi tiết dây | `POST /threshold/preview`, `GET /eligibility` | 10 | `test_organizer_cannot_join_own_group` |
| L5 Thứ tự nhận | Chi tiết dây › `SlotPicker` | `GET /groups/{id}` (`T_by_slot`), `POST /groups/{id}/join` (`slot_k`) | 3 | `test_minh_near_miss_and_late_slot_unlock` |
| L6 · `CLOSED`, `FULL` | Marketplace, Chi tiết dây | `GET /groups`, `GET /eligibility` | 6 | `test_closed_first`, `test_full_when_slot_taken` (AB); lớp API: **cần bổ sung** (C) |
| L6 · `ALREADY_JOINED` | Chi tiết dây | `POST /groups/{id}/join` → 409 | 7 | `test_join_requires_agreement_and_prevents_duplicate` |
| L6 · `MAX_GROUPS` | Marketplace | `GET /eligibility` | — (QĐ-L2-6: chỉ kiểm bằng pytest) | `test_max_three_active_groups` (C), `test_max_groups_before_affordability` (AB) |
| L6 · `AFFORDABILITY` | Marketplace, Chi tiết dây | `GET /eligibility` | 4 | `test_ha_thin_file_and_tuan_affordability`, `test_affordability_counts_groups_joined_in_app` |
| L6 · `SCORE_BELOW` + near-miss | Marketplace, Dành cho bạn (`/for-you`) | `GET /groups`, `GET /users/{id}/recommendations` | 2, 3, 8 | `test_minh_near_miss_and_late_slot_unlock` |
| L6 · `THIN_FILE` | Marketplace, Chi tiết dây | `GET /eligibility` | 5 | `test_ha_103_review`, `test_ha_104_score_below_before_thin_file` (AB); lớp API: C cập nhật `test_ha_thin_file_and_tuan_affordability` |
| L7 Niêm yết, $c^{max}$ | Tạo dây | `POST /threshold/preview` (`can_list`, `c_max`) | 10 | `test_threshold_table_4_7`, `test_last_slot_branch_d10`, `test_cmax_four_boundaries`, `test_cmax_roundtrip_all` (AB); `test_threshold_preview_l7_l4_and_p2` (C) |
| L8 Vỡ hụi | — (nhãn dữ liệu Phase 2; mô phỏng P3) | `POST /demo/simulate-default` | 15 | **cần bổ sung** (kiểm nhãn ở `data_quality`, Phase 2) |
| L9 Tiền mô phỏng | Mọi màn (`DisclaimerBar`) | — | 11, 12 | — (kiểm bằng đọc mã: không có giao dịch thật) |
| P1 Thỏa thuận + sổ hụi | Chi tiết dây (`AgreementDialog`), Hụi của tôi | `GET /groups/{id}/agreement`, `POST /groups/{id}/join`, `GET /groups/{id}/ledger` | 13 | `test_join_requires_agreement_and_prevents_duplicate` |
| P2 Cờ UBND | Chi tiết dây, Tạo dây, `/check` | `notify_required` trong `GET /groups`, `GET /groups/{id}`, `POST /threshold/preview`, cờ (4) của `POST /check` | 14 | `test_threshold_preview_l7_l4_and_p2` |
| P3 Vỡ hụi | Hụi của tôi › Sổ hụi | `POST /demo/simulate-default`, `GET /groups/{id}/ledger` | 15 | `test_simulate_default_p3` |
| P4 Rút khỏi dây | Thỏa thuận (chỉ điều khoản) | `GET /groups/{id}/agreement` | 13 | `test_agreement_has_p1_p3_p4_terms` |
| D-06 `/check` | Kiểm tra dây hụi (`/check`) | `POST /check` | 16 | **cần bổ sung** (endpoint + test riêng tư: không ghi log) |
| Bất biến Eligibility trước | Dành cho bạn | `GET /users/{id}/recommendations` | 9 | `test_recommendations_zero_eligibility_violation` |
| Demo reset, sức khỏe | Chọn tài khoản (`/`) | `POST /demo/reset`, `GET /health` | 11, 12 | `test_health_and_reset` |

**Kiểm thử của đội AB** (`AB_WORK/tests/`, 84 test): thứ tự 7 luật, biên, persona Hà/Minh/Tuấn, bảng 3.6 và 4.7, $T_{g,1:12}$, kỳ cuối = 40, 4 biên `max_contribution`, làm tròn. **Khoảng trống còn lại phía C:** `CLOSED`/`FULL` và `/check` chưa có pytest ở lớp API (giao trong `HANDOVER_AB_TO_C.md`); L8 kiểm ở Phase 2 (`data_quality`).
