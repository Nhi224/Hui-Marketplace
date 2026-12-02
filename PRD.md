# PRD — MoMo Hụi Marketplace (Đội 23KDL · TD26-CR39PQ)

> Căn cứ: `Resources/LO_TRINH_MoMo_Hui_v2.md` (Phần 1, Bước 1.1) và `Resources/MoMo_Hui_Mathematical_Model_PATCHED.md`.
> Mọi tham số số học nằm trong [`policy.yaml`](policy.yaml). Chủ đề dự thi: **Chống lừa đảo** (vỡ hụi, giật hụi) kết hợp **Trợ lý AI tài chính**.

## 1. Câu vấn đề

Người chơi hụi cần biết **dây nào an toàn và hợp túi tiền** vì người nhận sớm thực chất đang vay của người nhận muộn
(người nhận ở kỳ $k$ còn nợ $(N-k)\cdot c$); hiện tại họ chọn dây theo quen biết, dẫn tới **vỡ hụi, "ôm hụi bỏ trốn"** khi đã mất tiền.

MoMo Hụi Marketplace dùng AI **(A)** chấm Hụi Score và tự đặt **điểm tối thiểu** cho từng dây theo giá trị và thời gian
($PD\times EAD\times LGD \le B_0$), rồi **(B)** chỉ đề xuất những dây an toàn và hợp với từng người.

## 2. Persona và tài khoản demo

Ba nhóm người dùng: người góp hụi, chủ hụi, người mới chưa có lịch sử. Năm tài khoản demo (`api/fixtures/users_scores.json`):

| ID | Tài khoản | Điểm | Kịch bản thể hiện |
|---|---|---|---|
| 1 | Lan · nhân viên văn phòng | 82 | Điểm cao, nhiều dây đủ điều kiện, đang ở dây 107 |
| 2 | Minh · tiểu thương | 67 | Thiếu 4 điểm ở dây 104 ($T_g=71$), được vào nếu chọn nhận từ kỳ 4 ($T_{g,4}=66$) |
| 3 | Hà · mới dùng ví | 62 | Hồ sơ mỏng: `REVIEW_REQUIRED` với dây lớn (103), vẫn vào được dây nhỏ (101, 102) |
| 4 | Tuấn · thu nhập thấp | 74 | Bị chặn bởi luật gánh nặng 30% ở dây 500k dù điểm ổn |
| 5 | Chị Tư · chủ hụi | 91 | Tạo dây: kéo mức góp lên thì $T_g$ tăng, bị chặn khi vượt trần; bát 100 triệu hiện cờ P2; mô phỏng vỡ hụi ở dây 107 (P3) |

## 3. Vai trò các bên

MoMo là **nền tảng**: không làm chủ hụi, không giữ tiền hụi, không nộp thay (NĐ 19/2019, Điều 3, 6, 18).

| Bên | Được làm | Phải làm |
|---|---|---|
| **MoMo (nền tảng)** | Niêm yết dây; chấm Hụi Score; tính điểm tối thiểu; chặn hoặc cho tham gia; đề xuất; sinh thỏa thuận và sổ hụi điện tử | Minh bạch điểm, ngưỡng, lý do. **Không** thu giữ tiền, **không** làm chủ hụi, **không** nộp thay |
| **Chủ hụi** (cá nhân ≥ 18 tuổi, $S_{o_g}\ge T_g$) | Tạo dây; thu phần hụi; giao bát; đòi lại phần đã nộp thay | Nộp thay thành viên không góp; giữ sổ hụi; thông báo UBND cấp xã khi chạm ngưỡng (P2) |
| **Thành viên** (≥ 18 tuổi, qua 5 luật A4) | Nhận bát đúng kỳ; xem sổ hụi | Góp đúng hạn; tiếp tục góp đến kỳ cuối kể cả sau khi đã nhận |

## 4. Luật vận hành L1–L9

| Mã | Luật | Giá trị trong MVP | Thể hiện ở |
|---|---|---|---|
| L1 | Loại hụi | Hụi không lãi, không hoa hồng | Thỏa thuận · `GET /groups/{id}/agreement` · `rules.hui_type` |
| L2 | Cấu trúc dây | $N$ phần = $N$ kỳ, 1 phần/người, bát $N\cdot c$, $p\in\{0{,}5;1\}$ tháng | Tạo dây · `POST /threshold/preview` (400 nếu $p$ khác) · `UNIQUE(group_id, slot_k)` |
| L3 | Cân bằng tiền | Ai cũng góp $N\cdot c$ và nhận $N\cdot c$; người nhận kỳ $k$ còn nợ $(N-k)c$ | Sổ hụi `is_balanced` · $EAD_{g,k}$ |
| L4 | Chủ hụi | Nhận kỳ 1; cần $S_{o_g}\ge T_g$ | Preview chặn niêm yết · Eligibility trả `ALREADY_JOINED` cho chủ hụi |
| L5 | Thứ tự nhận | Must: theo thứ tự tham gia. Should: chọn kỳ trống với $S_u\ge T_{g,k}$ | `POST /join` (`slot_k`) · `SlotPicker` |
| L6 | Điều kiện tham gia | 5 luật theo thứ tự A4 (bên dưới) | `GET /eligibility` · badge Marketplace |
| L7 | Điểm tối thiểu, niêm yết | $T_g$ theo A3; $T_g^{raw}>90$ thì không niêm yết, gợi ý $c^{max}$ | `POST /threshold/preview` (`can_list`, `max_contribution_suggested`) |
| L8 | Định nghĩa vỡ hụi | 2 kỳ liên tiếp không góp, hoặc trễ quá 60 ngày | `policy.yaml › label` (nhãn Phase 2) |
| L9 | Tiền | MVP chỉ mô phỏng, không giao dịch thật | Toàn bộ app |

**Eligibility A4** — kiểm tra theo thứ tự, dừng ở luật đầu tiên không đạt:

| # | Kiểm tra | Không đạt |
|---|---|---|
| 1 | Dây mở, còn chỗ, chưa tham gia | `NOT_ELIGIBLE` · `CLOSED` / `FULL` / `ALREADY_JOINED` |
| 2 | Dưới 3 dây đang chạy | `NOT_ELIGIBLE` · `MAX_GROUPS` |
| 3 | (nghĩa vụ hiện có + Σ góp hụi/tháng hiện tại + $c_g/p_g$) / dòng tiền vào ≤ 30% | `NOT_ELIGIBLE` · `AFFORDABILITY` |
| 4 | Hồ sơ mỏng **và** $T_{g,k}>50$ | `REVIEW_REQUIRED` · `THIN_FILE` |
| 5 | $S_u\ge T_{g,k}$ | `NOT_ELIGIBLE` · `SCORE_BELOW` + `gap` |

## 5. Bốn luật bổ sung P1–P4

| Mã | Luật | Mức | Màn hình | Endpoint |
|---|---|---|---|---|
| P1 | Thỏa thuận văn bản + sổ hụi điện tử; tick "Tôi đồng ý", `POST /join` bắt buộc `agreement_version` khớp | Must | Chi tiết dây, Hụi của tôi | `GET /groups/{id}/agreement`, `POST /groups/{id}/join`, `GET /groups/{id}/ledger` |
| P2 | Bát ≥ 100 triệu hoặc chủ hụi tổ chức ≥ 2 dây → banner nhắc thông báo UBND cấp xã, **không chặn** niêm yết | Must (banner) | Chi tiết dây, Tạo dây | `notify_required` trong `/groups`, `/threshold/preview` |
| P3 | Vỡ hụi: chủ hụi nộp thay, người vỡ hụi `DEFAULTED`; **MoMo không bồi hoàn** | Should | Hụi của tôi › Sổ hụi | `POST /demo/simulate-default` |
| P4 | Rút khỏi dây: chỉ hiển thị điều khoản, không có nút rút | Won't (chỉ điều khoản) | Thỏa thuận | `GET /groups/{id}/agreement` |

## 6. MoSCoW và kịch bản demo

- **Must:** chọn tài khoản demo; Hụi Score có giải thích; Marketplace có nhãn đủ/chưa đủ và "còn thiếu X điểm"; chi tiết dây giải thích $T_g$; "Dành cho bạn" Top-5 kèm lý do; tham gia sau khi đồng ý thỏa thuận (P1); sổ hụi (P1); cờ 100 triệu (P2).
- **Should:** tạo dây với thanh trượt $c, N, p$; chọn kỳ nhận theo $T_{g,k}$; gợi ý tăng điểm; mô phỏng vỡ hụi (P3).
- **Could:** trợ lý chat LLM giải thích kết quả (có câu mẫu dự phòng); mẫu văn bản thông báo UBND (P2).
- **Won't:** tiền thật, eKYC thật, cổng thanh toán, hụi có lãi (đấu giá), nút rút khỏi dây (P4).

**Kịch bản video 3 phút**

1. Mở app, chọn tài khoản **Lan** → trang Hụi Score: 82 điểm, điểm từng đặc trưng, 3 lý do.
2. "Dành cho bạn": Top dây đủ điều kiện, mỗi dây 2 lý do.
3. Đổi sang **Minh** → Marketplace: dây 104 gắn "còn thiếu 4 điểm".
4. Mở chi tiết dây 104: "Dây này cần 71 điểm vì người nhận sớm có thể còn nợ 22 triệu"; biểu đồ $T_{g,k}$ giảm dần.
5. Minh chọn kỳ 4 ($T=66$) → đọc thỏa thuận, tick "Tôi đồng ý" (P1) → tham gia thành công.
6. Đổi sang **Hà** → dây 103 hiện "Cần xem xét bổ sung" (hồ sơ mỏng); dây 102 vẫn tham gia được.
7. Đổi sang **Tuấn** → dây 500k bị chặn: gánh nặng 32,9% vượt 30%.
8. Đổi sang **Chị Tư** → Tạo dây: kéo mức góp 2 triệu × 24 kỳ → $T^{raw}$ vượt 90, bị chặn, gợi ý mức góp tối đa (L7).
9. Đặt 5 triệu × 20 kỳ nửa tháng → $T_g=90$, niêm yết được, banner UBND (P2).
10. Hụi của tôi › dây 107 › Mô phỏng vỡ hụi: Hùng không góp kỳ 2, Chị Tư nộp thay, Lan vẫn nhận đủ bát 3 triệu (P3).

## 7. Bảng truy vết kiểm thử

Mỗi luật có test trong [`tests/test_api_contract.py`](tests/test_api_contract.py): A4 luật 1–5, L2 (`period_m`), L4 và L7 (preview), P1 (agreement, join), P2 (preview), P3 (simulate-default), và parity fixtures ↔ công thức §4.7.
