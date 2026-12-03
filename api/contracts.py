"""Interface chữ ký hàm khóa giữa C với A (huiscore/) và B (huirec/).

Lộ trình v2, Bước 1.4: score(uid), threshold(c, N, p, slot=None), eligibility(uid, gid, slot=None), recommend(uid, k);
sổ D-06 bổ sung score_from_self_report, red_flags (A) và recommend_for_profile (B) cho POST /check.
Đến Bước 5.5, api/main.py chỉ thay implementation fixtures bằng engine thật; schema không đổi.
Hợp đồng công thức đã có từ Phase 1 (gọi trực tiếp, không qua Protocol): huiscore.threshold, huiscore.eligibility_rules,
huiscore.red_flags, huiscore.rounding.
"""

from typing import Optional, Protocol, runtime_checkable

from api.schemas import (
    EligibilityResponse,
    RecommendationResponse,
    ScoreResponse,
    ThresholdPreviewResponse,
)


@runtime_checkable
class RiskEngineProtocol(Protocol):
    """Hợp đồng Thành viên A (gói huiscore/) cần cung cấp ở Bước 3.6 & 3.8."""

    def score(self, user_id: int) -> ScoreResponse: ...

    def threshold(
        self,
        contribution: int,
        n_slots: int,
        period_m: float,
        slot: Optional[int] = None,
        organizer_id: Optional[int] = None,
    ) -> ThresholdPreviewResponse:
        """slot=None → trả T_g và toàn bộ T_{g,k}; organizer_id dùng cho luật L4 và P2."""
        ...

    def eligibility(
        self,
        user_id: int,
        group_id: int,
        slot: Optional[int] = None,
    ) -> EligibilityResponse: ...


@runtime_checkable
class RecEngineProtocol(Protocol):
    """Hợp đồng Thành viên B (gói huirec/) cần cung cấp ở Bước 4.7.
    Bất biến bắt buộc: mọi phần tử trong recommendations phải có E(u, g) == ELIGIBLE.
    """

    def recommend(self, user_id: int, k: int = 5) -> RecommendationResponse: ...
