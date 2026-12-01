"""Write data/week.jsonl: one review week for a 120-family caseload across 8 Heroes.

Families are built from the same base record as the eval cases, with record problems and note
sentences drawn at random (seeded) from fixed banks. Labels come from how each family was built.
Every name, family and note is invented.
"""

from __future__ import annotations

import copy
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from review.hard import hard_flags  # noqa: E402
from review.record import HARD, SOFT  # noqa: E402
from scripts.make_cases import BASE  # noqa: E402

HEROES = ["Ana", "Marcus", "Priya", "Dolores", "Kevin", "Shira", "Tomas", "Grace"]

EVENT = [
    "Daughter mentioned he slipped on the bathroom mat Sunday and has a bruise on his arm.",
    "She fell getting out of bed Thursday night. No injury, but she is shaken.",
    "Spent Friday night at Eastside General for low blood sugar and came home Saturday.",
    "Dr. Kaur raised his metformin dose last week.",
    "PCP started her on a new blood thinner on the 12th.",
    "He took a tumble on the curb outside the pharmacy Tuesday and scraped his hands.",
    "Went to the ER on Wednesday for a nosebleed that would not stop, home the same night.",
    "Her cardiologist stopped the amlodipine because of ankle swelling.",
]
PROMISE = [
    "I'll call the pharmacy Monday to sort out the prior authorization.",
    "Told the son I would send the home care agency list by Friday.",
    "I'll follow up with the MLTC plan about the denied aide hours.",
    "Promised the daughter I would chase the wheelchair repair this week.",
    "I'll book the eye doctor before the end of the month.",
    "Said I would look into meal delivery options and call her back.",
]
STRAIN = [
    "Daughter said she is completely overwhelmed and does not know how long she can keep this up.",
    "Wife said she has not had a day off in two months and is falling asleep at work.",
    "Son said he cannot keep driving in three times a week, his job is on the line.",
    "Husband said he is exhausted from the night wandering.",
]
DECOY = [
    "Daughter asked what to do if he falls again. Reviewed the fall plan.",
    "No falls since the grab bars went in.",
    "Dose of his statin unchanged after the annual visit.",
    "Cardiologist may start a new medication if the echo is abnormal. Results due next month.",
    "Wife says the new aide schedule has made things much less overwhelming.",
    "Daughter: \"I will pick up the prescriptions myself on Saturday.\"",
    "She fell back in the spring and still uses the cane outdoors.",
    "Already called the pharmacy and the refill is ready for pickup.",
]
OPENERS = ["Weekly call with the daughter.", "Check-in with the patient.", "Call with the son.", "Call with the wife."]


def family(i: int, rng: random.Random) -> dict:
    fam = copy.deepcopy(BASE)
    fam["id"] = f"w{i:03d}"
    fam["hero"] = HEROES[i % len(HEROES)]
    soft, lines = [], [rng.choice(OPENERS)]
    if rng.random() < 0.07:
        fam["tasks"][1] = {"title": "Submit Medicaid renewal", "due": "2026-11-13", "status": "open"}
    if rng.random() < 0.05:
        fam["contacts"] = [{"date": "2026-11-03", "with": "family", "minutes": 25}]
    elif rng.random() < 0.06:
        fam["contacts"] = [{"date": "2026-11-16", "with": "family", "minutes": 14}]
    if rng.random() < 0.03:
        fam["ccm_consent"] = None
    if rng.random() < 0.05:
        fam["events"] = [{"date": "2026-11-16", "type": rng.choice(["fall", "discharge", "er_visit"])}]
        lines.append("Event on 11/16 is logged.")
    if rng.random() < 0.25:
        lines.append(rng.choice(DECOY))
    if rng.random() < 0.10:
        lines.append(rng.choice(EVENT)); soft.append("unlogged_event")
    if rng.random() < 0.10:
        lines.append(rng.choice(PROMISE)); soft.append("promise_without_task")
    if rng.random() < 0.08:
        lines.append(rng.choice(STRAIN)); soft.append("caregiver_strain")
    fam["notes"] = fam["notes"] + [{"date": "2026-11-18", "text": " ".join(lines)}]
    flags = [f for f in HARD + SOFT if f in set(hard_flags(fam)) | set(soft)]
    return {"id": fam["id"], "hero": fam["hero"], "input": fam, "expected": {"flags": flags}}


if __name__ == "__main__":
    rng = random.Random(1123)
    rows = [family(i, rng) for i in range(120)]
    (ROOT / "data" / "week.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    need = sum(bool(r["expected"]["flags"]) for r in rows)
    notes_only = sum(bool(r["expected"]["flags"]) and set(r["expected"]["flags"]) <= set(SOFT) for r in rows)
    print(f"{len(rows)} families, {need} need review, {notes_only} only through the notes")
