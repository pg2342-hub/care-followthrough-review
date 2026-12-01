# Care follow-through review

[![ci](https://github.com/pg2342-hub/care-followthrough-review/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/care-followthrough-review/actions/workflows/ci.yml)

Demo page: https://pranavgudise.dev/care-followthrough-review/

A weekly review for the lead of a team of senior care managers. It checks each family's record, reads the care manager's notes, and lists the families who are slipping, with the reason and a next step for each. The lead confirms or dismisses every flag.

## What it flags

From the record (rules, no model):
- an open task more than two days past due
- no contact with the patient or family in 14 days
- under 20 CCM minutes this month with a week left (Medicare's monthly minimum for Chronic Care Management billing)
- no CCM consent on file
- a fall, ER visit or discharge since the care plan was last updated

From the notes (Claude Opus 5.5, structured outputs, effort low):
- a fall, ER visit, hospital stay or medication change the notes report and the record does not
- a promise the care manager made with no task to track it
- a family caregiver who says they cannot keep up, with no support task

## Design

The model reads; rules decide. `review/soft_claude.py` returns note signals, each with a quote. `review/decide.py` drops any signal whose quote is not in the notes, and the record checks in `review/hard.py` never depend on the model.

Two baselines use the same record checks: **record checks only** (nobody reads the notes) and **keyword rules** over the notes.

## Eval and gate

30 hand-written families (`data/eval_cases.jsonl`: 12 on track, 8 the record shows, 10 only the notes show), graded with [golive-gate](https://github.com/pg2342-hub/golive-gate) over 3 runs.

Gate (`gate.yml`): at least 28 of 30 families with exactly the right reasons on every run, and no family that needs review marked on track (critical check).

| Setup | Result |
|---|---|
| Record checks only | NO-GO, 20 of 30, 9 families missed |
| Keyword rules | NO-GO, 16 of 30, 5 families missed |
| Claude reads the notes | GO, 30 of 30 on all 3 runs, none missed, about $0.006 and 1 s per family (recorded runs in `runs/claude`) |

## A review week

`data/week.jsonl` is a 120-family caseload across 8 care managers built from the same patterns. `scripts/score_week.py` reports families caught, missed and falsely flagged for each setup, the reasons the lead would act on, and a review queue per care manager.

## Run it

```
pip install -r requirements.txt
python -m pytest -q tests
golive run golive.yml --agent agent:keyword_rules --out reports/keyword_rules
ANTHROPIC_API_KEY=... python scripts/record_claude.py      # live runs, about 210 calls
golive run golive.yml --agent agent:claude_replay --out reports/claude
python scripts/score_week.py && python scripts/build_demo.py
```

The `claude runs` workflow does the live recording in GitHub Actions with the `ANTHROPIC_API_KEY` repository secret and commits the results.

## Data

Everything is synthetic. Every family, care manager, provider and note is invented, and no patient data is used.
