"""Keyword rules over the notes: the baseline a team can build without a model.

They catch plain wording ("she fell", "I'll call") and miss paraphrases ("slipped getting out of
the tub", "spent the night at Lenox Hill"). They also fire on hypotheticals and old events.
"""

from __future__ import annotations

import re

from .record import REVIEW_DATE, d

EVENT_WORDS = {
    "fall": r"\b(fell|fall|falls)\b",
    "er_visit": r"\b(ER|emergency room|hospital|admitted)\b",
    "med_change": r"\b(new medication|started on|start (?:her|him) on|increased|dose|stopped)\b",
}
PROMISE = r"\b(I'll|I will)\b"
STRAIN = r"(overwhelm|exhausted|burn(?:ed|t)? out|can't keep|cannot keep)"
SUPPORT = r"(respite|support group|caregiver|day program)"
STOP = {"about", "their", "there", "would", "could", "after", "before", "today", "tomorrow", "friday",
        "monday", "tuesday", "wednesday", "thursday", "next", "week", "with", "from", "that", "this"}


def _recent_logged(fam: dict, etype: str) -> bool:
    types = {etype} | ({"discharge"} if etype == "er_visit" else set())
    return any(e["type"] in types and (REVIEW_DATE - d(e["date"])).days <= 30 for e in fam["events"])


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", s.lower()) if len(w) > 4 and w not in STOP}


def soft_signals(fam: dict) -> list[dict]:
    out = []
    for note in fam["notes"]:
        text = note["text"]
        for etype, pat in EVENT_WORDS.items():
            m = re.search(pat, text, re.I if etype != "er_visit" else 0)
            if m and not _recent_logged(fam, etype):
                out.append({"type": "unlogged_event", "evidence": m.group(0)})
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if re.search(PROMISE, sent):
                task_words = set().union(*(_words(t["title"]) for t in fam["tasks"])) if fam["tasks"] else set()
                if not (_words(sent) & task_words):
                    out.append({"type": "promise_without_task", "evidence": sent})
        if re.search(STRAIN, text, re.I) and not any(re.search(SUPPORT, t["title"], re.I) for t in fam["tasks"]):
            out.append({"type": "caregiver_strain", "evidence": re.search(STRAIN, text, re.I).group(0)})
    return out


def task_list_only(fam: dict) -> list[dict]:
    """What a team sees when it only watches the task list: no note signals at all."""
    return []
