"""Build docs/index.html from the golive reports and the week summary. Rerun after every recording."""

from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from review.record import FLAGS, SOFT  # noqa: E402

REPO = "care-followthrough-review"
CSS = (ROOT / "scripts" / "starter_css.css").read_text()
CASES = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
SETUPS = [
    ("claude", "Claude reads the notes", "Record checks plus Claude Opus 5.5 reading the Hero's notes"),
    ("keyword_rules", "Keyword rules", "Record checks plus keyword rules over the notes"),
    ("task_list_only", "Record checks only", "Dates, minutes, consent and events; nobody reads the notes"),
]
WEEK_KEYS = {"claude": "claude", "keyword_rules": "keyword_rules", "task_list_only": "record_only"}
SHORT = {"overdue_task": "Overdue task", "no_recent_contact": "No contact 14 days", "ccm_minutes_at_risk": "CCM minutes short",
         "no_consent": "No consent", "plan_not_updated": "Plan not updated", "unlogged_event": "Unlogged event",
         "promise_without_task": "Untracked promise", "caregiver_strain": "Caregiver strain"}
e = html.escape
ARIA = {"pass": "right", "fail": "wrong reasons", "crit": "missed a family that needed review"}
TAGS = {"pass": "right", "fail": "wrong", "crit": "missed family"}


def load(name):
    p = ROOT / "reports" / name / "results.json"
    return json.loads(p.read_text()) if p.exists() else None


def case_state(case):
    runs = case["runs"]
    if any("no_missed_family" in r["failed_checks"] for r in runs):
        return "crit"
    return "pass" if all(r["passed"] for r in runs) else "fail"


def flags_txt(flags):
    return ", ".join(SHORT[f] for f in flags) if flags else "On track"


def verdict_card(results):
    rows, n = [], len(CASES)
    for key, name, sub in SETUPS:
        r = results.get(key)
        if not r:
            rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div>'
                        '<div class="ch">Live run not recorded yet.</div><div class="vscore"></div><span></span></div>')
            continue
        states = {c["id"]: case_state(c) for c in r["cases"]}
        cells = "".join(f'<a class="cell {states[c["id"]]}" href="#{c["id"]}" data-case="{c["id"]}" '
                        f'aria-label="{e(name)} {c["id"]} {ARIA[states[c["id"]]]}"></a>' for c in CASES)
        passed = sum(s == "pass" for s in states.values())
        crit = sum(s == "crit" for s in states.values())
        go = r["decision"] == "go"
        rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div>'
                    f'<div class="strip" role="group" aria-label="{e(name)}: every family">{cells}</div>'
                    f'<div class="vscore"><b>{passed}</b><span>of {n} on all 3 runs<br>{crit} missed famil{"ies" if crit != 1 else "y"}</span></div>'
                    f'<span class="gate {"go" if go else "nogo"}">{"GO" if go else "NO-GO"}</span></div>')
    return ('<section class="verdict" aria-labelledby="verdict-h"><div class="vhead"><h2 id="verdict-h">Same 30 families, same gate</h2>'
            '<p>Gate: <b>28 of 30 families with exactly the right reasons on every run, and no family that needs review marked on track</b></p></div>'
            + "".join(rows) +
            '<div class="legend"><span><i class="pass"></i>Right on all 3 runs</span><span><i class="fail"></i>Wrong or extra reasons</span>'
            '<span><i class="crit"></i>Marked a slipping family on track</span><span>Each square is one family. Select one to read it.</span></div></section>')


def week_section(ws):
    if not ws:
        return ""
    n = ws["families"]
    keys = [k for k, _, _ in SETUPS if WEEK_KEYS[k] in ws["setups"]]
    names = {k: nm for k, nm, _ in SETUPS}
    need = ws["setups"][WEEK_KEYS[keys[-1]]]["tally"]["need"]
    # signature visual: one 120-square row per setup, ordered the same way, families that need review first
    order = sorted(ws["setups"][WEEK_KEYS[keys[-1]]]["rows"], key=lambda r: (not r["expected"], r["id"]))
    ids = [r["id"] for r in order]
    cols, sq, gap, L = 40, 13, 3, 0
    W = cols * (sq + gap)
    svg = []
    for k in keys:
        rows = {r["id"]: r for r in ws["setups"][WEEK_KEYS[k]]["rows"]}
        t = ws["setups"][WEEK_KEYS[k]]["tally"]
        rects = []
        for i, fid in enumerate(ids):
            r = rows[fid]
            x, y = (i % cols) * (sq + gap), (i // cols) * (sq + gap)
            needs, got = bool(r["expected"]), bool(r["flags"])
            cls = "c-caught" if needs and got else "c-missed" if needs else "c-false" if got else "c-ok"
            rects.append(f'<rect class="{cls}" x="{x + 1}" y="{y + 1}" width="{sq - 2}" height="{sq - 2}" rx="2"/>')
        H = 3 * (sq + gap)
        svg.append(f'<div class="wrow"><div class="vwho"><b>{e(names[k])}</b><span>{t["caught"]} of {need} caught, {t["missed"]} missed, {t["false_flag"]} false flags</span></div>'
                   f'<svg viewBox="0 0 {W} {H}" class="grid120" role="img" aria-label="{e(names[k])}: {t["caught"]} caught, {t["missed"]} missed, {t["false_flag"]} false flags">{"".join(rects)}</svg></div>')
    legend = ('<div class="legend"><span><i class="lg caught"></i>Needed review, flagged</span><span><i class="lg missed"></i>Needed review, marked on track</span>'
              '<span><i class="lg false"></i>On track, flagged anyway</span><span><i class="lg okc"></i>On track, left alone</span>'
              f'<span>Same {n} families in the same order in every row.</span></div>')
    main = keys[0]
    m = ws["setups"][WEEK_KEYS[main]]
    heroes = list(m["by_hero"].keys())
    seg = ('<div class="seg" role="radiogroup" aria-label="Pick a Hero">' + "".join(
        f'<button type="button" role="radio" aria-checked="{str(i == 0).lower()}" data-h="{e(h)}">{e(h)}&nbsp; <span>{m["by_hero"][h]["flagged"]}</span></button>'
        for i, h in enumerate(heroes)) + '</div>')
    queue = []
    for r in m["rows"]:
        if not r["flags"]:
            continue
        reasons = "".join(
            f'<li><b>{e(x["label"])}</b>. {e(x["next_step"])}.' + "".join(f'<q>{e(q)}</q>' for q in x["evidence"]) + '</li>'
            for x in r["reasons"])
        right = set(r["flags"]) == set(r["expected"])
        queue.append(f'<div class="qcard" data-h="{e(r["hero"])}"><div class="qhead"><span class="n">{r["id"]}</span>'
                     f'<span class="tag">{"matches the label" if right else "label: " + e(flags_txt(r["expected"]))}</span></div><ul>{reasons}</ul></div>')
    rs = m["reasons"]
    mx = max(rs.values()) if rs else 1
    bars = "".join(f'<div class="bar"><span>{e(SHORT[f])}</span><i class="{"soft" if f in SOFT else ""}" style="width:{100 * c / mx:.1f}%"></i><b>{c}</b></div>'
                   for f, c in sorted(rs.items(), key=lambda x: -x[1]))
    usage = ""
    if ws.get("claude_usage"):
        u = ws["claude_usage"]
        usage = f' Claude cost ${u["cost_usd_per_family"]:.3f} per family on average, {u["latency_s_median"]:.1f} s median, ${u["cost_usd_total"]:.2f} for the whole week.'
    return f'''<h2 id="week">A review week for 120 families</h2>
<p class="note">{n} synthetic families across 8 Heroes, built from the same record and note patterns as the eval, run once through each setup. {need} need the lead's attention; {sum(1 for r in order if r["expected"] and set(r["expected"]) <= set(SOFT))} of those show it only in the notes.{usage}</p>
<div class="chartcard">{"".join(svg)}{legend}</div>
<h3 class="ct">What the lead would act on this week ({e(names[main])})</h3>
<div class="bars">{bars}</div>
<p class="note">Green bars come from the record; ink bars come from the notes.</p>
<h3 class="ct" id="queue">Review queue by Hero</h3>
{seg}<div class="queue">{"".join(queue)}</div>'''


def case_rows(results):
    main = "claude" if results.get("claude") else "keyword_rules"
    by = {k: {c["id"]: c for c in r["cases"]} for k, r in results.items() if r}
    rows = []
    for c in CASES:
        cr = by[main][c["id"]]
        out = cr["runs"][0]["output"] or {}
        st = case_state(cr)
        others = " ".join(f'<span class="tag">{"keyword" if k == "keyword_rules" else "record only"}: {TAGS[case_state(by[k][c["id"]])]}</span>'
                          for k in ("keyword_rules", "task_list_only") if k in by and k != main)
        res_txt = {"pass": "Right on all 3 runs", "fail": "Wrong reasons", "crit": "Marked on track"}[st]
        why = ""
        if st != "pass":
            bad = [r for r in cr["runs"] if not r["passed"]][0]
            why = "; ".join(f'{v["reason"] or k}' for k, v in bad["verdicts"].items() if v["result"] == "fail")
        fam = c["input"]
        rec = (f'<div class="doc"><b>Record</b><p>Consent: {e(fam["ccm_consent"] or "none")}. Care plan updated {e(fam["care_plan_updated"])}. '
               f'Events: {e(", ".join(x["type"] + " " + x["date"] for x in fam["events"]) or "none")}.</p>'
               f'<p>Tasks: {e("; ".join(t["title"] + " (" + t["status"] + ", due " + t["due"] + ")" for t in fam["tasks"]))}.</p>'
               f'<p>Contacts: {e("; ".join(x["date"] + " " + x["with"] + " " + str(x["minutes"]) + " min" for x in fam["contacts"]))}.</p></div>')
        notes = "".join(f'<p><span class="n">{e(x["date"])}</span> {e(x["text"])}</p>' for x in fam["notes"])
        ev = "".join(f'<q>{e(q)}</q>' for x in out.get("reasons", []) for q in x["evidence"])
        detail = (f'<details><summary>Record, notes and review line</summary>{rec}<div class="doc"><b>Hero notes</b>{notes}</div>'
                  f'<div class="doc"><b>Review line</b><p>{e(flags_txt(out.get("flags", [])))}</p>{ev}</div></details>')
        rows.append(f'<tr id="{c["id"]}" data-tier="{c["group"].replace(" ", "")}" data-miss="{st != "pass"}"><td class="n">{c["id"]}</td>'
                    f'<td class="tx"><b>{e(c["title"])}</b>{detail}</td>'
                    f'<td>{e(flags_txt(c["expected"]["flags"]))}</td><td class="v {"ok" if st == "pass" else "bad" + (" crit" if st == "crit" else "")}">{res_txt}'
                    + (f'<div class="why">{e(why)}</div>' if why else "") + f'<div class="ch">{others}</div></td></tr>')
    counts = {g: sum(c["group"] == g for c in CASES) for g in ("on track", "record", "notes")}
    seg = ('<div class="seg" role="radiogroup" aria-label="Filter families">'
           f'<button type="button" role="radio" aria-checked="true" data-t="all">All&nbsp; <span>{len(CASES)}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="ontrack">On track&nbsp; <span>{counts["on track"]}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="record">Record shows it&nbsp; <span>{counts["record"]}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="notes">Only the notes show it&nbsp; <span>{counts["notes"]}</span></button>'
           '<button type="button" role="radio" aria-checked="false" data-t="miss">Misses</button></div>')
    return (f'<h2 id="detail">Every family</h2><p class="note">Results shown for {"Claude" if main == "claude" else "keyword rules"}; the tags show the other setups on the same family.</p>'
            + seg + f'<div class="scroll"><table class="t" id="cases"><thead><tr><th>#</th><th>Family</th><th>Right reasons</th><th>Result</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


PAGE_CSS = """
.strip{grid-template-columns:repeat(30,minmax(0,1fr));gap:3px}
.ct{margin:22px 0 8px;font:400 20px/1.2 var(--serif)}
.chartcard{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:14px 16px;display:grid;gap:14px}
.wrow{display:grid;grid-template-columns:15em 1fr;gap:14px;align-items:center}
.grid120{width:100%;height:auto;display:block}
.c-caught{fill:var(--green)}.c-missed{fill:var(--ink)}.c-false{fill:var(--paper);stroke:var(--ink);stroke-width:1.5}.c-ok{fill:var(--rule-soft)}
.legend i.lg{display:inline-block;width:11px;height:11px;border-radius:2px;margin-right:6px;vertical-align:-1px}
.lg.caught{background:var(--green)}.lg.missed{background:var(--ink)}.lg.false{border:1.5px solid var(--ink);background:var(--paper)}.lg.okc{background:var(--rule-soft)}
.bars{display:grid;gap:8px;margin-top:10px}.bar{display:grid;grid-template-columns:11em 1fr 2.5em;align-items:center;gap:10px;font-size:14px}
.bar i{display:block;height:12px;border-radius:3px;background:var(--green)}.bar i.soft{background:var(--ink)}.bar b{font:400 13px var(--mono);text-align:right}
.queue{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin-top:12px}
.qcard{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:12px 14px;font-size:14px}
.qhead{flex-wrap:wrap}.qcard .tag,#cases .tag{white-space:normal;max-width:100%}
.qcard ul{margin:8px 0 0;padding-left:18px;display:grid;gap:6px}.qhead{display:flex;justify-content:space-between;gap:8px;align-items:center}
q{display:block;margin-top:4px;color:var(--ink-2);font-style:italic}
.doc{border:1px solid var(--rule-soft);border-radius:10px;padding:10px 12px;margin-top:8px;background:#fff;font-size:14px}
.doc p{margin:6px 0 0}
details summary{cursor:pointer;color:var(--ink-2);font-size:13px;margin-top:6px}
.scroll{overflow-x:auto;max-width:100%}#cases td{vertical-align:top}
@media (max-width:700px){.wrow{grid-template-columns:1fr}.bar{grid-template-columns:8.5em 1fr 2em}}
"""

SCRIPT = """<script>
const seg=[...document.querySelectorAll('.seg button[data-t]')];
seg.forEach(b=>b.addEventListener('click',()=>{
 seg.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 const t=b.dataset.t;document.querySelectorAll('#cases tbody tr').forEach(r=>r.hidden=!(t==='all'||r.dataset.tier===t||(t==='miss'&&r.dataset.miss==='True')));
}));
const hs=[...document.querySelectorAll('.seg button[data-h]')];
function showHero(h){hs.forEach(x=>x.setAttribute('aria-checked',String(x.dataset.h===h)));
 document.querySelectorAll('.qcard').forEach(q=>q.hidden=q.dataset.h!==h);}
hs.forEach(b=>b.addEventListener('click',()=>showHero(b.dataset.h)));
if(hs.length)showHero(hs[0].dataset.h);
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{
 document.querySelectorAll('#cases tr.lit').forEach(r=>r.classList.remove('lit'));
 const row=document.getElementById(c.dataset.case); if(row){row.hidden=false;row.classList.add('lit');}
}));
</script>"""


def main():
    results = {k: load(k) for k, _, _ in SETUPS}
    wsp = ROOT / "runs" / "week_summary.json"
    ws = json.loads(wsp.read_text()) if wsp.exists() else None
    claude = results.get("claude")
    desc = "Weekly follow-through review for a senior care caseload: record checks plus Claude reading care notes for what the record missed."
    if claude:
        st = [case_state(c) for c in claude["cases"]]
        desc = (f"With Claude reading the notes, the weekly review gets {st.count('pass')} of 30 families exactly right on every run "
                f"and misses {st.count('crit')}; record checks and keyword rules fail the gate.")
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Care follow-through review</title><meta name="description" content="{e(desc)}">
<style>{CSS}{PAGE_CSS}</style></head><body><main>
<div class="head"><h1>Care follow-through review</h1>
<p class="lead">A weekly review for the lead of a team of senior care managers. It checks every family's record and reads the care manager's notes, then lists the families who are slipping, why, and the next step, so the lead can act before the family notices.</p></div>
{verdict_card(results)}
<div class="layout"><div class="content">
<h2 id="why">Why it matters</h2>
<p class="point">Most of what slips is in the notes, not the record: a fall described as "slipped getting out of the tub", a promise to call the plan on Thursday with no task behind it, a daughter who has not slept in weeks. <b>A family marked on track when it is not is the expensive mistake</b>, so the gate blocks go-live on a single miss. The model only reads the notes and must quote them; the record checks never depend on it.</p>
<h2 id="how">How it works</h2>
<ol class="note"><li>Record checks: overdue tasks, no contact with the patient or family in 14 days, under 20 CCM minutes with a week left in the month, no consent on file, and a fall, ER visit or discharge since the care plan was last updated.</li>
<li>Note reading: Claude reads the notes next to the record and reports three things the record does not show (an unlogged fall, ER visit, hospital stay or medication change; a promise with no task; caregiver strain with no support), each with a quote.</li>
<li>Guardrail and output: a signal without a real quote from the notes is dropped. Each flagged family gets its reasons and a next step, and the lead confirms or dismisses every flag.</li></ol>
{week_section(ws)}
{case_rows(results)}
</div>
<aside class="side" aria-label="About this build">
<nav aria-label="On this page"><a href="#why">Why it matters</a><a href="#how">How it works</a>{'<a href="#week">A review week</a><a href="#queue">Review queue</a>' if ws else ""}<a href="#detail">Every family</a></nav>
<div><h3>Data</h3><p>Everything is synthetic: 30 hand-written families with records and care notes, and a 120-family week built from the same patterns. Every family, Hero, provider and note is invented; no patient data is used. The 20-minute monthly CCM minimum is Medicare's billing rule. Scoring uses golive-gate.</p></div>
<div><h3>Run it yourself</h3><p>Python 3.12. Baselines need no key; live runs need ANTHROPIC_API_KEY.</p><pre>pip install -r requirements.txt
golive run golive.yml --agent agent:keyword_rules
python scripts/record_claude.py</pre></div>
<div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div>
</aside></div></main>{SCRIPT}</body></html>'''
    (ROOT / "docs").mkdir(exist_ok=True)
    out = ROOT / "docs" / "index.html"
    out.write_text(page, encoding="utf-8")
    (ROOT / "docs" / ".nojekyll").write_text("")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_chrome.py"), str(out), "--repo", REPO], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
