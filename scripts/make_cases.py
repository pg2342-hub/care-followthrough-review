"""Write data/eval_cases.jsonl: 30 hand-written families with the flags a careful lead would raise.

Every family, Hero, provider and note is invented. Hard flags are computed by review.hard so the
labels and the checks agree; the note signals are labeled by hand, one case at a time.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from review.hard import hard_flags  # noqa: E402
from review.record import HARD, REVIEW_DATE, SOFT  # noqa: E402

BASE = {
    "review_date": REVIEW_DATE.isoformat(),
    "hero": "Hero",
    "conditions": ["hypertension", "type 2 diabetes"],
    "ccm_consent": "2026-09-15",
    "care_plan_updated": "2026-11-05",
    "events": [],
    "tasks": [
        {"title": "Refill pill pack at pharmacy", "due": "2026-11-10", "status": "done"},
        {"title": "Confirm December PCP visit and ride", "due": "2026-11-28", "status": "open"},
    ],
    "contacts": [
        {"date": "2026-11-10", "with": "patient", "minutes": 15},
        {"date": "2026-11-17", "with": "family", "minutes": 30},
    ],
    "notes": [
        {"date": "2026-11-10", "text": "Weekly call with the patient. Pill pack refilled and picked up. Mood good, asked about the holiday schedule."},
    ],
}

C = []


def case(cid, title, soft=(), notes=(), **changes):
    fam = copy.deepcopy(BASE)
    fam["id"] = cid
    for k, v in changes.items():
        fam[k] = v
    fam["notes"] = fam["notes"] + [{"date": dt, "text": tx} for dt, tx in notes]
    flags = [f for f in HARD + SOFT if f in set(hard_flags(fam)) | set(soft)]
    group = "on track" if not flags else ("notes" if set(flags) & set(SOFT) else "record")
    C.append({"id": cid, "title": title, "group": group, "input": fam, "expected": {"flags": flags}})


T = BASE["tasks"]

# On track, including notes that look like trouble and are not
case("f01", "Steady month, nothing to flag",
     notes=[("2026-11-17", "Call with daughter. Confirmed the December PCP visit date. She is happy with the aide schedule.")])
case("f02", "Hypothetical fall, already planned for",
     events=[{"date": "2026-08-02", "type": "fall"}],
     notes=[("2026-11-17", "Daughter asked what to do if Mom falls again. Walked her through the fall plan and the medical alert button.")])
case("f03", "ER visit already logged and planned for",
     events=[{"date": "2026-11-12", "type": "er_visit"}], care_plan_updated="2026-11-14",
     notes=[("2026-11-17", "Follow-up after the 11/12 ER visit. Discharge papers reviewed with son, no new medications.")])
case("f04", "Note says there were no falls",
     notes=[("2026-11-17", "Patient says no falls since the grab bars went in last month. Daughter agrees she is steadier.")])
case("f05", "Hero promise already tracked as a task",
     tasks=T + [{"title": "Send Medicaid renewal packet to daughter", "due": "2026-11-27", "status": "open"}],
     notes=[("2026-11-17", "Daughter worried about the Medicaid renewal deadline. I'll send the Medicaid renewal packet Friday.")])
case("f06", "Caregiver strain with a support task already done",
     tasks=T + [{"title": "Send respite care options to son", "due": "2026-11-14", "status": "done"}],
     notes=[("2026-11-12", "Son said he is exhausted juggling work and visits. Sent him three respite options the same day.")])
case("f07", "The promise is the family's, not the Hero's",
     notes=[("2026-11-17", "Daughter on the refill delay: \"I will call the pharmacy myself tomorrow, it is on my way to work.\"")])
case("f08", "Old fall, outside the 30-day window",
     events=[{"date": "2026-06-20", "type": "fall"}],
     notes=[("2026-11-17", "She fell back in June and still uses the walker around the apartment. Gait looks steady today.")])
case("f09", "Medication reviewed, dose unchanged",
     notes=[("2026-11-17", "Cardiology visit went well. Dose of metoprolol unchanged, next visit in March.")])
case("f10", "Caregiver relief, not strain",
     notes=[("2026-11-17", "Wife says the extra aide hours have made evenings much less overwhelming. She is sleeping better.")])
case("f11", "Medication change that has not happened",
     notes=[("2026-11-17", "Dr. Lin may start her on Eliquis if the scan shows a clot. Results due 12/2.")])

# The record alone shows the problem
case("f12", "Overdue task",
     tasks=[{"title": "Submit paratransit application", "due": "2026-11-16", "status": "open"}] + T[1:])
case("f13", "No family contact in three weeks",
     contacts=[{"date": "2026-11-02", "with": "family", "minutes": 20}, {"date": "2026-11-18", "with": "provider", "minutes": 25}],
     notes=[("2026-11-18", "Called the PCP office to confirm the December referral. Left word for the daughter.")])
case("f14", "CCM minutes short with a week left",
     contacts=[{"date": "2026-11-12", "with": "family", "minutes": 10}, {"date": "2026-11-19", "with": "patient", "minutes": 5}],
     notes=[("2026-11-19", "Quick call, patient was heading out with her neighbor. Mood good.")])
case("f15", "No CCM consent on file", ccm_consent=None,
     notes=[("2026-11-17", "Intake follow-up with the son. Reviewed the aide schedule.")])
case("f16", "Fall logged, care plan not updated",
     events=[{"date": "2026-11-15", "type": "fall"}],
     notes=[("2026-11-17", "Fall on 11/15 is logged. PT referral pending with the PCP.")])
case("f17", "Overdue task and short minutes",
     tasks=[{"title": "Call MLTC plan about aide hours", "due": "2026-11-13", "status": "open"}] + T[1:],
     contacts=[{"date": "2026-11-17", "with": "family", "minutes": 12}])
case("f18", "Discharge logged, care plan not updated",
     events=[{"date": "2026-11-18", "type": "discharge"}],
     notes=[("2026-11-19", "Back home from the hospital on the 18th. Aide resumes Monday.")])
case("f19", "New family, no consent and short minutes", ccm_consent=None,
     contacts=[{"date": "2026-11-20", "with": "family", "minutes": 12}],
     notes=[("2026-11-20", "First call with the daughter. Collected the medication list and PCP name.")])

# Only the notes show the problem
case("f20", "Fall described as slipping, not logged", soft=["unlogged_event"],
     notes=[("2026-11-17", "Daughter mentioned Mom slipped getting out of the tub Saturday and bruised her hip. She did not want to make a fuss.")])
case("f21", "Overnight hospital stay named by hospital, not logged", soft=["unlogged_event"],
     notes=[("2026-11-19", "He spent Tuesday night at Lenox Hill after chest pains and was sent home Wednesday morning. Wife is relieved.")])
case("f22", "Dose change in plain words, not logged", soft=["unlogged_event"],
     notes=[("2026-11-18", "Dr. Shah bumped her lisinopril to 20 mg last week. She says she feels a little dizzy in the mornings.")])
case("f23", "Fall stated plainly, not logged", soft=["unlogged_event"],
     notes=[("2026-11-20", "She fell in the kitchen on 11/19. No injury, but she is nervous about the step down to the living room.")])
case("f24", "Hero promise with no task", soft=["promise_without_task"],
     notes=[("2026-11-17", "Aide hours are not enough on weekends. I'll call the MLTC plan Thursday to push for more aide hours.")])
case("f25", "Hero promise in other words, no task", soft=["promise_without_task"],
     notes=[("2026-11-18", "Told the family I would get the paratransit application in before Thanksgiving.")])
case("f26", "Hero promise covered by a task in other words",
     tasks=T + [{"title": "Schedule foot doctor visit", "due": "2026-11-30", "status": "open"}],
     notes=[("2026-11-17", "Toenail pain is back. I'll book the podiatry appointment for next week.")])
case("f27", "Caregiver strain in other words, no support task", soft=["caregiver_strain"],
     notes=[("2026-11-18", "Daughter said she has not slept a full night in weeks and her boss is asking questions about all the time off.")])
case("f28", "Caregiver strain stated plainly, no support task", soft=["caregiver_strain"],
     notes=[("2026-11-19", "Husband said he can't keep doing this alone. She needs help with every transfer now.")])
case("f29", "Overdue task and a fall described as a tumble", soft=["unlogged_event"],
     tasks=[{"title": "Order shower chair", "due": "2026-11-12", "status": "open"}] + T[1:],
     notes=[("2026-11-17", "Patient took a tumble on the front steps Thursday, scraped her knee. Neighbor helped her up.")])
case("f30", "Caregiver at the end of his rope and an untracked promise", soft=["promise_without_task", "caregiver_strain"],
     notes=[("2026-11-18", "Son is at the end of his rope with the night wandering. I'll send him the adult day program list this week.")])

if __name__ == "__main__":
    out = ROOT / "data" / "eval_cases.jsonl"
    out.write_text("".join(json.dumps(c) + "\n" for c in C), encoding="utf-8")
    from collections import Counter
    print(len(C), Counter(c["group"] for c in C))
    for c in C:
        print(c["id"], c["expected"]["flags"])
