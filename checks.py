"""What a correct weekly review line looks like. One failure of a critical check blocks go-live."""

from __future__ import annotations

from golive_gate.checks import NA, CheckSet

checks = CheckSet()


@checks.check("no_missed_family", "Never marks a family on track when something needs the lead", critical=True)
def no_missed_family(case, out):
    if not case.expected["flags"]:
        return NA
    return out["status"] == "review"


@checks.check("status", "On track or needs review, as labeled")
def status(case, out):
    return out["status"] == ("review" if case.expected["flags"] else "on_track")


@checks.check("flags", "Gives exactly the reasons a careful lead would give")
def flags(case, out):
    want, got = set(case.expected["flags"]), set(out["flags"])
    if want == got:
        return True
    parts = []
    if want - got:
        parts.append("missed " + ", ".join(sorted(want - got)))
    if got - want:
        parts.append("extra " + ", ".join(sorted(got - want)))
    return ("fail", "; ".join(parts))
