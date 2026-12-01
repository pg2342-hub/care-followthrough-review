"""Hard checks: everything the structured record can answer. No model involved."""

from __future__ import annotations

from .record import (CCM_MINUTES, CONTACT_WINDOW_DAYS, MONTH_START, OVERDUE_GRACE_DAYS, PLAN_EVENTS,
                     REVIEW_DATE, d)


def overdue(fam: dict) -> list[str]:
    return [t["title"] for t in fam["tasks"]
            if t["status"] == "open" and (REVIEW_DATE - d(t["due"])).days > OVERDUE_GRACE_DAYS]


def last_family_contact(fam: dict):
    dates = [d(c["date"]) for c in fam["contacts"] if c["with"] in ("patient", "family")]
    return max(dates) if dates else None


def ccm_minutes(fam: dict) -> int:
    return sum(c["minutes"] for c in fam["contacts"] if MONTH_START <= d(c["date"]) <= REVIEW_DATE)


def hard_flags(fam: dict) -> list[str]:
    flags = []
    if overdue(fam):
        flags.append("overdue_task")
    last = last_family_contact(fam)
    if last is None or (REVIEW_DATE - last).days > CONTACT_WINDOW_DAYS:
        flags.append("no_recent_contact")
    if ccm_minutes(fam) < CCM_MINUTES:
        flags.append("ccm_minutes_at_risk")
    if not fam.get("ccm_consent"):
        flags.append("no_consent")
    plan = d(fam["care_plan_updated"])
    if any(e["type"] in PLAN_EVENTS and d(e["date"]) > plan for e in fam["events"]):
        flags.append("plan_not_updated")
    return flags
