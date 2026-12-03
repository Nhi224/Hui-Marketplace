"""Pydantic models của lớp API cho 13 endpoint (Lộ trình Bước 1.4, sổ D-06). Đổi field = đổi hợp đồng với web/, A và B.

Enum dùng chung KHÔNG khai báo ở đây: import từ models.py (một nguồn sự thật, ARCH-00 §5.4; HANDOVER C-08).
Lớp engine (models.*Result) do A, B sở hữu; file này chỉ bọc lại cho API.
"""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from models import (  # noqa: F401  (re-export để web/test import một chỗ)
    EligibilityStatus,
    GroupStatus,
    HuiType,
    LedgerEntryType,
    MembershipStatus,
    ReasonCode,
    RedFlagCode,
)

# Giới hạn KỸ THUẬT của API (không phải tham số chính sách; khớp models.CheckGroupInput.n_slots ≤ 60). HANDOVER C-13.
API_MAX_SLOTS = 60
# Giới hạn KỸ THUẬT: số dây tối đa một lần gọi /recommendations (K chính sách đọc từ policy.yaml › recommend.K).
API_MAX_K = 10


# ---------------- Lỗi thống nhất (QĐ-L3-1 = A; HANDOVER C-07) ----------------
class ErrorDetail(BaseModel):
    code: str
    message_vi: str
    reasons: List[ReasonCode] = []


class ErrorResponse(BaseModel):
    detail: ErrorDetail
    request_id: str


# ---------------- Điểm (A1) ----------------
class FeatureContribution(BaseModel):
    feature: str
    label_vi: str
    value_display: str
    points: float
    points_display: int = Field(..., description="Số nguyên phân bổ phần dư lớn nhất; tổng = score (QĐ-L2-5). Giao diện chỉ hiển thị trường này")
    max_points: float
    direction: str = Field(..., pattern="^(positive|neutral|negative)$")


class ScoreTip(BaseModel):
    action_vi: str
    delta_points: int


class ScoreResponse(BaseModel):
    user_id: int
    name: str
    persona_label: str
    score: int = Field(..., ge=0, le=100)
    pd_12m: float = Field(..., ge=0.0, le=1.0)
    thin_file: bool
    segment: str
    inflow_month_avg: Optional[int] = None
    obligations_month: int
    tenure_months: int
    n_payment_periods: Optional[int] = None
    active_groups: int
    feature_breakdown: List[FeatureContribution]
    reason_codes: List[str] = Field(..., max_length=3, description="Mã máy: đặc trưng mất nhiều điểm nhất (HANDOVER C-09)")
    reason_messages_vi: List[str] = Field(default_factory=list, max_length=3, description="Câu tiếng Việt cho người dùng")
    improvement_tips: List[ScoreTip] = []


# ---------------- Eligibility (L6, D-10) ----------------
class EligibilityResponse(BaseModel):
    user_id: int
    group_id: int
    slot: int = Field(..., ge=1, description="Kỳ được đánh giá (không chọn kỳ → kỳ 1, T_eff = T_g)")
    status: EligibilityStatus
    reasons: List[ReasonCode] = Field(default_factory=list, max_length=1)
    reason_messages_vi: List[str] = []
    score: int
    threshold: int = Field(..., description="T_eff tại kỳ được đánh giá")
    gap: Optional[int] = Field(None, description="T_eff − S, chỉ có khi SCORE_BELOW")
    eligible_late_slots: List[int] = []


class SlotThreshold(BaseModel):
    slot_k: int
    ead: int
    threshold: int
    is_taken: bool = False
    is_eligible_for_user: Optional[bool] = None


class GroupSummary(BaseModel):
    group_id: int
    name: str
    contribution: int
    n_slots: int
    period_m: float
    duration_m: float
    pot: int
    ead: int
    filled: int
    status: GroupStatus
    organizer_id: int
    organizer_name: str
    organizer_score: int
    t_raw: float
    threshold: int
    can_list: bool
    notify_required: bool
    notify_reasons: List[str] = []
    eligibility: Optional[EligibilityResponse] = None


class GroupDetailResponse(GroupSummary):
    threshold_explanation_vi: str
    slot_thresholds: List[SlotThreshold]
    role_disclaimer_vi: str = (
        "MoMo chỉ là nền tảng công nghệ cung cấp điểm tin cậy và sổ hụi điện tử; "
        "không làm chủ hụi, không thu giữ tiền và không bồi hoàn thay thành viên."
    )


class AgreementResponse(BaseModel):
    group_id: int
    agreement_version: str
    title: str
    organizer_name: str
    summary_terms: List[str]
    default_handling_clause: str
    withdrawal_clause: str
    platform_disclaimer: str


class LedgerEntry(BaseModel):
    id: int
    group_id: int
    period: int
    user_id: int
    user_name: str
    type: LedgerEntryType
    amount: int
    date: str
    note: Optional[str] = None


class LedgerResponse(BaseModel):
    group_id: int
    group_name: str
    pot_per_period: int
    entries: List[LedgerEntry]
    is_balanced: bool


# ---------------- Đề xuất (Thuật toán B) ----------------
class RecommendedGroup(BaseModel):
    group: GroupSummary
    fit_score: float = Field(..., ge=0.0, le=1.0)
    reasons_vi: List[str] = Field(..., min_length=2, max_length=2, description="Đúng 2 lý do (policy › recommend.reasons_per_item; C-10)")


class NearMissGroup(BaseModel):
    group: GroupSummary
    gap: int
    earliest_eligible_slot: Optional[int] = None
    earliest_eligible_threshold: Optional[int] = None
    tip_vi: str


class RecommendationResponse(BaseModel):
    user_id: int
    segment: str
    recommendations: List[RecommendedGroup]
    near_miss: List[NearMissGroup] = []


# ---------------- Tham gia (P1) ----------------
class JoinGroupRequest(BaseModel):
    user_id: int
    slot_k: Optional[int] = Field(None, ge=1)
    agreement_version: str
    accepted_agreement: bool


class JoinGroupResponse(BaseModel):
    success: bool
    group_id: int
    user_id: int
    slot_k: int
    agreement_version: str
    status: MembershipStatus
    joined_at: datetime
    message_vi: str


# ---------------- Tạo dây (A3, L4, L7, P2) ----------------
class ThresholdPreviewRequest(BaseModel):
    contribution: int = Field(..., gt=0)
    n_slots: int = Field(..., ge=2, le=API_MAX_SLOTS)
    period_m: float = Field(..., description="Chỉ nhận giá trị trong policy.yaml › rules.allowed_period_m")
    organizer_id: Optional[int] = None


class ThresholdPreviewResponse(BaseModel):
    contribution: int
    n_slots: int
    period_m: float
    duration_m: float
    pot: int
    ead: int
    pd_max_12m: float
    t_raw: float
    threshold: int
    can_list: bool
    block_reason_vi: Optional[str] = None
    max_contribution_suggested: int = Field(..., description="c_max — CHỈ là gợi ý, không chặn (D-10)")
    notify_required: bool
    notify_reasons: List[str] = []
    explanation_vi: str
    slot_thresholds: List[SlotThreshold]


# ---------------- Demo (P3) ----------------
class SimulateDefaultRequest(BaseModel):
    group_id: int
    defaulting_user_id: int
    period: int = 2


class SimulateDefaultResponse(BaseModel):
    success: bool
    group_id: int
    defaulting_user_id: int
    new_member_status: MembershipStatus
    organizer_cover_amount: int
    message_vi: str
    ledger: LedgerResponse


class ResetDemoResponse(BaseModel):
    success: bool
    message_vi: str


class HealthResponse(BaseModel):
    status: str
    engine_mode: str
    policy_version: str


# ---------------- POST /check — "Kiểm tra dây hụi của bạn" (sổ D-06, PRD §6; HANDOVER C-06) ----------------
# Request: models.CheckRequest (AB sở hữu). Không lưu, không ghi log nội dung (policy.yaml › check).
class CheckFlagOut(BaseModel):
    code: RedFlagCode
    message_vi: str
    basis: str = Field(..., description="'NĐ 19/2019, Điều …' hoặc 'Luật của dự án'")


class SaferGroupOut(BaseModel):
    group: GroupSummary
    reasons_vi: List[str] = Field(..., min_length=2, max_length=2)


class CheckResponse(BaseModel):
    ead: int = Field(..., description="EAD tại kỳ đã chọn (kỳ 1 nếu chưa biết)")
    t_raw: float = Field(..., description="T_raw tại kỳ đó, 2 chữ số thập phân")
    threshold: int = Field(..., description="T_eff tại kỳ đó")
    threshold_g: int = Field(..., description="T_g (kỳ 1)")
    t_by_slot: List[SlotThreshold]
    can_list: bool = Field(..., description="T_raw kỳ 1 ≤ T_max (L7)")
    self_score: int
    self_score_label_vi: str
    gap: Optional[int] = Field(None, description="T_eff − self_score nếu > 0")
    burden_ratio: Optional[float] = Field(None, description="(nợ + hụi khác + c/p) / thu nhập; None nếu thu nhập = 0")
    burden_cap: float
    c_max: int = Field(..., description="max_contribution(self_score, N, p) — chỉ là gợi ý")
    flags: List[CheckFlagOut]
    safer_groups: List[SaferGroupOut] = Field(..., max_length=3)
    disclaimer_vi: str
    stored: Literal[False] = False
