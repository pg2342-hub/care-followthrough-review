"""The model step: Claude reads the Hero's notes next to the structured record and returns
signals the record does not show. Each signal must quote the note it came from.

It only reports. review.decide keeps a signal only when its quote is really in the notes,
and the hard checks never depend on the model.
"""

from __future__ import annotations

import json
import os
import time

MODEL = os.environ.get("REVIEW_MODEL", "claude-opus-5-5")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price used for the cost column

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["signals"],
    "properties": {
        "signals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["type", "evidence", "why"],
                "properties": {
                    "type": {"type": "string", "enum": ["unlogged_event", "promise_without_task", "caregiver_strain"]},
                    "evidence": {"type": "string", "description": "Exact words copied from one note"},
                    "why": {"type": "string", "description": "One short sentence"},
                },
            },
        }
    },
}

SYSTEM = """You help the lead of a team of senior care managers ("Heroes") run a weekly review of each family on the caseload.
You get one family's structured record (events already logged, tasks, contacts) and the Hero's recent notes. Today is the review date in the record.
Report only what the notes show and the record does not. Use these three signal types and nothing else:

unlogged_event: the notes report that, within the 30 days before the review date, the older adult had a fall, an ER visit, a hospital or observation stay, or a medication that was started, stopped or changed in dose, AND that event is not already in the events list. Paraphrases count ("slipped getting out of the tub", "spent the night at the hospital", "bumped her dose"). Do not report hypotheticals, worries, plans ("may start her on"), things that did not happen ("no falls since"), unchanged medications, or events older than 30 days.

promise_without_task: the Hero committed to a specific future action (call, send, book, apply, follow up) and no task in the task list, open or done, covers that action, even in different words. A promise made by a family member is not the Hero's promise. An action the note says was already done is not a promise.

caregiver_strain: a family caregiver says they are overwhelmed, exhausted, cannot keep going, or that caregiving is hurting their sleep, health or job, AND no task offers them support (respite, a support group, a day program, more aide hours). Relief or improvement ("much less overwhelming now") is not strain.

For each signal, copy the exact words from the note as evidence. Report each signal type at most once. If nothing qualifies, return an empty list."""


def extract(fam: dict, client=None) -> tuple[list[dict], dict]:
    import anthropic

    client = client or anthropic.Anthropic()
    record = {k: fam[k] for k in ("review_date", "events", "tasks", "contacts", "notes")}
    t0 = time.time()
    msg = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": json.dumps(record, indent=1)}],
    )
    latency = time.time() - t0
    if msg.stop_reason == "refusal":
        raise RuntimeError("model declined the request")
    text = next(b.text for b in msg.content if b.type == "text")
    cost = msg.usage.input_tokens * PRICE_IN + msg.usage.output_tokens * PRICE_OUT
    return json.loads(text)["signals"], {"model": msg.model, "latency_s": round(latency, 2), "cost_usd": round(cost, 5),
                                         "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
