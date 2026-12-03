"""
MoMo Hụi Marketplace — Hợp đồng dữ liệu Pydantic v2 (Phase 1 · Bước 1.2, 1.3).

Chủ sở hữu: đội giao thức (A+B). Kế thừa cấu trúc `models.py` của C (nhánh `feat/person-c`,
commit 5aceb01), vá theo Lộ trình v2, Mô hình toán PATCHED, sổ dự án và quyết định D-10 (đề xuất).

Nhãn nguồn gốc trên từng lớp:
    [C]        giữ nguyên từ bản của C
    [AB-sửa]   lấy từ bản của C, đội A+B đã sửa (lý do ghi ngay cạnh)
    [AB-mới]   đội A+B thêm mới
Nhật ký thay đổi đầy đủ: PHASE_LOGS/PHASE_1/PHASE_1_LOG.md (mục B, "models.py").

Quy ước: tiền là VNĐ số nguyên; thời gian tính bằng tháng; xác suất trong [0, 1].
Mọi con số chính sách đọc từ policy.yaml; file này chỉ chứa kiểu, miền và cấu trúc.
Yêu cầu: Python ≥ 3.11, Pydantic ≥ 2.7 (đã kiểm với 2.12.5).
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ==============================================================================
# 0. Enum dùng chung  [AB-mới]
#    Một chỗ định nghĩa duy nhất; api/schemas.py của C nên import từ đây thay vì tự khai báo lại.
# ==============================================================================


class EligibilityStatus(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class ReasonCode(str, Enum):
    """7 mã lý do, khai báo ĐÚNG thứ tự đánh giá (D-10; policy.yaml › eligibility.rule_order)."""

    CLOSED = "CLOSED"
    ALREADY_JOINED = "ALREADY_JOINED"
    FULL = "FULL"
    MAX_GROUPS = "MAX_GROUPS"
    AFFORDABILITY = "AFFORDABILITY"
    SCORE_BELOW = "SCORE_BELOW"
    THIN_FILE = "THIN_FILE"


class GroupStatus(str, Enum):
    OPEN = "open"
    FULL = "full"
    CLOSED = "closed"


class PaymentStatus(str, Enum):
    ON_TIME = "on_time"
    LATE = "late"
    MISSED = "missed"


class Goal(str, Enum):
    TICH_LUY = "tích lũy"
    CAN_VON = "cần vốn"
    LINH_HOAT = "linh hoạt"


class InteractionEvent(str, Enum):
    VIEW = "view"
    SAVE = "save"
    JOIN = "join"


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    DEFAULTED = "defaulted"
    COMPLETED = "completed"


class LedgerEntryType(str, Enum):
    CONTRIBUTE = "contribute"
    PAYOUT = "payout"
    COVER_BY_ORGANIZER = "cover_by_organizer"


class HuiType(str, Enum):
    """Loại hụi. Enum giữ cả `co_lai` để mở rộng sau; loại nào được xử lý do policy.yaml › check.supported_hui_types quyết (QĐ-L2-7)."""

    KHONG_LAI = "khong_lai"
    CO_LAI = "co_lai"


class RedFlagCode(str, Enum):
    """6 cờ đỏ của /check (sổ §3.1), thứ tự = policy.yaml › check.red_flags.order."""

    INTEREST_ABOVE_CAP = "INTEREST_ABOVE_CAP"        # (1) lãi/thưởng hứa hẹn > 20%/năm — NĐ 19/2019 Điều 21
    NO_WRITTEN_AGREEMENT = "NO_WRITTEN_AGREEMENT"    # (2) không có văn bản thỏa thuận — Điều 7
    NO_LEDGER_ACCESS = "NO_LEDGER_ACCESS"            # (3) không được xem sổ hụi — Điều 12
    UBND_NOTICE_REQUIRED = "UBND_NOTICE_REQUIRED"    # (4) bát ≥ 100tr hoặc chủ hụi ≥ 2 dây — Điều 14
    ABOVE_T_MAX = "ABOVE_T_MAX"                      # (5) T_raw kỳ 1 > T_max — luật dự án
    SLOT_SCORE_GAP = "SLOT_SCORE_GAP"                # (6) kỳ đã chọn đòi điểm cao hơn điểm tham khảo — luật dự án


Money = int  # VNĐ số nguyên


# ==============================================================================
# 1. Năm bảng dữ liệu mô phỏng (data/raw/*.parquet) — Lộ trình Bước 1.2
# ==============================================================================


class UserRecord(BaseModel):
    """[AB-sửa] `ekyc_level` thống nhất {0,1,2} theo schema.md (bản C: models 1–3, schema 0–2 — lệch nhau)."""

    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., ge=1, le=5000)
    tenure_months: int = Field(..., ge=0, description="Tuổi tài khoản (tháng); < 3 là hồ sơ mỏng")
    ekyc_level: int = Field(..., ge=0, le=2, description="0 = chưa định danh, 1 = cơ bản, 2 = đầy đủ")
    inflow_month_avg: Optional[Money] = Field(None, ge=0, description="VNĐ/tháng; None nếu thiếu (5% mô phỏng)")
    obligations_month: Money = Field(..., ge=0, description="VNĐ/tháng, không gồm hụi trên app")
    balance_avg: Money = Field(..., ge=0, description="VNĐ")
    archetype: str = Field(..., description="Nhãn ẩn chỉ để kiểm tra bộ sinh (2.3), không đưa vào mô hình")


class PaymentMonthlyRecord(BaseModel):
    """[AB-sửa] Giữ cột `inflow_month` C thêm (cần cho inflow_cv, Mô hình toán §1.2(5)); thêm ràng buộc nhất quán trạng thái."""

    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., ge=1, le=5000)
    month: int = Field(..., ge=1, le=24, description="1–12 quan sát, 13–24 kết quả")
    due_amount: Money = Field(..., ge=0, description="VNĐ")
    paid_amount: Money = Field(..., ge=0, description="VNĐ")
    days_late: int = Field(..., ge=0)
    status: PaymentStatus
    inflow_month: Optional[Money] = Field(None, ge=0, description="VNĐ thu nhập trong tháng (tính inflow_cv)")

    @model_validator(mode="after")
    def _status_consistent(self) -> "PaymentMonthlyRecord":
        if self.status == PaymentStatus.ON_TIME and self.days_late != 0:
            raise ValueError("status=on_time thì days_late phải bằng 0")
        if self.status == PaymentStatus.LATE and self.days_late <= 0:
            raise ValueError("status=late thì days_late phải > 0")
        if self.status == PaymentStatus.MISSED and self.due_amount > 0 and self.paid_amount >= self.due_amount:
            raise ValueError("status=missed thì paid_amount phải nhỏ hơn due_amount")
        return self


class UserPrefRecord(BaseModel):
    """[AB-sửa] `goal_horizon_m` là float theo schema.md (bản C: models int, schema float)."""

    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., ge=1, le=5000)
    pref_contribution: Money = Field(..., gt=0, description="c_pref, VNĐ/kỳ")
    pref_duration_m: float = Field(..., gt=0, description="D_pref, tháng")
    goal: Goal
    goal_horizon_m: float = Field(..., gt=0, description="H_u, tháng")
    max_contribution: Money = Field(..., gt=0, description="Mức góp tối đa người dùng tự đặt, VNĐ/kỳ")


class HuiGroupRecord(BaseModel):
    """[AB-sửa] `period_m` chỉ nhận 0.5 hoặc 1.0 (L2); thêm ràng buộc 0 ≤ filled ≤ n_slots."""

    model_config = ConfigDict(extra="forbid")

    group_id: int = Field(..., ge=1)
    contribution: Money = Field(..., gt=0, description="c_g, VNĐ/kỳ")
    n_slots: int = Field(..., ge=2, description="N_g = số phần = số kỳ")
    period_m: Literal[0.5, 1.0] = Field(..., description="p_g, tháng/kỳ (policy.yaml › rules.allowed_period_m)")
    filled: int = Field(..., ge=0)
    status: GroupStatus
    organizer_id: int = Field(..., ge=1)
    start_month: int = Field(..., ge=1)

    @model_validator(mode="after")
    def _filled_le_slots(self) -> "HuiGroupRecord":
        if self.filled > self.n_slots:
            raise ValueError("filled phải ≤ n_slots")
        return self


class InteractionRecord(BaseModel):
    """[C] `ts` giữ kiểu int của C; quy ước [AB]: giây Unix UTC."""

    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., ge=1, le=5000)
    group_id: int = Field(..., ge=1)
    event: InteractionEvent
    ts: int = Field(..., ge=0, description="Giây Unix (UTC)")


# ==============================================================================
# 2. Hai bảng sinh lúc chạy app (SQLite) — P1, P3
# ==============================================================================


class MembershipRecord(BaseModel):
    """[AB-sửa] Thêm `user_name` cho khớp schema.md và bảng SQLite của C (api/db.py)."""

    model_config = ConfigDict(extra="forbid")

    user_id: int = Field(..., ge=1)
    user_name: str
    group_id: int = Field(..., ge=1)
    slot_k: int = Field(..., ge=1, description="Kỳ nhận; UNIQUE(group_id, slot_k)")
    agreement_version: str = Field(..., description="Phải khớp policy.yaml › agreement_version (P1)")
    joined_at: datetime
    status: MembershipStatus


class LedgerRecord(BaseModel):
    """[AB-sửa] Thêm `id`, `user_name`, `note`; `amount` > 0 theo schema.md (bản C: models ≥ 0)."""

    model_config = ConfigDict(extra="forbid")

    id: Optional[int] = Field(None, ge=1, description="Tự tăng trong SQLite")
    group_id: int = Field(..., ge=1)
    period: int = Field(..., ge=1)
    user_id: int = Field(..., ge=1)
    user_name: str
    type: LedgerEntryType
    amount: Money = Field(..., gt=0, description="VNĐ")
    date: datetime
    note: Optional[str] = None


# ==============================================================================
# 3. Hợp đồng đầu ra của engine (huiscore/huirec) — PX-01 §8.1
#    [AB-sửa] Bản C đặt tên *Response và trùng một phần với api/schemas.py. Đổi tên thành *Result để
#    tách lớp engine (A, B sở hữu) khỏi lớp API (C sở hữu); api/schemas.py bọc lại các lớp này.
# ==============================================================================


class FeaturePoint(BaseModel):
    """[AB-mới] Điểm một đặc trưng. `points` là số thực của scorecard; `points_display` là số nguyên phân bổ bằng
    phương pháp phần dư lớn nhất để tổng các `points_display` luôn bằng `score` (QĐ-L2-5)."""

    feature: str
    points: float
    points_display: int
    max_points: float


class ScoreResult(BaseModel):
    """[AB-sửa] Từ `ScoreResponse` của C: điểm thành phần thành danh sách FeaturePoint, lý do là mã, thêm `source`, `version`."""

    user_id: Optional[int] = None
    score: int = Field(..., ge=0, le=100)
    score_raw: float
    pd_12m: float = Field(..., ge=0.0, le=1.0)
    points: list[FeaturePoint]
    reasons: list[str] = Field(default_factory=list, max_length=3, description="Mã đặc trưng mất nhiều điểm nhất")
    thin_file: bool
    source: Literal["data", "self_report"] = "data"
    version: str

    @model_validator(mode="after")
    def _display_sums_to_score(self) -> "ScoreResult":
        if self.points and sum(p.points_display for p in self.points) != self.score:
            raise ValueError("Tổng points_display phải bằng score (phần dư lớn nhất)")
        return self


class ThresholdResult(BaseModel):
    """[AB-sửa] Từ `ThresholdResponse` của C; tách rõ t_raw (liên tục) và threshold (nguyên) theo D-10."""

    c: Money = Field(..., gt=0)
    n_slots: int = Field(..., ge=2)
    period_m: float = Field(..., gt=0)
    slot: int = Field(..., ge=1)
    ead: Money = Field(..., ge=0)
    pd_max_lifetime: float = Field(..., ge=0.0, le=1.0)
    hazard_monthly: float = Field(..., ge=0.0, le=1.0)
    pd_max_12m: float = Field(..., ge=0.0, le=1.0)
    t_raw: float
    threshold: int = Field(..., ge=0, le=100)


class EligibilityInput(BaseModel):
    """[AB-mới] Đầu vào thuần của bảng quyết định Eligibility (Bước 1.3). Lớp gọi (huiscore.eligibility ở 3.6
    hoặc api/ khi chạy fixtures) tự tra dữ liệu rồi điền vào đây; hàm quyết định không đọc dữ liệu."""

    model_config = ConfigDict(extra="forbid")

    score: int = Field(..., ge=0, le=100)
    group_status: GroupStatus
    contribution: Money = Field(..., gt=0)
    n_slots: int = Field(..., ge=2)
    period_m: float = Field(..., gt=0)
    slot: Optional[int] = Field(None, ge=1, description="None → kỳ 1 (T_eff = T_g)")
    taken_slots: list[int] = Field(default_factory=list)
    is_member: bool = Field(..., description="Đã là thành viên; chủ hụi với dây của mình cũng tính là True (L4)")
    active_groups: int = Field(..., ge=0)
    obligations_month: Money = Field(..., ge=0)
    active_hui_monthly: Money = Field(0, ge=0, description="Σ c/p của các dây đang tham gia, VNĐ/tháng")
    inflow_month_avg: Optional[Money] = Field(None, description="None hoặc ≤ 0 → AFFORDABILITY")
    tenure_months: int = Field(..., ge=0)
    n_payment_periods: Optional[int] = Field(None, ge=0, description="None ở luồng tự khai → chỉ xét tenure")


class EligibilityResult(BaseModel):
    """[AB-sửa] Từ `EligibilityResponse` của C: `reasons` dùng enum 7 mã; `gap` chỉ có khi SCORE_BELOW;
    thêm `eligible_late_slots` (L5) và `t_eff`."""

    status: EligibilityStatus
    reasons: list[ReasonCode] = Field(default_factory=list, max_length=1, description="Dừng ở luật đầu tiên không đạt")
    gap: Optional[int] = Field(None, ge=1, description="T_eff − S, chỉ khi SCORE_BELOW")
    eligible_late_slots: list[int] = Field(default_factory=list)
    score: int = Field(..., ge=0, le=100)
    t_eff: int = Field(..., ge=0, le=100)
    slot: int = Field(..., ge=1)

    @model_validator(mode="after")
    def _consistent(self) -> "EligibilityResult":
        if self.status == EligibilityStatus.ELIGIBLE and self.reasons:
            raise ValueError("ELIGIBLE không có mã lý do")
        if self.status != EligibilityStatus.ELIGIBLE and len(self.reasons) != 1:
            raise ValueError("NOT_ELIGIBLE/REVIEW_REQUIRED phải có đúng 1 mã lý do")
        if (self.gap is not None) != (self.reasons == [ReasonCode.SCORE_BELOW]):
            raise ValueError("gap chỉ có và bắt buộc có khi SCORE_BELOW")
        return self


class RedFlag(BaseModel):
    """[AB-mới] Một cờ đỏ của /check (PX-01 §8.1 `red_flags`)."""

    code: RedFlagCode
    message_vi: str
    basis: str = Field(..., description="Điều khoản NĐ 19/2019 hoặc 'luật của dự án'")


# ==============================================================================
# 4. Đầu vào luồng "Kiểm tra dây hụi của bạn" (/check, sổ D-06)  [AB-mới]
#    Dùng chung cho score_from_self_report, red_flags (A), recommend_for_profile (B) và POST /check (C).
#    KHÔNG lưu, KHÔNG ghi log (policy.yaml › check.store_input, log_input).
# ==============================================================================


class CheckGroupInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    contribution: Money = Field(..., gt=0, description="c, VNĐ/kỳ")
    n_slots: int = Field(..., ge=2, le=60)
    period_m: Literal[0.5, 1.0]
    slot: Optional[int] = Field(None, ge=1, description="Kỳ nhận; None = chưa biết → tính theo kỳ 1")
    hui_type: HuiType = Field(HuiType.KHONG_LAI, description="Chỉ loại có trong policy.yaml › check.supported_hui_types được xử lý")
    promised_interest_pct_year: Optional[float] = Field(
        None, ge=0, le=1000, description="Lãi/thưởng chủ hụi hứa (%/năm). Chỉ dùng cho cờ đỏ 1, không đi vào công thức"
    )
    has_written_agreement: bool
    can_view_ledger: bool
    organizer_groups: int = Field(..., ge=1, description="Số dây chủ hụi đang tổ chức, tính cả dây này")

    @model_validator(mode="after")
    def _slot_in_range(self) -> "CheckGroupInput":
        if self.slot is not None and self.slot > self.n_slots:
            raise ValueError("slot phải ≤ n_slots")
        return self


class SelfReportInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    income_month: Money = Field(..., ge=0, description="Thu nhập/tháng, VNĐ")
    debt_payment_month: Money = Field(..., ge=0, description="Nghĩa vụ trả nợ/tháng, VNĐ")
    other_hui_month: Money = Field(0, ge=0, description="Tổng góp các dây khác/tháng, VNĐ")
    n_late_or_missed_bills_12m: int = Field(..., ge=0, le=12)
    n_missed_bills_12m: int = Field(0, ge=0, le=12)
    worst_late_level: Literal["none", "lt30", "d30_60", "gt60"] = "none"
    n_loans_12m: int = Field(0, ge=0)
    income_stability: Literal["stable", "medium", "volatile"]
    wallet_months: int = Field(..., ge=0, description="Số tháng dùng ví → tenure_months")

    @model_validator(mode="after")
    def _missed_le_late(self) -> "SelfReportInput":
        if self.n_missed_bills_12m > self.n_late_or_missed_bills_12m:
            raise ValueError("Số lần không trả phải ≤ tổng số lần trễ hoặc không trả")
        return self


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group: CheckGroupInput
    me: SelfReportInput


# ==============================================================================
# 5. Lược đồ policy.yaml (kiểm tra khi nạp)  [AB-mới]
#    extra="forbid": gõ sai tên khóa là lỗi ngay khi khởi động, không âm thầm dùng giá trị mặc định.
# ==============================================================================


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PolicyMeta(_Strict):
    money_unit: Literal["VND_int"]
    time_unit: Literal["month"]
    probability_range: tuple[float, float]
    random_state: int
    assumed_params: list[str]


class PolicyLabel(_Strict):
    obs_window: tuple[int, int]
    perf_window: tuple[int, int]
    default_consecutive_missed: int = Field(..., ge=1)
    default_days_late_gt: int = Field(..., ge=0)


class PolicyScale(_Strict):
    A: float
    odds0: float = Field(..., gt=0)
    PDO: float = Field(..., gt=0)
    clip: tuple[int, int]
    pd_clamp: float = Field(..., gt=0, lt=0.01)


class PolicyRounding(_Strict):
    method: Literal["half_up"]
    apply_to: list[Literal["score", "threshold", "gap"]]
    feature_points_display: Literal["largest_remainder"]
    money: Literal["floor_int"]


class PolicyCalibration(_Strict):
    method: Literal["platt", "isotonic", "none"]
    fit_on: Literal["valid"]
    isotonic_only_if_valid_n_ge: int


class PolicyBeta(_Strict):
    alpha: float = Field(..., gt=0)
    beta: float = Field(..., gt=0)


class PolicySplit(_Strict):
    train: float
    valid: float
    test: float
    stratify: bool

    @model_validator(mode="after")
    def _sum_one(self) -> "PolicySplit":
        if abs(self.train + self.valid + self.test - 1.0) > 1e-9:
            raise ValueError("train + valid + test phải bằng 1")
        return self


class PolicyPreprocess(_Strict):
    on_time_beta: PolicyBeta
    winsorize_pct: tuple[float, float]
    winsorize_fit_on: Literal["train"]
    burden_ratio_cap: float
    buffer_months_cap: float
    eps_vnd: float = Field(..., gt=0)
    n_bins: tuple[int, int]
    iv_range: tuple[float, float]
    corr_threshold: float
    cv_folds: int
    split: PolicySplit
    calibration: PolicyCalibration
    woe_sign_convention: Literal["good_over_bad"]
    excluded_features: list[str]


class PolicyMaxContribution(_Strict):
    use: Literal["suggestion_only"]
    effective_score_cap: Literal["T_max"]


class PolicyThreshold(_Strict):
    B0: float = Field(..., gt=0)
    LGD: float = Field(..., gt=0, le=1)
    PD_cap: float = Field(..., gt=0, lt=1)
    T_min: int = Field(..., ge=0, le=100)
    T_max: int = Field(..., ge=0, le=100)
    exposure: Literal["worst_slot"]
    last_slot_branch: Literal["pd_cap_then_hazard"]
    listing_rule: Literal["raw_le_T_max"]
    max_contribution: PolicyMaxContribution

    @model_validator(mode="after")
    def _min_lt_max(self) -> "PolicyThreshold":
        if not self.T_min < self.T_max < 100:
            raise ValueError("Cần T_min < T_max < 100 (để mẫu số 100 − T_g của f_qual dương)")
        return self


class PolicyThinFile(_Strict):
    tenure_lt: int
    payment_periods_lt: int
    fallback_when_no_payment_periods: Literal["tenure_only"]
    review_if_T_gt: int


class PolicyEligibility(_Strict):
    rule_order: list[ReasonCode]
    max_active_groups: int = Field(..., ge=1)
    max_burden: float = Field(..., gt=0, le=1)
    burden_boundary_inclusive: bool
    missing_inflow_reason: Literal["AFFORDABILITY"]
    score_boundary_inclusive: bool
    thin_file: PolicyThinFile
    near_miss_gap: int = Field(..., ge=1)
    http_status: dict[str, int]

    @model_validator(mode="after")
    def _order_is_complete(self) -> "PolicyEligibility":
        if self.rule_order != list(ReasonCode):
            raise ValueError("eligibility.rule_order phải đủ 7 mã và đúng thứ tự khai báo trong ReasonCode (D-10)")
        return self


class PolicyQualWeights(_Strict):
    organizer_margin: float
    fill: float


class PolicyFSeg(_Strict):
    laplace_alpha: float = Field(..., gt=0)
    normalize_by_max: bool


class PolicyMMRSim(_Strict):
    same_both: float
    same_one: float
    none: float


class PolicySegments(_Strict):
    k_range: tuple[int, int]
    n_init: int
    bootstrap: int
    ari_min: float
    min_cluster_share: float
    excluded_features: list[str]


class PolicyProfile(_Strict):
    k: int
    thin_profile_max_T: int


class PolicyRecommend(_Strict):
    K: int = Field(..., ge=1)
    mmr_lambda: float = Field(..., ge=0, le=1)
    sigma_amount: float = Field(..., gt=0)
    sigma_duration: float = Field(..., gt=0)
    tau_goal: float = Field(..., gt=0)
    safe_sigmoid_scale: float = Field(..., gt=0)
    qual_weights: PolicyQualWeights
    f_seg: PolicyFSeg
    components: list[Literal["amt", "dur", "goal", "safe", "qual", "seg"]]
    default_weights: dict[str, float]
    weight_grid_step: float
    mmr_similarity: PolicyMMRSim
    reasons_per_item: int
    use_cmax_as_filter: Literal[False]
    segments: PolicySegments
    profile: PolicyProfile

    @model_validator(mode="after")
    def _weights_simplex(self) -> "PolicyRecommend":
        w = self.default_weights
        if set(w) != set(self.components):
            raise ValueError("default_weights phải có đúng các thành phần trong components")
        if any(v < 0 for v in w.values()) or abs(sum(w.values()) - 1.0) > 1e-6:
            raise ValueError("Trọng số phải không âm và tổng bằng 1")
        return self


class PolicyRules(_Strict):
    hui_type: Literal["khong_lai"]
    shares_per_member: Literal[1]
    allowed_period_m: list[float]
    organizer_slot: Literal[1]
    slot_order: Literal["join_order"]
    notify_pot_vnd: int = Field(..., gt=0)
    notify_organizer_groups_ge: int = Field(..., ge=1)
    notify_blocks_listing: Literal[False]
    default_cover: Literal["organizer"]
    platform_covers: Literal[False]
    withdrawal: Literal["terms_only"]
    simulated_money_only: Literal[True]


class PolicyRedFlags(_Strict):
    order: list[RedFlagCode]
    max_interest_pct_year: float = Field(..., gt=0)

    @model_validator(mode="after")
    def _order_is_complete(self) -> "PolicyRedFlags":
        if self.order != list(RedFlagCode):
            raise ValueError("check.red_flags.order phải đủ 6 cờ và đúng thứ tự RedFlagCode")
        return self


class PolicySelfReport(_Strict):
    assumed_periods: int
    days_late_levels: dict[Literal["none", "lt30", "d30_60", "gt60"], int]
    inflow_cv_levels: dict[Literal["stable", "medium", "volatile"], float]
    label_vi: str


class PolicyCheck(_Strict):
    store_input: Literal[False]
    log_input: Literal[False]
    supported_hui_types: list[HuiType] = Field(..., min_length=1)
    unsupported_hui_type_status: int
    red_flags: PolicyRedFlags
    self_report: PolicySelfReport


class PolicyValidation(_Strict):
    auc_min: float
    ece_max: float
    ece_bins: int
    psi_max: float
    ari_min: float
    sign_match_required: float
    default_rate_target: float
    default_rate_tolerance: float
    median_user_eligible_share: tuple[float, float]
    b0_grid_vnd: list[int]
    ndcg_k: int
    eligibility_violations_max: Literal[0]


class PolicyDataSim(_Strict):
    n_users: int
    n_groups: int
    n_months: int
    n_interactions_approx: int
    thin_file_share: float
    missing_inflow_share: float
    outlier_share: float
    contribution_levels: list[int]
    n_slots_levels: list[int]
    period_levels: list[float]


class PolicyConfig(_Strict):
    """Toàn bộ policy.yaml. Nạp qua huiscore.config.load_policy()."""

    version: str
    date: str
    agreement_version: str
    meta: PolicyMeta
    label: PolicyLabel
    scale: PolicyScale
    rounding: PolicyRounding
    preprocess: PolicyPreprocess
    threshold: PolicyThreshold
    eligibility: PolicyEligibility
    recommend: PolicyRecommend
    rules: PolicyRules
    check: PolicyCheck
    validation: PolicyValidation
    data_sim: PolicyDataSim
