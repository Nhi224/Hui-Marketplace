# Hợp đồng Thuật toán A & Bảng quyết định Eligibility (A4)
**Phase 1 · Bước 1.3 (Người A)** · Tham chiếu: `policy.yaml`

---

## 1. Bảng quyết định Eligibility `E(u, g, k)`

Kiểm tra tuần tự **từ 1 đến 5**, **dừng ngay tại luật đầu tiên không đạt**. Mọi thành phần dòng tiền/nghĩa vụ phải quy đổi về cùng đơn vị **VNĐ/tháng**.

| Thứ tự | Luật kiểm tra | Điều kiện đạt | Trạng thái khi không đạt | Mã lý do (`reason_code`) | Ghi chú / Dữ liệu kèm theo |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1a** | Trạng thái dây | `group.status == "open"` | `NOT_ELIGIBLE` | `CLOSED` | — |
| **1b** | Chỗ trống | `group.filled < group.n_slots` (và kỳ $k$ còn trống nếu chọn kỳ) | `NOT_ELIGIBLE` | `FULL` | — |
| **1c** | Chưa tham gia | Người dùng chưa có trong `memberships` của dây $g$ | `NOT_ELIGIBLE` | `ALREADY_JOINED` | Backend khóa duy nhất `(user_id, group_id)` |
| **2** | Giới hạn số dây | `user.active_groups < 3` | `NOT_ELIGIBLE` | `MAX_GROUPS` | Tham số `eligibility.max_active_groups` |
| **3** | Khả năng chi trả | $\dfrac{\text{obligations} + \sum \text{active\_hui\_monthly} + c_g / p_g}{\text{inflow\_month\_avg}} \le 0.30$ | `NOT_ELIGIBLE` | `AFFORDABILITY` | Nếu thiếu `inflow_month_avg` hoặc `<= 0`: áp dụng chính sách xử lý thiếu rõ ràng, không trả `NaN`/`Inf` |
| **4** | Hồ sơ mỏng | Không rơi vào: (`tenure_months < 3` **hoặc** `n_payment_periods < 3`) **VÀ** $T_{g,k} > 50$ | `REVIEW_REQUIRED` | `THIN_FILE` | Thiếu bằng chứng cho dây ngưỡng cao |
| **5** | Điểm Hụi Score | $S_u \ge T_{g,k}$ (mặc định $k=1 \Rightarrow T_g$) | `NOT_ELIGIBLE` | `SCORE_BELOW` | Trả thêm `gap = T_{g,k} - S_u` (nguyên). Nếu $0 < \text{gap} \le 10$ và chỉ trượt luật 5 $\rightarrow$ ứng viên `near_miss` |
| **—** | Qua tất cả | Đạt 1 → 5 | `ELIGIBLE` | `[]` | `gap = 0` |

---

## 2. Luật cho Chủ hụi & Niêm yết dây (L4, L7, P2)

| Kiểm tra | Điều kiện | Kết quả |
| :--- | :--- | :--- |
| **Ngưỡng niêm yết (L7)** | $T_g^{raw} \le T_{max}\ (= 90)$ *(kiểm tra trên giá trị **thô chưa kẹp/chưa làm tròn**)* | Nếu $T_g^{raw} > 90$: **Chặn niêm yết** + gợi ý mức góp tối đa $c^{max}(S_{o_g}, N_g, p_g)$ |
| **Điểm chủ hụi (L4)** | $S_{o_g} \ge T_{g,1} = T_g$ | Chủ hụi mặc định nhận bát kỳ 1 nên phải đạt ngưỡng kỳ 1 |
| **Cờ thông báo UBND cấp xã (P2)** | $N_g \cdot c_g \ge 100{.}000{.}000$ VNĐ **hoặc** chủ hụi đang tổ chức $\ge 2$ dây | `notify_required = true` (hiện banner nhắc, **không chặn** niêm yết) |

---

## 3. Hợp đồng chữ ký hàm Python (`huiscore/`)

Dùng chung cho **Phase 3 (A)**, **Phase 4 (B)** và **Phase 5 (FastAPI - C)**:

```python
# 1. Chấm điểm & giải thích người dùng
def score(uid: int) -> dict:
    """
    Trả về:
    {
        "user_id": int,
        "pd_12m": float,              # Xác suất vỡ nợ đã hiệu chỉnh (0..1)
        "score": int,                 # Hụi Score nguyên trong [0, 100]
        "score_raw": float,           # Điểm trước round/clip
        "thin_file": bool,
        "feature_points": dict[str, float],  # Điểm thành phần từng đặc trưng
        "reason_codes": list[str],    # Tối đa 3 mã lý do mất điểm nhiều nhất
    }
    """

# 2. Tính ngưỡng tối thiểu dây / kỳ nhận
def threshold(c: int, N: int, p: float, slot: int | None = None) -> dict:
    """
    Trả về:
    {
        "ead": int,                   # EAD_{g,k} hoặc EAD_{g,1} nếu slot=None
        "pd_max_lifetime": float,     # PD^{max}_{g,k}
        "hazard_monthly": float,      # h_{g,k}
        "pd_max_12m": float,          # PD^{max}_{12,g,k}
        "threshold_raw": float,       # T^{raw} liên tục trước round/clip
        "threshold": int,             # T trong [T_min, T_max]
        "can_list": bool,             # threshold_raw <= T_max
        "notify_required": bool,      # N * c >= 100_000_000 (chưa xét số dây chủ hụi)
    }
    """

# 3. Hàm ngược mức góp tối đa cho màn tạo dây & lọc nhanh
def max_contribution(S: int, N: int, p: float, slot: int = 1) -> int:
    """Trả về mức góp tối đa (VNĐ, làm tròn xuống số nguyên) thỏa T_{g,slot}^{raw} <= min(S, T_max)."""

# 4. Bộ quyết định Eligibility
def eligibility(uid: int, gid: int, slot: int | None = None) -> dict:
    """
    Trả về:
    {
        "user_id": int,
        "group_id": int,
        "slot": int,                  # Mặc định 1 (worst_slot) nếu slot=None
        "status": str,                # "ELIGIBLE" | "NOT_ELIGIBLE" | "REVIEW_REQUIRED"
        "reasons": list[str],         # Mã lý do theo bảng A4
        "gap": int,                   # max(0, threshold - score) khi trượt SCORE_BELOW, ngược lại 0
        "score": int,
        "threshold": int,
    }
    """

# 5. Giải thích & gợi ý cải thiện điểm
def explain(uid: int) -> dict:
    """
    Trả về điểm thành phần, 3 lý do tiếng Việt, và danh sách gợi ý cải thiện
    phản thực tế 1 bước (chỉ trên các đặc trưng thay đổi được) kèm delta_score.
    """
```

---

## 4. Quy ước dấu bắt buộc cho Mô hình Risk (Phase 3)

- **Nhãn chuẩn:** `Good (0)` = không vỡ hụi tháng 13–24; `Bad (1)` = vỡ hụi tháng 13–24.
- **Công thức WoE:** $\mathrm{WoE}_{j,b} = \ln\frac{\%\text{good}_b}{\%\text{bad}_b}$ (bin an toàn hơn có WoE dương hơn).
- **Quy đổi scikit-learn (`y=1` là Bad):**
  - Baseline trên đặc trưng thô: so trực tiếp $\operatorname{sign}(\hat{\beta}_j^{raw}) = \operatorname{sign}(\gamma_j)$ trong `truth.json`.
  - Mô hình WoE: đổi dấu $\beta_0 = -\beta_0^{sk},\ \beta_j = -\beta_j^{sk}$ để về log-odds **Good/Bad** $\ln\frac{1-PD_u}{PD_u}$, sau đó kiểm tra $\operatorname{sign}\!\left(-\tilde{\beta}_j \cdot \operatorname{sign}(\Delta \mathrm{WoE}_j / \Delta x_j)\right) = \operatorname{sign}(\gamma_j)$.
