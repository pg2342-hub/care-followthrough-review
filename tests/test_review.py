import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from review.decide import grounded, review  # noqa: E402
from review.hard import ccm_minutes, hard_flags  # noqa: E402
from review.record import SOFT  # noqa: E402
from scripts.make_cases import BASE  # noqa: E402

CASES = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]


def fam(**kw):
    f = copy.deepcopy(BASE)
    f["id"] = "t"
    f.update(kw)
    return f


def test_base_family_is_on_track():
    assert hard_flags(fam()) == []
    assert review(fam(), [])["status"] == "on_track"


def test_minutes_count_only_this_month_up_to_review_date():
    f = fam(contacts=[{"date": "2026-10-30", "with": "family", "minutes": 60},
                      {"date": "2026-11-20", "with": "provider", "minutes": 19}])
    assert ccm_minutes(f) == 19
    assert "ccm_minutes_at_risk" in hard_flags(f)


def test_provider_calls_do_not_count_as_family_contact():
    f = fam(contacts=[{"date": "2026-11-20", "with": "provider", "minutes": 30}])
    assert "no_recent_contact" in hard_flags(f)


def test_event_after_plan_update_flags_plan():
    assert "plan_not_updated" in hard_flags(fam(events=[{"date": "2026-11-06", "type": "discharge"}]))
    assert "plan_not_updated" not in hard_flags(fam(events=[{"date": "2026-11-05", "type": "fall"}]))
    assert "plan_not_updated" not in hard_flags(fam(events=[{"date": "2026-11-09", "type": "med_change"}]))


def test_signal_without_a_real_quote_is_dropped():
    f = fam()
    s = {"type": "unlogged_event", "evidence": "she fell down the stairs", "why": "x"}
    assert not grounded(s, f)
    out = review(f, [s])
    assert out["status"] == "on_track" and out["dropped_signals"] == [s]


def test_model_cannot_remove_hard_flags_or_add_unknown_types():
    f = fam(ccm_consent=None)
    out = review(f, [{"type": "no_consent_ok", "evidence": "Weekly call", "why": "x"}])
    assert out["flags"] == ["no_consent"]


def test_eval_labels_agree_with_hard_checks():
    for c in CASES:
        hard = [x for x in c["expected"]["flags"] if x not in SOFT]
        assert hard == hard_flags(c["input"]), c["id"]


def test_eval_set_shape():
    assert len(CASES) == 30
    assert sum(not c["expected"]["flags"] for c in CASES) == 12
