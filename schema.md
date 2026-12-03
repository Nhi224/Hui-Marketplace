# schema.md — Từ điển dữ liệu (Phase 1 · Bước 1.2)

| | |
|---|---|
| **Phiên bản** | 1.1 · 03/12/2026 |
| **Bản gốc** | `AB_WORK/schema.md` (đội giao thức A+B). Kế thừa cấu trúc `schema.md` của C (clone `Hui-Marketplace/`, commit 5aceb01) |
| **Hợp đồng chạy được** | `AB_WORK/models.py`. Khi file này và `models.py` lệch nhau, **`models.py` thắng** và file này phải sửa |
| **Nhãn nguồn gốc** | `[C]` giữ nguyên của C · `[AB-sửa]` đội A+B sửa từ bản C · `[AB-mới]` đội A+B thêm |
| **Căn cứ** | Lộ trình v2 (Bước 1.2, 2.1, 2.2, 2.4, 2.5); Mô hình toán PATCHED §1–2, §5; sổ D-06; quyết định D-10 (đề xuất) |

**Quy ước chung `[C]`:** tiền là **VNĐ số nguyên**; thời gian tính bằng **tháng**; xác suất trong [0, 1]; khóa chung `user_id`, `group_id`. Năm bảng đầu là dữ liệu mô phỏng (Phase 2, `data/raw/*.parquet`); hai bảng sau sinh lúc chạy app (SQLite).

### Thay đổi so với bản của C

| # | Chỗ | Bản C | Bản AB | Lý do |
|---|---|---|---|---|
| 1 | `users.ekyc_level` | `models.py` 1–3, `schema.md` {0,1,2} (tự lệch) | **{0, 1, 2}**, 0 = chưa định danh | Một định nghĩa; khớp cách xử lý thiếu "0" |
| 2 | `user_prefs.goal_horizon_m` | `models.py` int, `schema.md` float | **float** | Cho phép mốc 0,5 tháng |
| 3 | `hui_groups.period_m` | float > 0 | **chỉ 0,5 hoặc 1,0** | L2 (`policy.yaml › rules.allowed_period_m`) |
| 4 | `hui_groups.filled` | ≥ 0 | **0 ≤ filled ≤ n_slots** (kiểm bằng code) | Lộ trình 2.3 |
| 5 | `payments_monthly` | không kiểm nhất quán trạng thái | `on_time` ⇒ `days_late = 0`; `late` ⇒ `days_late > 0`; `missed` ⇒ `paid < due` | Lộ trình 2.3 (kiểm logic bằng code) |
| 6 | `payments_monthly.inflow_month` | C thêm | **Giữ** | Cần cho `inflow_cv` (Mô hình toán §1.2(5)); Lộ trình chưa liệt kê |
| 7 | `memberships`, `ledger` | `models.py` thiếu `user_name`, `id`, `note`; `ledger.amount ≥ 0` | Thêm; `amount > 0` | Khớp bảng SQLite của C và chính `schema.md` của C |
| 8 | `interactions.ts` | `models.py` int, `schema.md` timestamp | **int, giây Unix UTC** | Giữ kiểu của C, chốt đơn vị |
| 9 | Đầu ra engine (`models.py` mục 3) | `ScoreResponse`, `ThresholdResponse`, `EligibilityResponse` trùng tên với `api/schemas.py` | Đổi thành `*Result`; `reasons` dùng enum 7 mã; `gap` chỉ có khi `SCORE_BELOW`; thêm `points_display`, `eligible_late_slots`, `t_eff` | Tách lớp engine (A, B) khỏi lớp API (C); D-10; QĐ-L2-5 |
| 10 | Mục 8–9 dưới đây | — | `[AB-mới]` | Cột suy ra cho Eligibility; đầu vào `/check` |

```mermaid
erDiagram
  users ||--o{ payments_monthly : user_id
  users ||--|| user_prefs : user_id
  users ||--o{ interactions : user_id
  hui_groups ||--o{ interactions : group_id
  users ||--o{ hui_groups : organizer_id
  users ||--o{ memberships : user_id
  hui_groups ||--o{ memberships : group_id
  hui_groups ||--o{ ledger : group_id
```

## 1. `users` — A sinh (Bước 2.1) · `UserRecord` `[AB-sửa]`

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa | Thiếu | Dùng bởi |
|---|---|---|---|---|---|
| `user_id` | int (PK) | 1…5000 | Mã người dùng | không được thiếu | mọi bảng |
| `tenure_months` | int | ≥ 0 tháng | Tuổi tài khoản; < 3 là hồ sơ mỏng | không được thiếu | A (`tenure_months`), Eligibility `THIN_FILE` |
| `ekyc_level` | int | {0, 1, 2} | Mức định danh | 0 | hiển thị |
| `inflow_month_avg` | int \| null | VNĐ/tháng ≥ 0 | Dòng tiền vào trung bình 12 tháng | 5% thiếu (mô phỏng). **Không điền thay bằng 0**: đặc trưng đi vào bin "missing"; Eligibility trả `AFFORDABILITY` | A (`log_inflow`), `AFFORDABILITY` |
| `obligations_month` | int | VNĐ/tháng ≥ 0 | Nghĩa vụ hiện có, **không gồm** hụi trên app | 0 | A (`burden_ratio`), `AFFORDABILITY` |
| `balance_avg` | int | VNĐ ≥ 0 | Số dư trung bình | 0 | A (`buffer_months`) |
| `archetype` | str | nhãn ẩn | **Chỉ để kiểm tra bộ sinh** (2.3), không đưa vào mô hình | — | 2.3 |

## 2. `payments_monthly` — A sinh (Bước 2.1) · `PaymentMonthlyRecord` `[AB-sửa]`

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `month` | int (PK) | month 1…24 | Tháng 1–12: cửa sổ quan sát; 13–24: cửa sổ kết quả (nhãn) |
| `due_amount` | int | VNĐ ≥ 0 | Số phải trả |
| `paid_amount` | int | VNĐ ≥ 0 | Số đã trả |
| `days_late` | int | ngày ≥ 0 | Số ngày trễ |
| `status` | enum | {on_time, late, missed} | Nhất quán với `days_late`, `paid_amount` (xem bảng thay đổi, dòng 5). Nhãn vỡ nợ (L8): 2 kỳ `missed` liên tiếp hoặc `days_late` > 60 (`policy.yaml › label`) |
| `inflow_month` | int \| null | VNĐ | Thu nhập trong tháng (tính `inflow_cv`) `[C]` |

## 3. `user_prefs` — B sinh (Bước 2.2) · `UserPrefRecord` `[AB-sửa]`

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `user_id` | int (PK) | 1…5000 | |
| `pref_contribution` | int | VNĐ/kỳ > 0 | $c^{pref}_u$ |
| `pref_duration_m` | float | tháng > 0 | $D^{pref}_u$ |
| `goal` | enum | {tích lũy, cần vốn, linh hoạt} | Mục tiêu |
| `goal_horizon_m` | float | tháng > 0 | $H_u$ |
| `max_contribution` | int | VNĐ/kỳ > 0 | Mức góp tối đa **người dùng tự đặt** (khác $c^{max}$ của chính sách ngưỡng) |

## 4. `hui_groups` — B sinh (Bước 2.2) · `HuiGroupRecord` `[AB-sửa]`

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `group_id` | int (PK) | ≥ 1 | |
| `contribution` | int | VNĐ/kỳ > 0; mô phỏng ∈ {100k, 200k, 500k, 1tr, 2tr, 5tr} | $c_g$ |
| `n_slots` | int | ≥ 2; mô phỏng ∈ {6, 10, 12, 15, 20, 24} | $N_g$ = số phần = số kỳ (L2) |
| `period_m` | float | **{0.5, 1.0}** tháng | $p_g$ |
| `filled` | int | 0 ≤ filled ≤ n_slots | Số chỗ đã có người |
| `status` | enum | {open, full, closed} | |
| `organizer_id` | int (FK users) | ≥ 1 | Chủ hụi $o_g$, nhận kỳ 1 (L4) |
| `start_month` | int | ≥ 1 | Tháng bắt đầu |

Cột suy ra (Bước 2.5, `group_features.parquet`) `[C]`: `log_c`, $M=N\,p$, pot $=N\,c$, $EAD=c(N-1)$, `fill_rate`, $T_g$, $T_{g,k}$. Mọi $T$ tính bằng `huiscore.threshold` (không tự tính lại ở nơi khác).

## 5. `interactions` — B sinh (Bước 2.2) · `InteractionRecord` `[C]`

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `group_id`, `event` | int, int, enum | event ∈ {view, save, join} | Sinh từ mô hình lựa chọn rời rạc (MNL, Gumbel), theo phễu view → save → join |
| `ts` | int | giây Unix UTC | Thời điểm |

## 6. `memberships` — SQLite, sinh lúc chạy app (P1) · `MembershipRecord` `[AB-sửa]`

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `group_id` | int (PK) | | Khóa chống tham gia trùng → `ALREADY_JOINED` (HTTP 409) |
| `user_name` | str | | Tên hiển thị trên sổ hụi |
| `slot_k` | int | 1…N, `UNIQUE(group_id, slot_k)` | Kỳ nhận (L5) |
| `agreement_version` | str | khớp `policy.yaml › agreement_version` | Phiên bản thỏa thuận đã đồng ý (P1) |
| `joined_at` | datetime | ISO-8601 UTC | |
| `status` | enum | {active, defaulted, completed} | `defaulted` khi vỡ hụi (P3) |

## 7. `ledger` — SQLite, sổ hụi điện tử (P1, P3) · `LedgerRecord` `[AB-sửa]`

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `id` | int (PK) | tự tăng | |
| `group_id`, `period`, `user_id` | int | | Dây, kỳ, người |
| `user_name` | str | | |
| `type` | enum | {contribute, payout, cover_by_organizer} | Góp, nhận bát, chủ hụi nộp thay |
| `amount` | int | VNĐ > 0 | |
| `date` | datetime/date | | |
| `note` | str \| null | | |

Bất biến `[C]`: mỗi kỳ đã ghi sổ thì tổng `contribute + cover_by_organizer` = `payout` = $N\cdot c$ (L3).

## 8. Cột suy ra cho Eligibility `[AB-mới]` · `EligibilityInput`

| Trường | Kiểu | Cách tính | Dùng ở luật |
|---|---|---|---|
| `n_payment_periods` | int \| null | Số tháng 1–12 có `due_amount > 0` trong `payments_monthly`; `null` ở luồng tự khai | `THIN_FILE` (fallback chỉ xét `tenure_months` khi `null`) |
| `active_groups` | int | Số `memberships` có `status = active` của người dùng | `MAX_GROUPS` |
| `active_hui_monthly` | int (VNĐ/tháng) | $\sum c_g/p_g$ trên các dây đang tham gia | `AFFORDABILITY` |
| `is_member` | bool | Có bản ghi `memberships(user_id, group_id)` **hoặc** người dùng là chủ hụi của dây | `ALREADY_JOINED` |
| `taken_slots` | list[int] | Các `slot_k` đã có người (gồm kỳ 1 của chủ hụi) | `FULL`, `eligible_late_slots` |

## 9. Đầu vào luồng `/check` `[AB-mới]` · `CheckRequest` (sổ D-06; PRD §6)

**Không lưu, không ghi log** (`policy.yaml › check.store_input`, `check.log_input` = false).

| Trường | Kiểu | Miền | Ghi chú |
|---|---|---|---|
| `group.contribution` | int | VNĐ/kỳ > 0 | |
| `group.n_slots` | int | 2…60 | |
| `group.period_m` | float | {0.5, 1.0} | |
| `group.slot` | int \| null | 1…N | `null` = chưa biết → tính theo kỳ 1 |
| `group.hui_type` | enum | {khong_lai, co_lai} | Chỉ loại có trong `check.supported_hui_types` được xử lý (hiện: `khong_lai`); loại khác → HTTP 422 kèm thông báo (QĐ-L2-7) |
| `group.promised_interest_pct_year` | float \| null | 0…1000 | Lãi/thưởng chủ hụi hứa; **chỉ** dùng cho cờ đỏ 1, không vào công thức |
| `group.has_written_agreement` | bool | | Cờ đỏ 2 |
| `group.can_view_ledger` | bool | | Cờ đỏ 3 |
| `group.organizer_groups` | int | ≥ 1 (tính cả dây này) | Cờ đỏ 4 (P2) |
| `me.income_month` | int | VNĐ ≥ 0 | → `log_inflow`, mẫu số gánh nặng |
| `me.debt_payment_month` | int | VNĐ ≥ 0 | → `burden_ratio` |
| `me.other_hui_month` | int | VNĐ ≥ 0 | → `burden_ratio`, gánh nặng |
| `me.n_late_or_missed_bills_12m` | int | 0…12 | → `on_time_rate_s` (giả định 12 kỳ) |
| `me.n_missed_bills_12m` | int | 0…12, ≤ dòng trên | → `n_missed_12m` |
| `me.worst_late_level` | enum | {none, lt30, d30_60, gt60} | → `max_days_late_12m` (`check.self_report.days_late_levels`) |
| `me.n_loans_12m` | int | ≥ 0 | Thông tin bổ sung, chưa vào scorecard |
| `me.income_stability` | enum | {stable, medium, volatile} | → `inflow_cv` (`check.self_report.inflow_cv_levels`) |
| `me.wallet_months` | int | ≥ 0 | → `tenure_months` |

## 10. Lược đồ `policy.yaml` `[AB-mới]` · `PolicyConfig`

`policy.yaml` dùng khóa của Lộ trình Bước 1.3 (`scale.A`, `threshold.B0`, `rules.notify_pot_vnd`, …) và được kiểm bằng `PolicyConfig` khi nạp (`huiscore.config.load_policy`). Gõ sai hoặc thiếu khóa là lỗi ngay lúc khởi động. Lược đồ khóa cũ của C (`scorecard.anchor_score`, `threshold.b0_vnd`, `compliance.*`) **không còn hợp lệ**.
