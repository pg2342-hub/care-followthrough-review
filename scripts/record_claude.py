"""Record live Claude runs: three runs of the 30 eval families and one run of the 120-family week.

    ANTHROPIC_API_KEY=... python scripts/record_claude.py [--eval-runs 3] [--skip-week]

Writes runs/claude/eval_run{k}.jsonl and runs/claude/week.jsonl (signals + usage per family).
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import anthropic  # noqa: E402

from review.soft_claude import extract  # noqa: E402

OUT = ROOT / "runs" / "claude"


def record(rows: list[dict], path: Path, client) -> None:
    def one(r):
        err = ""
        for _ in range(3):
            try:
                signals, usage = extract(r["input"], client)
                return {"id": r["id"], "signals": signals, "usage": usage}
            except Exception as exc:  # retried, then recorded as an error
                err = f"{type(exc).__name__}: {exc}"
        return {"id": r["id"], "signals": [], "usage": {"cost_usd": 0, "latency_s": 0}, "error": err}

    with ThreadPoolExecutor(max_workers=6) as pool:
        res = list(pool.map(one, rows))
    path.write_text("".join(json.dumps(x) + "\n" for x in res), encoding="utf-8")
    cost = sum(x["usage"]["cost_usd"] for x in res)
    print(f"{path.name}: {len(res)} families, ${cost:.3f}, errors {sum('error' in x for x in res)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--eval-runs", type=int, default=3)
    ap.add_argument("--skip-week", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    client = anthropic.Anthropic()
    cases = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
    for k in range(1, a.eval_runs + 1):
        record(cases, OUT / f"eval_run{k}.jsonl", client)
    if not a.skip_week:
        week = [json.loads(l) for l in (ROOT / "data" / "week.jsonl").read_text().splitlines()]
        record(week, OUT / "week.jsonl", client)
