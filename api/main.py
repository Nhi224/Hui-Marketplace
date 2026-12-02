"""FastAPI app chạy trên fixtures (engine_mode="fixtures"). Bước 5.5 chỉ đổi engine, không đổi schema.

Căn cứ: Resources/LO_TRINH_MoMo_Hui_v2.md (1.3 A1–A4, 1.4, 1.8) và MoMo_Hui_Mathematical_Model_PATCHED.md (§3.6, §4, §5).
"""

import json
import logging
import math
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import yaml
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.db import get_conn, init_db, reset_demo_db
from api.schemas import (
    AgreementResponse,
    EligibilityResponse,
    EligibilityStatus,
    GroupDetailResponse,
    GroupStatus,
    GroupSummary,
    HealthResponse,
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
    ScoreResponse,
    SimulateDefaultRequest,
    SimulateDefaultResponse,
    SlotThreshold,
    ThresholdPreviewRequest,
    ThresholdPreviewResponse,
)

log = logging.getLogger("hui.api")

ROOT_DIR = Path(__file__).resolve().parent.parent
FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
POLICY = yaml.safe_load((ROOT_DIR / "policy.yaml").read_text(encoding="utf-8"))

USERS_MAP = {
    u["user_id"]: u
    for u in json.loads((FIXTURES_DIR / "users_scores.json").read_text(encoding="utf-8"))
}
GROUPS_MAP = {
    g["group_id"]: g
    for g in json.loads((FIXTURES_DIR / "groups.json").read_text(encoding="utf-8"))
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM memberships").fetchone()[0]
    if count == 0:
        reset_demo_db()
    yield


app = FastAPI(title="MoMo Hụi Marketplace API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Bước 5.6 siết lại chỉ còn domain Vercel
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    """Lỗi không lường trước vẫn trả cùng định dạng {"detail": ...} như HTTPException (Bước 5.2)."""
    log.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Lỗi hệ thống, vui lòng thử lại."})


# ---------- Công thức đóng từ policy.yaml (A1, A3, §4.6, §4.8) ----------
def score_from_pd(pd_12m: float) -> float:
    sc = POLICY["scorecard"]
    pd_safe = min(max(pd_12m, 1e-9), 1 - 1e-9)
    odds = (1.0 - pd_safe) / pd_safe
    return sc["anchor_score"] + (sc["pdo"] / math.log(2)) * math.log(odds / sc["anchor_odds"])


def pd_from_score(score: float) -> float:
    sc = POLICY["scorecard"]
    return 1.0 / (1.0 + sc["anchor_odds"] * math.exp((score - sc["anchor_score"]) * math.log(2) / sc["pdo"]))


def calc_threshold_for_slot(c: int, n_slots: int, period_m: float, slot_k: int):
    """Trả (EAD_{g,k}, PD^max_12, T_raw liên tục, T_{g,k} đã làm tròn + kẹp)."""
    th = POLICY["threshold"]
    ead = c * (n_slots - slot_k)
    m_months = n_slots * period_m
    if slot_k >= n_slots or ead <= 0:
        pd_life = th["pd_cap"]  # nghiệm biên kỳ cuối (§4.6)
    else:
        pd_life = min(th["pd_cap"], th["b0_vnd"] / (ead * th["lgd"]))
    h_monthly = 1.0 - (1.0 - pd_life) ** (1.0 / m_months)
    pd_12m = 1.0 - (1.0 - h_monthly) ** 12
    t_raw = score_from_pd(pd_12m)
    t_clipped = int(min(max(round(t_raw), th["t_min"]), th["t_max"]))
    return ead, pd_12m, t_raw, t_clipped


def max_contribution(score: int, n_slots: int, period_m: float) -> int:
    th = POLICY["threshold"]
    if score < th["t_min"] or n_slots <= 1:
        return 0
    s_eff = min(score, th["t_max"])
    pd_12m = pd_from_score(s_eff)
    pd_m = 1.0 - (1.0 - pd_12m) ** (n_slots * period_m / 12.0)
    if pd_m > th["pd_cap"] or pd_m <= 0:
        return 0
    return int(th["b0_vnd"] / (pd_m * th["lgd"] * (n_slots - 1)))


def organizer_group_count(organizer_id: int) -> int:
    return sum(1 for g in GROUPS_MAP.values() if g["organizer_id"] == organizer_id)


def notify_reasons(pot: int, organizer_groups: int) -> List[str]:
    """Luật P2: nhắc thông báo UBND cấp xã, không chặn niêm yết."""
    comp = POLICY["compliance"]
    reasons = []
    if pot >= comp["ubnd_notify_pot_vnd"]:
        reasons.append(
            f"Bát hụi một kỳ đạt {pot:,} đ (>= 100 triệu): Chủ hụi cần thông báo bằng văn bản "
            "cho UBND cấp xã (NĐ 19/2019, Điều 14)."
        )
    if organizer_groups >= comp["ubnd_notify_min_groups"]:
        reasons.append(
            f"Chủ hụi đang tổ chức {organizer_groups} dây hụi (>= 2 dây): Cần thông báo bằng văn bản "
            "cho UBND cấp xã (NĐ 19/2019, Điều 14)."
        )
    return reasons


def listing_check(t_raw: float, threshold: int, organizer_score: Optional[int]) -> Optional[str]:
    """L7: chặn khi T_raw (liên tục) > T_max. L4: chủ hụi nhận kỳ 1 nên cần S_o >= T_g. Trả lý do chặn hoặc None."""
    t_max = POLICY["threshold"]["t_max"]
    if t_raw > t_max:
        return (
            f"Ngưỡng rủi ro thô ({t_raw:.2f}) vượt trần niêm yết {t_max} (Luật L7). "
            "Vui lòng giảm mức góp hoặc rút ngắn số kỳ."
        )
    if organizer_score is not None and organizer_score < threshold:
        return (
            f"Chủ hụi nhận kỳ 1 nên cần tối thiểu {threshold} điểm, hiện có {organizer_score} điểm (Luật L4). "
            "Vui lòng giảm mức góp hoặc số kỳ."
        )
    return None


# ---------- Trạng thái thành viên từ SQLite ----------
def _taken_slots(conn: sqlite3.Connection, g: dict) -> set:
    rows = conn.execute("SELECT slot_k FROM memberships WHERE group_id = ?", (g["group_id"],)).fetchall()
    return set(g["taken_slots"]) | {r["slot_k"] for r in rows}


def _active_memberships(conn: sqlite3.Connection, user_id: int) -> List[int]:
    rows = conn.execute(
        "SELECT group_id FROM memberships WHERE user_id = ? AND status = 'active'", (user_id,)
    ).fetchall()
    return [r["group_id"] for r in rows]


def _monthly(g: dict) -> float:
    return g["contribution"] / g["period_m"]


# ---------- Eligibility: 5 luật theo thứ tự (A4, §5.2) ----------
def _evaluate_eligibility(user_id: int, group_id: int, slot: Optional[int] = None) -> EligibilityResponse:
    if user_id not in USERS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    if group_id not in GROUPS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy dây hụi")

    u = USERS_MAP[user_id]
    g = GROUPS_MAP[group_id]
    el = POLICY["eligibility"]

    with get_conn() as conn:
        joined = conn.execute(
            "SELECT 1 FROM memberships WHERE user_id = ? AND group_id = ?", (user_id, group_id)
        ).fetchone() is not None
        taken_slots = _taken_slots(conn, g)
        active_ids = _active_memberships(conn, user_id)

    target_slot = slot if slot is not None else 1
    if not (1 <= target_slot <= g["n_slots"]):
        raise HTTPException(status_code=400, detail="Kỳ nhận không hợp lệ")

    threshold_val = g["slot_thresholds"][target_slot - 1]
    eligible_late = [
        k for k in range(1, g["n_slots"] + 1)
        if k not in taken_slots and u["score"] >= g["slot_thresholds"][k - 1]
    ]

    def result(status, reasons, messages, **extra) -> EligibilityResponse:
        return EligibilityResponse(
            user_id=user_id, group_id=group_id, slot=slot, status=status, reasons=reasons,
            reason_messages_vi=messages, score=u["score"], threshold=threshold_val, **extra,
        )

    # Luật 1: Dây mở, còn chỗ, chưa tham gia (chủ hụi đã giữ kỳ 1 — L4)
    if g["status"] == GroupStatus.CLOSED.value:
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.CLOSED], ["Dây hụi đã đóng."])
    if user_id == g["organizer_id"]:
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.ALREADY_JOINED],
                      ["Bạn là chủ hụi của dây này và đã giữ kỳ nhận số 1."])
    if joined:
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.ALREADY_JOINED], ["Bạn đã tham gia dây hụi này."])
    if g["status"] == GroupStatus.FULL.value or len(taken_slots) >= g["n_slots"] or (
        slot is not None and slot in taken_slots
    ):
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.FULL], ["Dây hụi hoặc kỳ nhận này đã đủ người."])

    # Luật 2: Tối đa 3 dây đang chạy
    if len(active_ids) >= el["max_active_groups"]:
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.MAX_GROUPS],
                      [f"Bạn đã tham gia tối đa {el['max_active_groups']} dây hụi cùng lúc."])

    # Luật 3: (nghĩa vụ hiện có + Σ góp hụi/tháng hiện tại + c_g/p_g) / dòng tiền vào <= 30%
    current_hui = sum(_monthly(GROUPS_MAP[gid]) for gid in active_ids if gid in GROUPS_MAP)
    ratio = (u["obligations_month"] + current_hui + _monthly(g)) / max(u["inflow_month_avg"], 1)
    if ratio > el["max_affordability_ratio"]:
        return result(
            EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.AFFORDABILITY],
            [f"Tổng nghĩa vụ sau khi tham gia chiếm {ratio * 100:.1f}% dòng tiền, "
             f"vượt trần an toàn {el['max_affordability_ratio'] * 100:.0f}%."],
        )

    # Luật 4: Hồ sơ mỏng và T_{g,k} > 50 => REVIEW_REQUIRED
    if u["thin_file"] and threshold_val > el["thin_file_review_threshold"]:
        return result(
            EligibilityStatus.REVIEW_REQUIRED, [ReasonCode.THIN_FILE],
            [f"Hồ sơ mới (< {el['thin_file_min_tenure_months']} tháng) cần xem xét bổ sung với dây có ngưỡng "
             f"trên {el['thin_file_review_threshold']} điểm."],
        )

    # Luật 5: S_u >= T_{g,k}
    if u["score"] < threshold_val:
        gap = threshold_val - u["score"]
        msg = f"Còn thiếu {gap} điểm để đạt ngưỡng {threshold_val}."
        if eligible_late:
            msg += f" Bạn vẫn đủ điều kiện nếu chọn nhận từ kỳ {eligible_late[0]} trở đi."
        return result(EligibilityStatus.NOT_ELIGIBLE, [ReasonCode.SCORE_BELOW], [msg],
                      gap=gap, eligible_late_slots=eligible_late)

    return result(EligibilityStatus.ELIGIBLE, [], ["Đủ điều kiện tham gia dây hụi này."],
                  gap=0, eligible_late_slots=eligible_late)


def _to_group_summary(g: dict, user_id: Optional[int] = None) -> GroupSummary:
    with get_conn() as conn:
        filled = len(_taken_slots(conn, g))
    status = GroupStatus.FULL if filled >= g["n_slots"] else GroupStatus(g["status"])
    elig = _evaluate_eligibility(user_id, g["group_id"]) if user_id is not None else None
    fields = {k: g[k] for k in GroupSummary.model_fields if k in g and k not in ("filled", "status")}
    return GroupSummary(**fields, filled=filled, status=status, eligibility=elig)


# ==================== 12 ENDPOINT (Bước 1.4) ====================

@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", engine_mode="fixtures", policy_version=POLICY["version"])


@app.get("/users/{user_id}/score", response_model=ScoreResponse)
def get_user_score(user_id: int):
    if user_id not in USERS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    with get_conn() as conn:
        active = len(_active_memberships(conn, user_id))
    return ScoreResponse(**{**USERS_MAP[user_id], "active_groups": active})


@app.get("/groups", response_model=List[GroupSummary])
def list_groups(
    user_id: Optional[int] = Query(None),
    min_contribution: Optional[int] = Query(None),
    max_contribution: Optional[int] = Query(None),
    max_duration_m: Optional[float] = Query(None),
    only_eligible: bool = Query(False),
):
    results = []
    for g in GROUPS_MAP.values():
        if min_contribution is not None and g["contribution"] < min_contribution:
            continue
        if max_contribution is not None and g["contribution"] > max_contribution:
            continue
        if max_duration_m is not None and g["duration_m"] > max_duration_m:
            continue
        summary = _to_group_summary(g, user_id)
        if only_eligible and summary.eligibility and summary.eligibility.status != EligibilityStatus.ELIGIBLE:
            continue
        results.append(summary)
    return results


@app.get("/groups/{group_id}", response_model=GroupDetailResponse)
def get_group_detail(group_id: int, user_id: Optional[int] = Query(None)):
    if group_id not in GROUPS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy dây hụi")
    g = GROUPS_MAP[group_id]
    summary = _to_group_summary(g, user_id)
    with get_conn() as conn:
        taken_slots = _taken_slots(conn, g)

    slot_items = []
    for idx, t_k in enumerate(g["slot_thresholds"], start=1):
        is_taken = idx in taken_slots
        slot_elig = None
        if user_id is not None and not is_taken:
            slot_elig = _evaluate_eligibility(user_id, group_id, slot=idx).status == EligibilityStatus.ELIGIBLE
        slot_items.append(
            SlotThreshold(
                slot_k=idx, ead=g["contribution"] * (g["n_slots"] - idx), threshold=t_k,
                is_taken=is_taken, is_eligible_for_user=slot_elig,
            )
        )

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
    if group_id not in GROUPS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy dây hụi")
    g = GROUPS_MAP[group_id]
    return AgreementResponse(
        group_id=group_id,
        agreement_version=POLICY["agreement_version"],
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
    if group_id not in GROUPS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy dây hụi")
    g = GROUPS_MAP[group_id]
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
def get_recommendations(user_id: int, k: int = Query(POLICY["recommend"]["k"], ge=1, le=10)):
    """Fixtures: xếp hạng tạm theo biên an toàn. Bước 4.7 thay bằng huirec (R(u,g) + MMR)."""
    if user_id not in USERS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng")
    u = USERS_MAP[user_id]
    eligible_items: List[RecommendedGroup] = []
    near_miss_items: List[NearMissGroup] = []

    for g in GROUPS_MAP.values():
        if not g["can_list"]:
            continue
        summary = _to_group_summary(g, user_id)
        elig = summary.eligibility
        assert elig is not None

        if elig.status == EligibilityStatus.ELIGIBLE:
            margin = u["score"] - g["threshold"]
            fit = round(min(0.98, 0.72 + margin * 0.005), 2)
            eligible_items.append(
                RecommendedGroup(
                    group=summary, fit_score=fit,
                    reasons_vi=[
                        f"Biên an toàn tốt: điểm của bạn dư {margin} điểm so với ngưỡng {g['threshold']}.",
                        f"Phù hợp phân khúc '{u['segment']}' và gánh nặng trong mức an toàn 30%.",
                    ],
                )
            )
        elif elig.reasons == [ReasonCode.SCORE_BELOW] and 0 < elig.gap <= POLICY["eligibility"]["near_miss_max_gap"]:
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
    # Bất biến: Eligibility trước → Recommendation sau
    assert all(item.group.eligibility.status == EligibilityStatus.ELIGIBLE for item in top_k)
    return RecommendationResponse(user_id=user_id, segment=u["segment"], recommendations=top_k, near_miss=near_miss_items)


@app.post("/groups/{group_id}/join", response_model=JoinGroupResponse)
def join_group(group_id: int, req: JoinGroupRequest):
    # Luật P1: bắt buộc đồng ý đúng phiên bản thỏa thuận, kiểm tra ở server
    if not req.accepted_agreement or req.agreement_version != POLICY["agreement_version"]:
        raise HTTPException(
            status_code=400, detail="Bắt buộc đồng ý đúng phiên bản thỏa thuận điện tử hiện hành (Luật P1)."
        )

    elig = _evaluate_eligibility(req.user_id, group_id, slot=req.slot_k)
    if elig.status != EligibilityStatus.ELIGIBLE:
        raise HTTPException(
            status_code=403,
            detail={"status": elig.status, "reasons": elig.reasons, "messages": elig.reason_messages_vi},
        )

    g = GROUPS_MAP[group_id]
    u = USERS_MAP[req.user_id]
    now = datetime.now(timezone.utc)
    with get_conn() as conn:
        taken = _taken_slots(conn, g)
        chosen_slot = req.slot_k
        if chosen_slot is None:
            available = [k for k in range(1, g["n_slots"] + 1) if k not in taken]
            if not available:
                raise HTTPException(status_code=409, detail="Dây hụi đã hết chỗ trống.")
            chosen_slot = available[0]
        elif chosen_slot in taken:
            raise HTTPException(status_code=409, detail="Kỳ nhận đã có người chọn.")
        try:
            conn.execute(
                """
                INSERT INTO memberships (user_id, user_name, group_id, slot_k, agreement_version, joined_at, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (req.user_id, u["name"], group_id, chosen_slot, req.agreement_version, now.isoformat(),
                 MembershipStatus.ACTIVE.value),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Yêu cầu tham gia trùng hoặc kỳ nhận vừa có người chọn.")

    return JoinGroupResponse(
        success=True, group_id=group_id, user_id=req.user_id, slot_k=chosen_slot,
        agreement_version=req.agreement_version, status=MembershipStatus.ACTIVE, joined_at=now,
        message_vi=f"Tham gia thành công {g['name']} tại kỳ nhận số {chosen_slot}.",
    )


@app.post("/threshold/preview", response_model=ThresholdPreviewResponse)
def preview_threshold(req: ThresholdPreviewRequest):
    if req.period_m not in POLICY["rules"]["allowed_period_m"]:
        raise HTTPException(status_code=400, detail="Độ dài kỳ chỉ hỗ trợ 0.5 hoặc 1.0 tháng (Luật L2).")
    if req.organizer_id is not None and req.organizer_id not in USERS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy chủ hụi")

    ead, pd_12m, t_raw, t_g = calc_threshold_for_slot(req.contribution, req.n_slots, req.period_m, slot_k=1)
    pot = req.contribution * req.n_slots
    organizer_score = USERS_MAP[req.organizer_id]["score"] if req.organizer_id is not None else None

    block_reason = listing_check(t_raw, t_g, organizer_score)
    ref_score = organizer_score if organizer_score is not None else POLICY["threshold"]["t_max"]
    reasons = notify_reasons(pot, organizer_group_count(req.organizer_id) + 1) if req.organizer_id is not None \
        else notify_reasons(pot, 0)

    slots = []
    for k in range(1, req.n_slots + 1):
        ead_k, _, _, t_k = calc_threshold_for_slot(req.contribution, req.n_slots, req.period_m, slot_k=k)
        slots.append(SlotThreshold(slot_k=k, ead=ead_k, threshold=t_k))

    explanation = (
        f"Với mức góp {req.contribution:,} đ × {req.n_slots} kỳ, phơi nhiễm tối đa là {ead:,} đ → "
        f"điểm tối thiểu yêu cầu là {t_g}."
    )
    return ThresholdPreviewResponse(
        contribution=req.contribution, n_slots=req.n_slots, period_m=req.period_m,
        duration_m=req.n_slots * req.period_m, pot=pot, ead=ead, pd_max_12m=round(pd_12m, 4),
        t_raw=round(t_raw, 2), threshold=t_g, can_list=block_reason is None, block_reason_vi=block_reason,
        max_contribution_suggested=max_contribution(ref_score, req.n_slots, req.period_m),
        notify_required=bool(reasons), notify_reasons=reasons, explanation_vi=explanation, slot_thresholds=slots,
    )


@app.post("/demo/simulate-default", response_model=SimulateDefaultResponse)
def simulate_default(req: SimulateDefaultRequest):
    """P3: một thành viên không góp kỳ `period`; chủ hụi nộp thay; người nhận kỳ đó vẫn nhận đủ bát."""
    if req.group_id not in GROUPS_MAP:
        raise HTTPException(status_code=404, detail="Không tìm thấy dây hụi")
    g = GROUPS_MAP[req.group_id]
    if not (1 <= req.period <= g["n_slots"]):
        raise HTTPException(status_code=400, detail="Kỳ không hợp lệ")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with get_conn() as conn:
        members = conn.execute(
            "SELECT * FROM memberships WHERE group_id = ? ORDER BY slot_k", (req.group_id,)
        ).fetchall()
        if len(members) < g["n_slots"]:
            raise HTTPException(status_code=409, detail="Dây chưa đủ người nên chưa bắt đầu chạy (Luật L2).")
        by_user = {m["user_id"]: m for m in members}
        defaulter = by_user.get(req.defaulting_user_id)
        if defaulter is None or defaulter["status"] != MembershipStatus.ACTIVE.value:
            raise HTTPException(status_code=404, detail="Người vỡ hụi không phải thành viên đang hoạt động của dây.")
        if req.defaulting_user_id == g["organizer_id"]:
            raise HTTPException(status_code=409, detail="Kịch bản demo không mô phỏng chủ hụi vỡ hụi.")
        recipient = next((m for m in members if m["slot_k"] == req.period), None)
        if recipient is None or recipient["user_id"] == req.defaulting_user_id:
            raise HTTPException(status_code=409, detail="Không xác định được người nhận bát hợp lệ cho kỳ này.")
        if conn.execute(
            "SELECT 1 FROM ledger WHERE group_id = ? AND period = ?", (req.group_id, req.period)
        ).fetchone():
            raise HTTPException(status_code=409, detail=f"Kỳ {req.period} đã được ghi sổ. Đặt lại demo để chạy lại.")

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
