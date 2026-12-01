"""Setups graded by golive-gate. Each takes one family's record and returns the lead's review line.

task_list_only  hard checks only; nobody reads the notes (what a busy lead sees on a dashboard)
keyword_rules   hard checks plus keyword rules over the notes
claude_agent    hard checks plus Claude reading the notes (live; needs ANTHROPIC_API_KEY)
claude_replay   the recorded Claude outputs in runs/claude, graded offline in CI
Every setup goes through review.decide, so the hard checks and the evidence guardrail are shared.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from golive_gate.runner import Response

from review import soft_rules
from review.decide import review

RUNS = Path(__file__).resolve().parent / "runs" / "claude"


def task_list_only(fam: dict) -> dict:
    return review(fam, soft_rules.task_list_only(fam))


def keyword_rules(fam: dict) -> dict:
    return review(fam, soft_rules.soft_signals(fam))


def claude_agent(fam: dict):
    from review.soft_claude import extract

    signals, usage = extract(fam)
    out = review(fam, signals)
    out["usage"] = usage
    return Response(output=out, cost_usd=usage["cost_usd"])


_calls: dict[str, int] = defaultdict(int)


def _recorded(run: int) -> dict:
    path = RUNS / f"eval_run{run}.jsonl"
    return {r["id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def claude_replay(fam: dict):
    """Run k of a case uses the k-th recorded run, so three golive runs replay three live runs."""
    _calls[fam["id"]] += 1
    rec = _recorded(_calls[fam["id"]])[fam["id"]]
    out = review(fam, rec["signals"])
    out["usage"] = rec["usage"]
    return Response(output=out, cost_usd=rec["usage"]["cost_usd"])
