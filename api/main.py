"""FastAPI app — 13 endpoint, chạy trên fixtures (engine_mode="fixtures"). Bước 5.5 chỉ đổi engine, không đổi schema.

Căn cứ: Lộ trình v2 (Bước 1.3, 1.4, 1.8), Mô hình toán PATCHED (§3.6, §4, §5), sổ dự án D-06, D-10,
PRD.md §4–6, PHASE_LOGS/PHASE_1/HANDOVER_AB_TO_C.md (C-01 … C-17).

Nguyên tắc (PX-02 §1, §7.3): lớp API KHÔNG tự cài công thức. Điểm, ngưỡng, c_max, Eligibility, cờ đỏ đều gọi
hàm của huiscore (hợp đồng công thức của A); tham số đọc từ policy.yaml qua huiscore.config.load_policy().
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from api.db import get_conn, init_db, reset_demo_db
from api.schemas import (
    API_MAX_K,
    AgreementResponse,
    CheckFlagOut,
    CheckResponse,
    EligibilityResponse,
    EligibilityStatus,
    FeatureContribution,
    GroupDetailResponse,
    GroupStatus,
    GroupSummary,
    HealthResponse,
    HuiType,
    JoinGroupRequest,
    JoinGroupResponse,
    LedgerEntry,
    LedgerEntryType,
    LedgerResponse,
    MembershipStatus,
    NearMissGroup,
    ReasonCode,
    RecommendationResponse,
    RecommendedGroup,
    ResetDemoResponse,
    SaferGroupOut,
    ScoreResponse,
    SimulateDefaultRequest,
    SimulateDefaultResponse,
    SlotThreshold,
    ThresholdPreviewRequest,
    ThresholdPreviewResponse,
)
from huiscore import threshold as TH
from huiscore.config import load_policy
from huiscore.eligibility_rules import burden_ratio_after_join, decide
from huiscore.red_flags import red_flags
from huiscore.rounding import largest_remainder
from models import CheckRequest, EligibilityInput, SelfReportInput

log = logging.getLogger("hui.api")

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"

P = load_policy()  # đã kiểm lược đồ (models.PolicyConfig); sai khóa → lỗi ngay khi khởi động
POLICY = P  # tên cũ, giữ cho script/test cũ
EL = P["eligibility"]

USERS_MAP = {
    u["user_id"]: u for u in json.loads((FIXTURES_DIR / "users_scores.json").read_text(encoding="utf-8"))
}
GROUPS_MAP = {
    g["group_id"]: g for g in json.loads((FIXTURES_DIR / "groups.json").read_text(encoding="utf-8"))
}
CHECK_SAMPLES = json.loads((FIXTURES_DIR / "check_samples.json").read_text(encoding="utf-8"))["samples"]

DISCLAIMER_VI = "Không phải tư vấn pháp lý hay tài chính; điểm không phải điểm tín dụng chính thức."
UNSUPPORTED_HUI_VI = "Hiện ứng dụng chỉ phân tích hụi không lãi. Hụi có lãi sẽ được hỗ trợ sau."


def _dec(x: float, places: str) -> float:
    """Làm tròn HIỂN THỊ (nửa lên) cho số thực như t_raw (2 chữ số), tỷ lệ (4 chữ số). Không dùng cho điểm/ngưỡng."""
    return float(Decimal(repr(float(x))).quantize(Decimal(places), rounding=ROUND_HALF_UP))


def r2(x: float) -> float:
    return _dec(x, "0.01")


def r4(x: float) -> float:
    return _dec(x, "0.0001")


# ==================== Lỗi thống nhất (QĐ-L3-1 = A; HANDOVER C-07) ====================
class ApiError(Exception):
    """Lỗi nghiệp vụ. `code`: 7 ReasonCode cho Eligibility; còn lại NOT_FOUND, VALIDATION_ERROR, AGREEMENT_REQUIRED,
    SLOT_TAKEN, UNSUPPORTED_HUI_TYPE, DEMO_STATE_CONFLICT, INTERNAL_ERROR."""

    def __init__(self, status_code: int, code: str, message_vi: str, reasons: Optional[List[ReasonCode]] = None):
        super().__init__(message_vi)
        self.status_code, self.code, self.message_vi = status_code, code, message_vi
        self.reasons = list(reasons or [])


def _request_id(request: Request) -> str:
    rid = getattr(request.state, "request_id", None)
    if rid is None:
        rid = uuid.uuid4().hex
        request.state.request_id = rid
    return rid


def _error(request: Request, status_code: int, code: str, message_vi: str, reasons=()) -> JSONResponse:
    rid = _request_id(request)
    body = {
        "detail": {"code": code, "message_vi": message_vi, "reasons": [ReasonCode(r).value for r in reasons]},
        "request_id": rid,
    }
    return JSONResponse(status_code=status_code, content=body, headers={"X-Request-ID": rid})


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM memberships").fetchone()[0]
    if count == 0:
        reset_demo_db()
    yield


app = FastAPI(title="MoMo Hụi Marketplace API", version="1.1.0", lifespan=lifespan)

# CORS (PX-02 §10; HANDOVER C-14): chỉ liệt kê origin. Thêm domain Vercel qua biến môi trường HUI_CORS_ORIGINS
# (phân tách bằng dấu phẩy). Không dùng "*" cùng allow_credentials.
CORS_ORIGINS = [o.strip() for o in os.environ.get("HUI_CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["X-Request-ID"],
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Sinh request_id (uuid4) cho mọi yêu cầu, trả trong header X-Request-ID.
    Log chỉ ghi request_id, phương thức, đường dẫn, mã trạng thái — KHÔNG ghi body (bắt buộc với /check)."""
    rid = _request_id(request)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    log.info("request_id=%s %s %s -> %s", rid, request.method, request.url.path, response.status_code)
    return response


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return _error(request, exc.status_code, exc.code, exc.message_vi, exc.reasons)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    code = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}.get(exc.status_code, f"HTTP_{exc.status_code}")
    msg = {404: "Không tìm thấy đường dẫn.", 405: "Phương thức không được hỗ trợ."}.get(exc.status_code, "Yêu cầu không hợp lệ.")
    return _error(request, exc.status_code, code, msg)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    # Không đưa giá trị người dùng nhập vào phản hồi hay log (riêng tư /check). Chỉ nêu tên trường lỗi.
    fields = sorted({".".join(str(x) for x in e.get("loc", ()) if x != "body") for e in exc.errors()})
    msg = "Dữ liệu gửi lên không hợp lệ" + (f" (trường: {', '.join(f for f in fields if f)})." if fields else ".")
    return _error(request, 422, "VALIDATION_ERROR", msg)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    log.error("request_id=%s unhandled %s on %s %s", _request_id(request), type(exc).__name__, request.method, request.url.path)
    return _error(request, 500, "INTERNAL_ERROR", "Lỗi hệ thống, vui lòng thử lại.")


# ==================== Tra cứu fixtures + SQLite ====================
def _user(user_id: int) -> dict:
    if user_id not in USERS_MAP:
        raise ApiError(404, "NOT_FOUND", "Không tìm thấy người dùng.")
    return USERS_MAP[user_id]


def _group(group_id: int) -> dict:
    if group_id not in GROUPS_MAP:
        raise ApiError(404, "NOT_FOUND", "Không tìm thấy dây hụi.")
    return GROUPS_MAP[group_id]


def _taken_slots(conn: sqlite3.Connection, g: dict) -> set:
    rows = conn.execute("SELECT slot_k FROM memberships WHERE group_id = ?", (g["group_id"],)).fetchall()
    return set(g["taken_slots"]) | {r["slot_k"] for r in rows}


def _active_memberships(conn: sqlite3.Connection, user_id: int) -> List[int]:
    rows = conn.execute(
        "SELECT group_id FROM memberships WHERE user_id = ? AND status = 'active'", (user_id,)
    ).fetchall()
    return [r["group_id"] for r in rows]


def _monthly(g: dict) -> float:
    """Góp quy về tháng c/p (p = 0,5 → 2c)."""
    return g["contribution"] / g["period_m"]


def organizer_group_count(organizer_id: int) -> int:
    return sum(1 for g in GROUPS_MAP.values() if g["organizer_id"] == organizer_id)


def notify_reasons(pot: int, organizer_groups: int) -> List[str]:
    """Luật P2: nhắc thông báo UBND cấp xã, không chặn niêm yết. Ngưỡng đọc từ policy.yaml › rules."""
    R = P["rules"]
    reasons = []
    if pot >= R["notify_pot_vnd"]:
        reasons.append(
            f"Bát hụi một kỳ đạt {pot:,} đ (>= {R['notify_pot_vnd'] // 1_000_000} triệu): Chủ hụi cần thông báo bằng văn bản "
            "cho UBND cấp xã (NĐ 19/2019, Điều 14)."
        )
    if organizer_groups >= R["notify_organizer_groups_ge"]:
        reasons.append(
            f"Chủ hụi đang tổ chức {organizer_groups} dây hụi (>= {R['notify_organizer_groups_ge']} dây): Cần thông báo bằng văn bản "
            "cho UBND cấp xã (NĐ 19/2019, Điều 14)."
        )
    return reasons


def listing_check(t_raw: float, threshold: int, organizer_score: Optional[int], listable: bool) -> Optional[str]:
    """L7: chặn khi T_raw kỳ 1 > T_max (listable do huiscore.threshold.can_list tính). L4: chủ hụi nhận kỳ 1 nên cần S_o ≥ T_g."""
    t_max = P["threshold"]["T_max"]
    if not listable:
        return (
            f"Ngưỡng rủi ro thô ({r2(t_raw):.2f}) vượt trần niêm yết {t_max} (Luật L7). "
            "Vui lòng giảm mức góp hoặc rút ngắn số kỳ."
        )
    if organizer_score is not None and organizer_score < threshold:
        return (
            f"Chủ hụi nhận kỳ 1 nên cần tối thiểu {threshold} điểm, hiện có {organizer_score} điểm (Luật L4). "
            "Vui lòng giảm mức góp hoặc số kỳ."
        )
    return None


# ==================== Eligibility: gọi bảng quyết định của AB (D-10; HANDOVER C-04) ====================
def _eligibility_input(user_id: int, u: dict, g: dict, slot: Optional[int], conn: sqlite3.Connection) -> EligibilityInput:
    joined = conn.execute(
        "SELECT 1 FROM memberships WHERE user_id = ? AND group_id = ?", (user_id, g["group_id"])
    ).fetchone() is not None
    taken = _taken_slots(conn, g)
    active_ids = _active_memberships(conn, user_id)
    active_hui = sum(_monthly(GROUPS_MAP[gid]) for gid in active_ids if gid in GROUPS_MAP)
    return EligibilityInput(
        score=u["score"],
        group_status=GroupStatus(g["status"]),
        contribution=g["contribution"],
        n_slots=g["n_slots"],
        period_m=g["period_m"],
        slot=slot,
        taken_slots=sorted(taken),
        is_member=joined or user_id == g["organizer_id"],  # L4: chủ hụi đã giữ kỳ 1
        active_groups=len(active_ids),
        obligations_month=u["obligations_month"],
        active_hui_monthly=int(active_hui),
        inflow_month_avg=u.get("inflow_month_avg"),
        tenure_months=u["tenure_months"],
        n_payment_periods=u.get("n_payment_periods"),
    )


def _reason_message_vi(code: Optional[ReasonCode], inp: EligibilityInput, user_id: int, g: dict, t_eff: int,
                       gap: Optional[int], late: List[int], slot: int) -> str:
    """Câu tiếng Việt cho từng mã (C viết). Mã máy vẫn là `reasons`."""
    cap_pct = f"{EL['max_burden'] * 100:.0f}%"
    if code is None:
        return f"Đủ điều kiện tham gia dây hụi này ở kỳ nhận số {slot} (ngưỡng {t_eff} điểm)."
    if code is ReasonCode.CLOSED:
        return "Dây hụi đã đóng."
    if code is ReasonCode.ALREADY_JOINED:
        if user_id == g["organizer_id"]:
            return "Bạn là chủ hụi của dây này và đã giữ kỳ nhận số 1."
        return "Bạn đã tham gia dây hụi này."
    if code is ReasonCode.FULL:
        return "Dây hụi hoặc kỳ nhận này đã đủ người."
    if code is ReasonCode.MAX_GROUPS:
        return f"Bạn đã tham gia tối đa {EL['max_active_groups']} dây hụi cùng lúc."
    if code is ReasonCode.AFFORDABILITY:
        ratio = burden_ratio_after_join(inp)
        if ratio is None:
            return f"Chưa có thông tin thu nhập nên chưa xác nhận được gánh nặng tài chính trong mức an toàn {cap_pct}."
        return f"Tổng nghĩa vụ sau khi tham gia chiếm {ratio * 100:.1f}% dòng tiền, vượt trần an toàn {cap_pct}."
    if code is ReasonCode.SCORE_BELOW:
        msg = f"Còn thiếu {gap} điểm để đạt ngưỡng {t_eff}."
        later = [k for k in late if k > slot]
        if later:
            msg += f" Bạn vẫn đủ điều kiện nếu chọn nhận từ kỳ {later[0]} trở đi."
        return msg
    tf = EL["thin_file"]
    return (
        f"Hồ sơ mới (dưới {tf['tenure_lt']} tháng hoặc dưới {tf['payment_periods_lt']} kỳ thanh toán) cần xem xét bổ sung "
        f"với dây có ngưỡng trên {tf['review_if_T_gt']} điểm."
    )


def _evaluate_eligibility(user_id: int, group_id: int, slot: Optional[int] = None) -> EligibilityResponse:
    u, g = _user(user_id), _group(group_id)
    if slot is not None and not (1 <= slot <= g["n_slots"]):
        raise ApiError(422, "VALIDATION_ERROR", "Kỳ nhận không hợp lệ.")
    with get_conn() as conn:
        inp = _eligibility_input(user_id, u, g, slot, conn)
    res = decide(inp, P)
    code = res.reasons[0] if res.reasons else None
    return EligibilityResponse(
        user_id=user_id, group_id=group_id, slot=res.slot, status=res.status, reasons=res.reasons,
        reason_messages_vi=[_reason_message_vi(code, inp, user_id, g, res.t_eff, res.gap, res.eligible_late_slots, res.slot)],
        score=res.score, threshold=res.t_eff, gap=res.gap, eligible_late_slots=res.eligible_late_slots,
    )


def _to_group_summary(g: dict, user_id: Optional[int] = None) -> GroupSummary:
    with get_conn() as conn:
        filled = len(_taken_slots(conn, g))
    status = GroupStatus.FULL if filled >= g["n_slots"] else GroupStatus(g["status"])
    elig = _evaluate_eligibility(user_id, g["group_id"]) if user_id is not None else None
    fields = {k: g[k] for k in GroupSummary.model_fields if k in g and k not in ("filled", "status")}
    return GroupSummary(**fields, filled=filled, status=status, eligibility=elig)


def _slot_items(c: int, n: int, p: float) -> List[SlotThreshold]:
    return [
        SlotThreshold(slot_k=d.slot, ead=d.ead, threshold=d.threshold)
        for d in (TH.threshold_detail(c, n, p, k, P) for k in range(1, n + 1))
    ]


# ==================== 13 ENDPOINT (Bước 1.4 + sổ D-06) ====================

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", engine_mode="fixtures", policy_version=P["version"])


@app.get("/users/{user_id}/score", response_model=ScoreResponse)
def get_user_score(user_id: int):
    u = _user(user_id)
    with get_conn() as conn:
        active = len(_active_memberships(conn, user_id))
    fb = u["feature_breakdown"]
    display = largest_remainder([f["points"] for f in fb], u["score"])  # QĐ-L2-5: tổng = score
    breakdown = [FeatureContribution(**f, points_display=d) for f, d in zip(fb, display)]
    losses = sorted(
        ((f["max_points"] - f["points"], i, f["feature"]) for i, f in enumerate(fb) if f["max_points"] - f["points"] > 0),
        key=lambda x: (-x[0], x[1]),
    )
    base = {k: v for k, v in u.items() if k not in ("feature_breakdown", "active_groups", "reason_codes")}
    return ScoreResponse(**base, active_groups=active, feature_breakdown=breakdown, reason_codes=[x[2] for x in losses[:3]])


@app.get("/groups", response_model=List[GroupSummary])
def list_groups(
    user_id: Optional[int] = Query(None),
    min_c: Optional[int] = Query(None, description="Mức góp tối thiểu (VNĐ/kỳ)"),
    max_c: Optional[int] = Query(None, description="Mức góp tối đa (VNĐ/kỳ). Khác hàm c_max của mô hình"),
    max_months: Optional[float] = Query(None, description="Thời hạn tối đa (tháng)"),
    only_eligible: bool = Query(False),
):
    results = []
    for g in GROUPS_MAP.values():
        if min_c is not None and g["contribution"] < min_c:
            continue
        if max_c is not None and g["contribution"] > max_c:
            continue
        if max_months is not None and g["duration_m"] > max_months:
            continue
        summary = _to_group_summary(g, user_id)
        if only_eligible and summary.eligibility and summary.eligibility.status != EligibilityStatus.ELIGIBLE:
            continue
        results.append(summary)
    return results


@app.get("/groups/{group_id}", response_model=GroupDetailResponse)
def get_group_detail(group_id: int, user_id: Optional[int] = Query(None)):
    g = _group(group_id)
    summary = _to_group_summary(g, user_id)
    with get_conn() as conn:
        taken_slots = _taken_slots(conn, g)

    slot_items = []
    for item in _slot_items(g["contribution"], g["n_slots"], g["period_m"]):
        item.is_taken = item.slot_k in taken_slots
        if user_id is not None and not item.is_taken:
            item.is_eligible_for_user = (
                _evaluate_eligibility(user_id, group_id, slot=item.slot_k).status == EligibilityStatus.ELIGIBLE
            )
        slot_items.append(item)

    explanation = (
        f"Dây này cần tối thiểu {g['threshold']} điểm vì người nhận sớm nhất có thể còn nợ "
        f"{g['ead']:,} đ; ngưỡng giảm dần nếu bạn chọn nhận ở các kỳ muộn hơn."
    )
    return GroupDetailResponse(**summary.model_dump(), threshold_explanation_vi=explanation, slot_thresholds=slot_items)


@app.get("/eligibility", response_model=EligibilityResponse)
def check_eligibility(user_id: int, group_id: int, slot: Optional[int] = None):
    return _evaluate_eligibility(user_id, group_id, slot)


@app.get("/groups/{group_id}/agreement", response_model=AgreementResponse)
def get_agreement(group_id: int):
    g = _group(group_id)
    return AgreementResponse(
        group_id=group_id,
        agreement_version=P["agreement_version"],
        title=f"Thỏa thuận tham gia {g['name']} (Hụi không lãi)",
        organizer_name=g["organizer_name"],
        summary_terms=[
            f"Cấu trúc dây: {g['n_slots']} phần = {g['n_slots']} kỳ, mỗi kỳ {g['period_m']} tháng; "
            "mỗi thành viên giữ 1 phần (Luật L2).",
            f"Mức góp mỗi kỳ: {g['contribution']:,} đ/người; tổng bát mỗi kỳ: {g['pot']:,} đ; "
            "không lãi, không hoa hồng (Luật L1, L3).",
            f"Chủ hụi ({g['organizer_name']}) nhận kỳ 1 theo thỏa thuận mặc định và giữ sổ hụi điện tử (Luật L4, P1).",
            "Thứ tự nhận các kỳ sau theo thứ tự tham gia hoặc kỳ còn trống thành viên đã chọn (Luật L5).",
            "Thành viên đã nhận bát vẫn có nghĩa vụ góp đầy đủ đến kỳ cuối cùng.",
        ],
        default_handling_clause=(
            "Xử lý vỡ hụi (P3 · NĐ 19/2019 Điều 18): Nếu có thành viên không góp đúng hạn, "
            "chủ hụi có trách nhiệm nộp thay phần hụi cho người được nhận kỳ đó và có quyền đòi lại từ người vi phạm."
        ),
        withdrawal_clause=(
            "Rút khỏi dây (P4 · NĐ 19/2019): Thành viên đã nhận bát muốn rút phải góp đủ các phần chưa góp; "
            "thành viên chưa nhận bát rút theo thỏa thuận giữa các bên. Ứng dụng MVP chỉ hiển thị điều khoản này."
        ),
        platform_disclaimer=(
            "MoMo là nền tảng công nghệ hỗ trợ chấm điểm rủi ro, tính ngưỡng an toàn và lưu sổ hụi điện tử; "
            "MoMo không phải chủ hụi, không thu giữ tiền và không bồi hoàn."
        ),
    )


@app.get("/groups/{group_id}/ledger", response_model=LedgerResponse)
def get_ledger(group_id: int):
    g = _group(group_id)
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM ledger WHERE group_id = ? ORDER BY period ASC, id ASC", (group_id,)
        ).fetchall()
    entries = [LedgerEntry(**dict(r)) for r in rows]
    inflow = sum(e.amount for e in entries if e.type in (LedgerEntryType.CONTRIBUTE, LedgerEntryType.COVER_BY_ORGANIZER))
    outflow = sum(e.amount for e in entries if e.type == LedgerEntryType.PAYOUT)
    return LedgerResponse(
        group_id=group_id, group_name=g["name"], pot_per_period=g["pot"], entries=entries,
        is_balanced=(inflow == outflow),
    )


@app.get("/users/{user_id}/recommendations", response_model=RecommendationResponse)
def get_recommendations(user_id: int, k: int = Query(P["recommend"]["K"], ge=1, le=API_MAX_K)):
    """Fixtures: xếp hạng tạm theo biên an toàn. Bước 4.7/5.5 thay bằng huirec (R(u,g) + MMR).
    Không lọc theo c_max (D-10). Bất biến: Eligibility trước → Recommendation sau."""
    u = _user(user_id)
    cap_pct = f"{EL['max_burden'] * 100:.0f}%"
    eligible_items: List[RecommendedGroup] = []
    near_miss_items: List[NearMissGroup] = []

    for g in GROUPS_MAP.values():
        if not g["can_list"]:
            continue
        summary = _to_group_summary(g, user_id)
        elig = summary.eligibility
        assert elig is not None

        if elig.status == EligibilityStatus.ELIGIBLE:
            margin = u["score"] - elig.threshold
            fit = float(Decimal(repr(min(0.98, 0.72 + margin * 0.005))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            eligible_items.append(
                RecommendedGroup(
                    group=summary, fit_score=fit,
                    reasons_vi=[
                        f"Biên an toàn tốt: điểm của bạn dư {margin} điểm so với ngưỡng {elig.threshold}.",
                        f"Phù hợp phân khúc '{u['segment']}' và gánh nặng trong mức an toàn {cap_pct}.",
                    ],
                )
            )
        elif elig.reasons == [ReasonCode.SCORE_BELOW] and elig.gap is not None and 0 < elig.gap <= EL["near_miss_gap"]:
            earliest_slot = elig.eligible_late_slots[0] if elig.eligible_late_slots else None
            earliest_t = g["slot_thresholds"][earliest_slot - 1] if earliest_slot else None
            tip = (
                f"Còn thiếu {elig.gap} điểm ở kỳ 1; có thể vào ngay nếu chọn nhận từ kỳ {earliest_slot} "
                f"(ngưỡng {earliest_t})."
                if earliest_slot
                else f"Còn thiếu {elig.gap} điểm để mở khóa dây này."
            )
            near_miss_items.append(
                NearMissGroup(group=summary, gap=elig.gap, earliest_eligible_slot=earliest_slot,
                              earliest_eligible_threshold=earliest_t, tip_vi=tip)
            )

    eligible_items.sort(key=lambda x: (-x.fit_score, x.group.group_id))
    top_k = eligible_items[:k]
    assert all(item.group.eligibility.status == EligibilityStatus.ELIGIBLE for item in top_k)
    return RecommendationResponse(user_id=user_id, segment=u["segment"], recommendations=top_k, near_miss=near_miss_items)


@app.post("/groups/{group_id}/join", response_model=JoinGroupResponse,
          status_code=EL["http_status"]["success"])
def join_group(group_id: int, req: JoinGroupRequest):
    # Luật P1: bắt buộc đồng ý đúng phiên bản thỏa thuận, kiểm tra ở server (HANDOVER C-05: 422)
    if not req.accepted_agreement or req.agreement_version != P["agreement_version"]:
        raise ApiError(422, "AGREEMENT_REQUIRED",
                       "Bắt buộc đồng ý đúng phiên bản thỏa thuận điện tử hiện hành (Luật P1).")
    u, g = _user(req.user_id), _group(group_id)

    # HANDOVER C-12 (L5): không chọn kỳ → xác định kỳ trống đầu tiên TRƯỚC, rồi xét Eligibility đúng ở kỳ đó
    chosen_slot = req.slot_k
    if chosen_slot is None:
        with get_conn() as conn:
            taken = _taken_slots(conn, g)
        free = [k for k in range(1, g["n_slots"] + 1) if k not in taken]
        chosen_slot = free[0] if free else None

    elig = _evaluate_eligibility(req.user_id, group_id, slot=chosen_slot)
    if elig.status != EligibilityStatus.ELIGIBLE:
        code = elig.reasons[0]
        status = EL["http_status"]["ALREADY_JOINED"] if code is ReasonCode.ALREADY_JOINED \
            else EL["http_status"]["other_not_eligible"]
        raise ApiError(status, code.value, elig.reason_messages_vi[0], [code])

    now = datetime.now(timezone.utc)
    try:
        with get_conn() as conn:
            conn.execute(
                """
                INSERT INTO memberships (user_id, user_name, group_id, slot_k, agreement_version, joined_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (req.user_id, u["name"], group_id, elig.slot, req.agreement_version, now.isoformat(),
                 MembershipStatus.ACTIVE.value),
            )
    except sqlite3.IntegrityError:
        raise ApiError(409, "SLOT_TAKEN", "Kỳ nhận vừa có người chọn. Vui lòng chọn kỳ khác.")

    return JoinGroupResponse(
        success=True, group_id=group_id, user_id=req.user_id, slot_k=elig.slot,
        agreement_version=req.agreement_version, status=MembershipStatus.ACTIVE, joined_at=now,
        message_vi=f"Tham gia thành công {g['name']} tại kỳ nhận số {elig.slot}.",
    )


@app.post("/threshold/preview", response_model=ThresholdPreviewResponse)
def preview_threshold(req: ThresholdPreviewRequest):
    if req.period_m not in P["rules"]["allowed_period_m"]:
        raise ApiError(422, "VALIDATION_ERROR", "Độ dài kỳ chỉ hỗ trợ 0.5 hoặc 1.0 tháng (Luật L2).")
    if req.organizer_id is not None:
        _user(req.organizer_id)

    c, n, p = req.contribution, req.n_slots, req.period_m
    d1 = TH.threshold_detail(c, n, p, 1, P)
    pot = c * n
    organizer_score = USERS_MAP[req.organizer_id]["score"] if req.organizer_id is not None else None

    block_reason = listing_check(d1.t_raw, d1.threshold, organizer_score, TH.can_list(c, n, p, P))
    ref_score = organizer_score if organizer_score is not None else P["threshold"]["T_max"]
    reasons = notify_reasons(pot, organizer_group_count(req.organizer_id) + 1) if req.organizer_id is not None \
        else notify_reasons(pot, 0)

    explanation = (
        f"Với mức góp {c:,} đ × {n} kỳ, phơi nhiễm tối đa là {d1.ead:,} đ → "
        f"điểm tối thiểu yêu cầu là {d1.threshold}."
    )
    return ThresholdPreviewResponse(
        contribution=c, n_slots=n, period_m=p, duration_m=n * p, pot=pot, ead=d1.ead,
        pd_max_12m=r4(d1.pd_max_12m), t_raw=r2(d1.t_raw), threshold=d1.threshold,
        can_list=block_reason is None, block_reason_vi=block_reason,
        max_contribution_suggested=TH.max_contribution(ref_score, n, p, 1, P),
        notify_required=bool(reasons), notify_reasons=reasons, explanation_vi=explanation,
        slot_thresholds=_slot_items(c, n, p),
    )


# -------------------- POST /check (endpoint 13; sổ D-06; PRD §6; HANDOVER C-06) --------------------
def _self_score_fixture(me: SelfReportInput) -> tuple[int, bool]:
    """Chế độ fixtures: điểm tự khai lấy từ check_samples.json (khớp tuyệt đối → True; khác → mẫu gần nhất, False).
    Bước 5.5 thay bằng huiscore.score_from_self_report (A)."""
    d = me.model_dump(mode="json")
    for s in CHECK_SAMPLES:
        if s["me"] == d:
            return s["self_score"], True

    def rel(a: float, b: float) -> float:
        return abs(a - b) / max(abs(a), abs(b), 1)

    def dist(s: dict) -> float:
        m = s["me"]
        return (rel(d["income_month"], m["income_month"]) + rel(d["debt_payment_month"], m["debt_payment_month"])
                + rel(d["other_hui_month"], m["other_hui_month"]) + rel(d["wallet_months"], m["wallet_months"])
                + abs(d["n_late_or_missed_bills_12m"] - m["n_late_or_missed_bills_12m"]))

    return min(CHECK_SAMPLES, key=dist)["self_score"], False


def _safer_groups_fixture(me: SelfReportInput, self_score: int) -> List[SaferGroupOut]:
    """Chế độ fixtures: dây an toàn hơn theo luật đơn giản (đủ điểm ở kỳ trống sớm nhất, gánh nặng ≤ trần,
    hồ sơ mỏng chỉ nhận dây T_g ≤ recommend.profile.thin_profile_max_T). Bước 5.5 thay bằng huirec.recommend_for_profile (B)."""
    prof = P["recommend"]["profile"]
    thin = me.wallet_months < EL["thin_file"]["tenure_lt"]
    cap = EL["max_burden"]
    out = []
    with get_conn() as conn:
        taken_by_group = {gid: _taken_slots(conn, g) for gid, g in GROUPS_MAP.items()}
    for gid, g in GROUPS_MAP.items():
        taken = taken_by_group[gid]
        free = [k for k in range(1, g["n_slots"] + 1) if k not in taken]
        if not g["can_list"] or g["status"] != GroupStatus.OPEN.value or not free:
            continue
        slot = free[0]
        t_k = g["slot_thresholds"][slot - 1]
        if t_k > self_score or (thin and g["threshold"] > prof["thin_profile_max_T"]) or me.income_month <= 0:
            continue
        burden = (me.debt_payment_month + me.other_hui_month + _monthly(g)) / me.income_month
        if burden > cap:
            continue
        out.append((self_score - t_k, gid, g, slot, t_k, burden))
    out.sort(key=lambda x: (-x[0], x[1]))
    return [
        SaferGroupOut(
            group=_to_group_summary(g),
            reasons_vi=[
                f"Kỳ trống sớm nhất là kỳ {slot}, cần {t_k} điểm; điểm tham khảo của bạn là {self_score}.",
                f"Sau khi tham gia, nghĩa vụ hằng tháng chiếm {burden * 100:.1f}% thu nhập (trần {cap * 100:.0f}%).",
            ],
        )
        for _, _, g, slot, t_k, burden in out[: prof["k"]]
    ]


@app.post("/check", response_model=CheckResponse)
def check_group(req: CheckRequest):
    """Phân tích một dây hụi bên ngoài app. KHÔNG lưu, KHÔNG ghi log nội dung (policy.yaml › check.store_input/log_input)."""
    grp, me = req.group, req.me
    supported = {HuiType(x) for x in P["check"]["supported_hui_types"]}
    if grp.hui_type not in supported:
        raise ApiError(P["check"]["unsupported_hui_type_status"], "UNSUPPORTED_HUI_TYPE", UNSUPPORTED_HUI_VI)
    if grp.period_m not in P["rules"]["allowed_period_m"]:
        raise ApiError(422, "VALIDATION_ERROR", "Độ dài kỳ chỉ hỗ trợ 0.5 hoặc 1.0 tháng (Luật L2).")

    c, n, p = grp.contribution, grp.n_slots, grp.period_m
    slot = grp.slot or 1
    d = TH.threshold_detail(c, n, p, slot, P)
    t_g = TH.threshold(c, n, p, 1, P)

    self_score, exact = _self_score_fixture(me)
    label = P["check"]["self_report"]["label_vi"] + ("" if exact else " (dữ liệu mẫu)")
    gap = d.threshold - self_score if d.threshold > self_score else None
    burden = None if me.income_month <= 0 else r4((me.debt_payment_month + me.other_hui_month + c / p) / me.income_month)

    return CheckResponse(
        ead=d.ead, t_raw=r2(d.t_raw), threshold=d.threshold, threshold_g=t_g,
        t_by_slot=_slot_items(c, n, p), can_list=TH.can_list(c, n, p, P),
        self_score=self_score, self_score_label_vi=label, gap=gap,
        burden_ratio=burden, burden_cap=EL["max_burden"],
        c_max=TH.max_contribution(self_score, n, p, 1, P),
        flags=[CheckFlagOut(**f.model_dump()) for f in red_flags(grp, self_score, P)],
        safer_groups=_safer_groups_fixture(me, self_score),
        disclaimer_vi=DISCLAIMER_VI,
    )


# -------------------- Demo (P3) --------------------
@app.post("/demo/simulate-default", response_model=SimulateDefaultResponse)
def simulate_default(req: SimulateDefaultRequest):
    """P3: một thành viên không góp kỳ `period`; chủ hụi nộp thay; người nhận kỳ đó vẫn nhận đủ bát."""
    g = _group(req.group_id)
    if not (1 <= req.period <= g["n_slots"]):
        raise ApiError(422, "VALIDATION_ERROR", "Kỳ không hợp lệ.")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with get_conn() as conn:
        members = conn.execute(
            "SELECT * FROM memberships WHERE group_id = ? ORDER BY slot_k", (req.group_id,)
        ).fetchall()
        if len(members) < g["n_slots"]:
            raise ApiError(409, "DEMO_STATE_CONFLICT", "Dây chưa đủ người nên chưa bắt đầu chạy (Luật L2).")
        by_user = {m["user_id"]: m for m in members}
        defaulter = by_user.get(req.defaulting_user_id)
        if defaulter is None or defaulter["status"] != MembershipStatus.ACTIVE.value:
            raise ApiError(404, "NOT_FOUND", "Người vỡ hụi không phải thành viên đang hoạt động của dây.")
        if req.defaulting_user_id == g["organizer_id"]:
            raise ApiError(409, "DEMO_STATE_CONFLICT", "Kịch bản demo không mô phỏng chủ hụi vỡ hụi.")
        recipient = next((m for m in members if m["slot_k"] == req.period), None)
        if recipient is None or recipient["user_id"] == req.defaulting_user_id:
            raise ApiError(409, "DEMO_STATE_CONFLICT", "Không xác định được người nhận bát hợp lệ cho kỳ này.")
        if conn.execute(
            "SELECT 1 FROM ledger WHERE group_id = ? AND period = ?", (req.group_id, req.period)
        ).fetchone():
            raise ApiError(409, "DEMO_STATE_CONFLICT", f"Kỳ {req.period} đã được ghi sổ. Đặt lại demo để chạy lại.")

        c = g["contribution"]
        organizer = by_user[g["organizer_id"]]
        rows = [
            (req.group_id, req.period, m["user_id"], m["user_name"], LedgerEntryType.CONTRIBUTE.value, c, today,
             f"Góp đúng hạn kỳ {req.period}")
            for m in members if m["user_id"] != req.defaulting_user_id
        ]
        rows.append((req.group_id, req.period, organizer["user_id"], organizer["user_name"],
                     LedgerEntryType.COVER_BY_ORGANIZER.value, c, today,
                     f"Chủ hụi nộp thay phần của {defaulter['user_name']} (P3); có quyền đòi lại từ người vỡ hụi"))
        rows.append((req.group_id, req.period, recipient["user_id"], recipient["user_name"],
                     LedgerEntryType.PAYOUT.value, c * g["n_slots"], today,
                     f"Nhận bát kỳ {req.period} đủ {c * g['n_slots']:,} đ (MoMo không bồi hoàn)"))
        conn.executemany(
            "INSERT INTO ledger (group_id, period, user_id, user_name, type, amount, date, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            rows,
        )
        conn.execute(
            "UPDATE memberships SET status = ? WHERE group_id = ? AND user_id = ?",
            (MembershipStatus.DEFAULTED.value, req.group_id, req.defaulting_user_id),
        )

    return SimulateDefaultResponse(
        success=True, group_id=req.group_id, defaulting_user_id=req.defaulting_user_id,
        new_member_status=MembershipStatus.DEFAULTED, organizer_cover_amount=g["contribution"],
        message_vi=(
            f"{defaulter['user_name']} chuyển trạng thái DEFAULTED. Chủ hụi {g['organizer_name']} đã nộp thay "
            f"{g['contribution']:,} đ; {recipient['user_name']} vẫn nhận đủ bát kỳ {req.period}."
        ),
        ledger=get_ledger(req.group_id),
    )


@app.post("/demo/reset", response_model=ResetDemoResponse)
def reset_demo():
    reset_demo_db()
    return ResetDemoResponse(success=True, message_vi="Đã đặt lại toàn bộ dữ liệu demo về trạng thái sạch ban đầu.")
