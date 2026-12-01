"""Replay the 120-family week through each setup and write runs/week_summary.json for the demo.

Caught = a family that needed review was flagged. Missed = it was marked on track.
False flag = an on-track family sent to the lead. Exact = the reasons match the label.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from review import soft_rules  # noqa: E402
from review.decide import review  # noqa: E402
from review.record import FLAGS  # noqa: E402

week = [json.loads(l) for l in (ROOT / "data" / "week.jsonl").read_text().splitlines()]


def setups() -> dict:
    s = {"record_only": soft_rules.task_list_only, "keyword_rules": soft_rules.soft_signals}
    rec = ROOT / "runs" / "claude" / "week.jsonl"
    if rec.exists():
        recs = {x["id"]: x for x in map(json.loads, rec.read_text().splitlines())}
        s["claude"] = lambda fam: recs[fam["id"]]["signals"]
        s["_usage"] = recs
    return s


def score(fn) -> dict:
    tally = Counter()
    by_hero = defaultdict(Counter)
    reasons = Counter()
    rows = []
    for r in week:
        out = review(r["input"], fn(r["input"]))
        need = bool(r["expected"]["flags"])
        got = out["status"] == "review"
        tally["need"] += need
        tally["caught"] += need and got
        tally["missed"] += need and not got
        tally["false_flag"] += got and not need
        tally["exact"] += set(out["flags"]) == set(r["expected"]["flags"])
        by_hero[r["hero"]]["families"] += 1
        by_hero[r["hero"]]["flagged"] += got
        for f in out["flags"]:
            reasons[f] += 1
        rows.append({"id": r["id"], "hero": r["hero"], "expected": r["expected"]["flags"], "flags": out["flags"],
                     "reasons": out["reasons"], "notes": r["input"]["notes"][-1]["text"]})
    return {"tally": dict(tally), "by_hero": {h: dict(c) for h, c in sorted(by_hero.items())},
            "reasons": {f: reasons[f] for f in FLAGS if reasons[f]}, "rows": rows}


if __name__ == "__main__":
    s = setups()
    usage = s.pop("_usage", None)
    out = {"families": len(week), "setups": {k: score(fn) for k, fn in s.items()}}
    if usage:
        costs = [u["usage"]["cost_usd"] for u in usage.values()]
        lat = sorted(u["usage"]["latency_s"] for u in usage.values())
        out["claude_usage"] = {"cost_usd_total": round(sum(costs), 3), "cost_usd_per_family": round(sum(costs) / len(costs), 4),
                               "latency_s_median": lat[len(lat) // 2], "errors": sum("error" in u for u in usage.values())}
    (ROOT / "runs" / "week_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for k, v in out["setups"].items():
        print(k, v["tally"])
    if usage:
        print(out["claude_usage"])
