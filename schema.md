# schema.md — Data dictionary 7 bảng

> Căn cứ: `Resources/LO_TRINH_MoMo_Hui_v2.md` Bước 1.2, 2.1, 2.2, 2.4, 2.5.
> Quy ước: tiền là **VNĐ số nguyên**, thời gian tính bằng **tháng**, khóa chung `user_id` và `group_id`.
> 5 bảng đầu là dữ liệu mô phỏng (Phase 2, `data/raw/*.parquet`); 2 bảng cuối sinh lúc chạy app (SQLite, `api/db.py`).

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

## 1. `users` — người sinh: A (Bước 2.1)

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa | Thiếu | Dùng bởi |
|---|---|---|---|---|---|
| `user_id` | int (PK) | 1…5000 | Mã người dùng | không được thiếu | mọi bảng |
| `tenure_months` | int | ≥ 0 tháng | Tuổi tài khoản; < 3 là hồ sơ mỏng | không được thiếu | A (`tenure_months`), Eligibility luật 4 |
| `ekyc_level` | int | {0, 1, 2} | Mức định danh | 0 | hiển thị |
| `inflow_month_avg` | int | VNĐ/tháng | Dòng tiền vào trung bình 12 tháng | 5% thiếu → median theo archetype | A (`log_inflow`), luật 3 |
| `obligations_month` | int | VNĐ/tháng | Nghĩa vụ hiện có (không gồm hụi trên app) | 0 | A (`burden_ratio`), luật 3 |
| `balance_avg` | int | VNĐ | Số dư trung bình | 0 | A (`buffer_months`) |
| `archetype` | str | nhãn ẩn | **Chỉ để kiểm tra mô hình sinh**, không đưa vào mô hình | — | 2.3 |

## 2. `payments_monthly` — A (Bước 2.1)

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `month` | int (PK) | month 1…24 | Tháng 1–12: cửa sổ quan sát; 13–24: cửa sổ kết quả (nhãn) |
| `due_amount` | int | VNĐ | Số phải trả |
| `paid_amount` | int | VNĐ | Số đã trả |
| `days_late` | int | ngày ≥ 0 | Số ngày trễ |
| `status` | str | {on_time, late, missed} | Trạng thái kỳ; nhãn vỡ nợ (L8): 2 kỳ `missed` liên tiếp hoặc `days_late` > 60 |

## 3. `user_prefs` — B (Bước 2.2)

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `user_id` | int (PK) | | |
| `pref_contribution` | int | VNĐ/kỳ | Mức góp mong muốn ($c^{pref}_u$) |
| `pref_duration_m` | float | tháng | Thời hạn mong muốn ($D^{pref}_u$) |
| `goal` | str | {tích lũy, cần vốn, linh hoạt} | Mục tiêu |
| `goal_horizon_m` | float | tháng | Mốc mục tiêu ($H_u$) |
| `max_contribution` | int | VNĐ/kỳ | Mức góp tối đa người dùng chấp nhận |

## 4. `hui_groups` — B (Bước 2.2)

| Cột | Kiểu | Đơn vị / miền | Ý nghĩa |
|---|---|---|---|
| `group_id` | int (PK) | | |
| `contribution` | int | VNĐ/kỳ, {100k, 200k, 500k, 1tr, 2tr, 5tr} | $c_g$ |
| `n_slots` | int | {6, 10, 12, 15, 20, 24} | $N_g$ = số phần = số kỳ (L2) |
| `period_m` | float | {0.5, 1.0} tháng | $p_g$ |
| `filled` | int | 0 ≤ filled ≤ n_slots | Số chỗ đã có người |
| `status` | str | {open, full, closed} | |
| `organizer_id` | int (FK users) | | Chủ hụi $o_g$, nhận kỳ 1 (L4) |
| `start_month` | int | tháng | Tháng bắt đầu |

Cột suy ra (Bước 2.5, `group_features.parquet`): `log_c`, $M=N\,p$, pot $=N\,c$, $EAD=c(N-1)$, `fill_rate`, $T_g$, $T_{g,k}$.

## 5. `interactions` — B (Bước 2.2)

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `group_id`, `event` | int, int, str | event ∈ {view, save, join} | Sinh từ mô hình lựa chọn rời rạc (MNL, Gumbel) |
| `ts` | timestamp | | Thời điểm |

## 6. `memberships` — SQLite, sinh lúc chạy app (P1)

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `user_id`, `group_id` | int (PK) | | Khóa chống tham gia trùng |
| `user_name` | str | | Tên hiển thị trên sổ hụi |
| `slot_k` | int | 1…N, `UNIQUE(group_id, slot_k)` | Kỳ nhận (L5) |
| `agreement_version` | str | khớp `policy.yaml` | Phiên bản thỏa thuận đã đồng ý (P1) |
| `joined_at` | str | ISO-8601 UTC | |
| `status` | str | {active, defaulted, completed} | `defaulted` khi vỡ hụi (P3) |

## 7. `ledger` — SQLite, sổ hụi điện tử (P1, P3)

| Cột | Kiểu | Miền | Ý nghĩa |
|---|---|---|---|
| `id` | int (PK) | autoincrement | |
| `group_id`, `period`, `user_id` | int | | Dây, kỳ, người |
| `user_name` | str | | |
| `type` | str | {contribute, payout, cover_by_organizer} | Góp, nhận bát, chủ hụi nộp thay |
| `amount` | int | VNĐ > 0 | |
| `date` | str | YYYY-MM-DD | |
| `note` | str | | |

Bất biến: mỗi kỳ đã ghi sổ thì tổng `contribute + cover_by_organizer` = `payout` = $N\cdot c$ (L3).
