"""Bước 2.3 (phần B): kiểm tra chất lượng `hui_groups`, `user_prefs`, `interactions` bằng code (Lộ trình 2.3, PX-01 §6.2)."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from huiscore.quality import _contract_errors, check
from huiscore.threshold import can_list
from models import HuiGroupRecord, InteractionRecord, UserPrefRecord


def rec_checks(users: pd.DataFrame, groups: pd.DataFrame, prefs: pd.DataFrame, inter: pd.DataFrame,
               ctruth: dict[str, Any], P: dict[str, Any]) -> list[dict]:
    D = P["data_sim"]
    out = []
    errs = {name: _contract_errors(df, model) for name, df, model in
            (("hui_groups", groups, HuiGroupRecord), ("user_prefs", prefs, UserPrefRecord), ("interactions", inter, InteractionRecord))}
    out.append(check("B01", "Mọi dòng `hui_groups`, `user_prefs`, `interactions` đúng hợp đồng `models.py`",
                     all(b == 0 for b, _ in errs.values()), ", ".join(f"{k} {b} lỗi" for k, (b, _) in errs.items())))

    out.append(check("B02", f"{D['n_groups']} dây, `group_id` duy nhất; `filled ≤ n_slots`; `full` ⇔ `filled = n_slots`",
                     len(groups) == D["n_groups"] and groups["group_id"].is_unique
                     and (groups["filled"] <= groups["n_slots"]).all()
                     and ((groups["status"] == "full") == (groups["filled"] == groups["n_slots"])).all(),
                     groups["status"].value_counts().to_dict().__repr__()))
    out.append(check("B03", "Mức góp, số kỳ, độ dài kỳ chỉ nhận giá trị trong `policy.yaml › data_sim`",
                     groups["contribution"].isin(D["contribution_levels"]).all() and groups["n_slots"].isin(D["n_slots_levels"]).all()
                     and groups["period_m"].isin(D["period_levels"]).all(), "c, N, p hợp lệ"))
    listable = [can_list(int(r.contribution), int(r.n_slots), float(r.period_m), P) for r in groups.itertuples()]
    out.append(check("B04", "Mọi dây niêm yết được (L7: T_raw kỳ 1 ≤ T_max)", all(listable), f"{sum(listable)}/{len(groups)}"))

    org = users.set_index("user_id").loc[groups["organizer_id"], "tenure_months"]
    out.append(check("B05", "Chủ hụi là người dùng có thật, tuổi tài khoản ≥ 12 tháng",
                     groups["organizer_id"].isin(users["user_id"]).all() and (org >= 12).all(),
                     f"{groups['organizer_id'].nunique()} chủ hụi, {int((groups.groupby('organizer_id').size() >= 2).sum())} người có ≥ 2 dây"))

    out.append(check("B06", f"`user_prefs`: 1 dòng mỗi người, đủ {D['n_users']} người",
                     prefs["user_id"].is_unique and set(prefs["user_id"]) == set(users["user_id"]), f"{len(prefs)} dòng"))

    fk = inter["user_id"].isin(users["user_id"]).all() and inter["group_id"].isin(groups["group_id"]).all()
    out.append(check("B07", "Khóa ngoại `interactions` → `users`, `hui_groups`; khóa (`user_id`, `group_id`, `event`) duy nhất",
                     fk and not inter.duplicated(["user_id", "group_id", "event"]).any(), f"{len(inter):,} dòng".replace(",", ".")))

    first = inter.pivot_table(index=["user_id", "group_id"], columns="event", values="ts", aggfunc="min")
    for col in ("view", "save", "join"):
        if col not in first:
            first[col] = np.nan
    bad_save = first["save"].notna() & (first["view"].isna() | (first["save"] < first["view"]))
    bad_join = first["join"].notna() & (first["view"].isna() | (first["join"] < first["view"]))
    out.append(check("B08", "Phễu đúng thứ tự: có `save` hoặc `join` thì đã `view` trước đó", not bad_save.any() and not bad_join.any(),
                     f"vi phạm save {int(bad_save.sum())}, join {int(bad_join.sum())}"))

    joins = inter[inter["event"] == "join"].groupby("user_id").size()
    closed = set(groups.loc[groups["status"] == "closed", "group_id"])
    out.append(check("B09", f"Mỗi người ≤ {P['eligibility']['max_active_groups']} lần tham gia; không tương tác với dây đã đóng",
                     (joins.max() if len(joins) else 0) <= P["eligibility"]["max_active_groups"]
                     and not inter["group_id"].isin(closed).any(), f"tối đa {int(joins.max()) if len(joins) else 0} lần/người"))

    n = len(inter)
    out.append(check("B10", f"Quy mô tương tác ≈ {D['n_interactions_approx']:,} (± 20%)".replace(",", "."),
                     abs(n - D["n_interactions_approx"]) <= 0.2 * D["n_interactions_approx"], f"{n:,}".replace(",", "."), blocking=False))

    inflow = users.set_index("user_id")["inflow_month_avg"].reindex(prefs["user_id"]).to_numpy(float)
    ok = ~np.isnan(inflow)
    corr = float(np.corrcoef(np.log(prefs["pref_contribution"].to_numpy(float)[ok]), np.log(inflow[ok]))[0, 1])
    out.append(check("B11", "Mức góp ưa thích tương quan dương với thu nhập (log–log)", corr > 0.5, f"r = {corr:.2f}"))

    cold = set(ctruth["cold_start_user_ids"])
    no_inter = set(users["user_id"]) - set(inter["user_id"])
    out.append(check("B12", "Người mới đánh dấu trong `choice_truth.json` đúng là không có tương tác nào", cold <= no_inter,
                     f"{len(cold)} người mới ({len(cold) / len(users):.1%})", blocking=False))
    return out


def rec_figures_data(groups: pd.DataFrame, inter: pd.DataFrame, users: pd.DataFrame) -> dict:
    c_counts = groups["contribution"].value_counts().sort_index()
    n_counts = groups["n_slots"].value_counts().sort_index()
    per_user = inter.groupby("user_id").size().reindex(users["user_id"]).fillna(0).astype(int)
    edges = [0, 1, 3, 5, 8, 12, 16, 20, np.inf]
    labels = ["0", "1–2", "3–4", "5–7", "8–11", "12–15", "16–19", "≥20"]
    hist = pd.cut(per_user, edges, right=False, labels=labels).value_counts().reindex(labels).fillna(0).astype(int)
    return {"c_counts": c_counts, "n_counts": n_counts, "inter_hist": hist, "inter_median": float(per_user.median())}
