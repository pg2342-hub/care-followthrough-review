"""Combine the hard checks with note signals into the lead's review line for one family."""

from __future__ import annotations

import re

from .hard import hard_flags
from .record import FLAGS, HARD, NEXT_STEP, SOFT


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def grounded(signal: dict, fam: dict) -> bool:
    """A signal counts only if its evidence is really in one of the notes."""
    ev = _norm(signal.get("evidence") or "")
    return bool(ev) and any(ev in _norm(n["text"]) for n in fam["notes"])


def review(fam: dict, signals: list[dict]) -> dict:
    flags = list(hard_flags(fam))
    kept, dropped = [], []
    for s in signals:
        if s.get("type") in SOFT and grounded(s, fam):
            kept.append(s)
            if s["type"] not in flags:
                flags.append(s["type"])
        else:
            dropped.append(s)
    flags = [f for f in HARD + SOFT if f in flags]
    return {
        "status": "review" if flags else "on_track",
        "flags": flags,
        "reasons": [{"flag": f, "label": FLAGS[f], "next_step": NEXT_STEP[f],
                     "evidence": [s["evidence"] for s in kept if s["type"] == f]} for f in flags],
        "dropped_signals": dropped,
    }
