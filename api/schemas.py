"""Pydantic models chuẩn cho 12 endpoint (Resources: Bước 1.4). Đổi field = đổi hợp đồng với web/, A và B."""

from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class EligibilityStatus(str, Enum):
    ELIGIBLE = "ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    REVIEW_REQUIRED = "REVIEW_REQUIRED"


class ReasonCode(str, Enum):
    CLOSED = "CLOSED"
    FULL = "FULL"
    ALREADY_JOINED = "ALREADY_JOINED"
    MAX_GROUPS = "MAX_GROUPS"
    AFFORDABILITY = "AFFORDABILITY"
    THIN_FILE = "THIN_FILE"
    SCORE_BELOW = "SCORE_BELOW"


class GroupStatus(str, Enum):
    OPEN = "open"
    FULL = "full"
    CLOSED = "closed"


class LedgerEntryType(str, Enum):
    CONTRIBUTE = "contribute"
    PAYOUT = "payout"
    COVER_BY_ORGANIZER = "cover_by_organizer"


class MembershipStatus(str, Enum):
    ACTIVE = "active"
    DEFAULTED = "defaulted"
    COMPLETED = "completed"


class FeatureContribution(BaseModel):
    feature: str
    label_vi: str
    value_display: str
    points: float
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
    inflow_month_avg: int
    obligations_month: int
    active_groups: int
    feature_breakdown: List[FeatureContribution]
    reason_codes: List[str] = Field(..., max_length=3)
    improvement_tips: List[ScoreTip] = []


class EligibilityResponse(BaseModel):
    user_id: int
    group_id: int
    slot: Optional[int] = None
    status: EligibilityStatus
    reasons: List[ReasonCode] = []
    reason_messages_vi: List[str] = []
    score: int
    threshold: int
    gap: int = 0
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


class RecommendedGroup(BaseModel):
    group: GroupSummary
    fit_score: float = Field(..., ge=0.0, le=1.0)
    reasons_vi: List[str] = Field(..., min_length=1, max_length=2)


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


class JoinGroupRequest(BaseModel):
    user_id: int
    slot_k: Optional[int] = None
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


class ThresholdPreviewRequest(BaseModel):
    contribution: int = Field(..., gt=0)
    n_slots: int = Field(..., ge=2, le=36)
    period_m: float = Field(..., description="0.5 hoặc 1.0 tháng")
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
    max_contribution_suggested: int
    notify_required: bool
    notify_reasons: List[str] = []
    explanation_vi: str
    slot_thresholds: List[SlotThreshold]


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
