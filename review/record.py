"""Dates and constants shared by every check.

The review runs on Monday 2026-11-23, one week before the end of the CCM billing month.
"""

from __future__ import annotations

from datetime import date

REVIEW_DATE = date(2026, 11, 23)
MONTH_START = date(2026, 11, 1)
MONTH_END = date(2026, 11, 30)
OVERDUE_GRACE_DAYS = 2      # an open task this many days past due is overdue
CONTACT_WINDOW_DAYS = 14    # the family or the patient must have been reached in this window
CCM_MINUTES = 20            # Medicare's monthly minimum for CCM billing
PLAN_EVENTS = {"fall", "discharge", "er_visit"}

FLAGS = {
    "overdue_task": "Open task past due",
    "no_recent_contact": "No contact with the patient or family in 14 days",
    "ccm_minutes_at_risk": "Under 20 CCM minutes this month, one week left",
    "no_consent": "No CCM consent on file",
    "plan_not_updated": "Fall, ER visit or discharge since the care plan was last updated",
    "unlogged_event": "Notes report a fall, ER visit, hospital stay or medication change that is not in the record",
    "promise_without_task": "Hero promised a follow-up in the notes with no task to track it",
    "caregiver_strain": "Family caregiver says they cannot keep up, with no support task",
}
HARD = ("overdue_task", "no_recent_contact", "ccm_minutes_at_risk", "no_consent", "plan_not_updated")
SOFT = ("unlogged_event", "promise_without_task", "caregiver_strain")

NEXT_STEP = {
    "overdue_task": "Close or re-date the task with the Hero today",
    "no_recent_contact": "Hero calls the family this week",
    "ccm_minutes_at_risk": "Book a check-in call before the 30th",
    "no_consent": "Get verbal consent on the next call and record it",
    "plan_not_updated": "Update the care plan for the new event",
    "unlogged_event": "Log the event and update the care plan",
    "promise_without_task": "Create the task the Hero promised",
    "caregiver_strain": "Offer respite or support options to the caregiver",
}


def d(s: str | None) -> date | None:
    return date.fromisoformat(s) if s else None
