"""
MoMo Hụi Marketplace — Hợp đồng dữ liệu Pydantic (Phase 1 · Bước 1.2).
Quy ước: tiền tính bằng VNĐ (số nguyên), thời gian tính bằng tháng.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ==============================================================================
# 1. Năm bảng dữ liệu mô phỏng (data/raw/*.parquet)
# ==============================================================================


class UserRecord(BaseModel):
    user_id: int = Field(..., ge=1, le=5000)
    tenure_months: int = Field(..., ge=0)
    ekyc_level: int = Field(..., ge=1, le=3)
    inflow_month_avg: Optional[int] = Field(None, ge=0, description="VNĐ/tháng; None nếu thiếu")
    obligations_month: int = Field(..., ge=0, description="VNĐ/tháng")
    balance_avg: int = Field(..., ge=0, description="VNĐ")
    archetype: str = Field(..., description="Nhãn ẩn dùng để kiểm định logic sinh, không đưa vào model")


class PaymentMonthlyRecord(BaseModel):
    user_id: int = Field(..., ge=1, le=5000)
    month: int = Field(..., ge=1, le=24)
    due_amount: int = Field(..., ge=0, description="VNĐ")
    paid_amount: int = Field(..., ge=0, description="VNĐ")
    days_late: int = Field(..., ge=0)
    status: Literal["on_time", "late", "missed"]
    inflow_month: Optional[int] = Field(None, ge=0, description="VNĐ thu nhập trong tháng (tính inflow_cv)")


class UserPrefRecord(BaseModel):
    user_id: int = Field(..., ge=1, le=5000)
    pref_contribution: int = Field(..., gt=0, description="VNĐ/kỳ")
    pref_duration_m: float = Field(..., gt=0, description="Tháng")
    goal: Literal["tích lũy", "cần vốn", "linh hoạt"]
    goal_horizon_m: int = Field(..., gt=0, description="Tháng")
    max_contribution: int = Field(..., gt=0, description="VNĐ/kỳ")


class HuiGroupRecord(BaseModel):
    group_id: int = Field(..., ge=1)
    contribution: int = Field(..., gt=0, description="c_g (VNĐ/kỳ)")
    n_slots: int = Field(..., ge=2, description="N_g (số phần = số kỳ)")
    period_m: float = Field(..., gt=0, description="p_g (tháng/kỳ: 0.5 hoặc 1.0)")
    filled: int = Field(..., ge=0)
    status: Literal["open", "closed", "full"]
    organizer_id: int = Field(..., ge=1, le=5000)
    start_month: int = Field(..., ge=1)


class InteractionRecord(BaseModel):
    user_id: int = Field(..., ge=1, le=5000)
    group_id: int = Field(..., ge=1)
    event: Literal["view", "save", "join"]
    ts: int = Field(..., ge=0)


# ==============================================================================
# 2. Hai bảng sinh lúc chạy app (SQLite — P1, P3)
# ==============================================================================


class MembershipRecord(BaseModel):
    user_id: int = Field(..., ge=1)
    group_id: int = Field(..., ge=1)
    slot_k: int = Field(..., ge=1)
    agreement_version: str
    joined_at: datetime
    status: Literal["active", "defaulted", "completed"]


class LedgerRecord(BaseModel):
    group_id: int = Field(..., ge=1)
    period: int = Field(..., ge=1)
    user_id: int = Field(..., ge=1)
    type: Literal["contribute", "payout", "cover_by_organizer"]
    amount: int = Field(..., ge=0, description="VNĐ")
    date: datetime


# ==============================================================================
# 3. Hợp đồng output của Thuật toán A (huiscore/ & API)
# ==============================================================================


class ScoreResponse(BaseModel):
    user_id: int
    pd_12m: float = Field(..., ge=0.0, le=1.0)
    score: int = Field(..., ge=0, le=100)
    score_raw: float
    thin_file: bool
    feature_points: dict[str, float]
    reason_codes: list[str]


class ThresholdResponse(BaseModel):
    ead: int = Field(..., ge=0)
    pd_max_lifetime: float = Field(..., ge=0.0, le=1.0)
    hazard_monthly: float = Field(..., ge=0.0, le=1.0)
    pd_max_12m: float = Field(..., ge=0.0, le=1.0)
    threshold_raw: float
    threshold: int = Field(..., ge=0, le=100)
    can_list: bool
    notify_required: bool


class EligibilityResponse(BaseModel):
    user_id: int
    group_id: int
    slot: int = Field(..., ge=1)
    status: Literal["ELIGIBLE", "NOT_ELIGIBLE", "REVIEW_REQUIRED"]
    reasons: list[str]
    gap: int = Field(..., ge=0)
    score: int = Field(..., ge=0, le=100)
    threshold: int = Field(..., ge=0, le=100)
