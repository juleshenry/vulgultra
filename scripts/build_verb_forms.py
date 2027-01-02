#!/usr/bin/env python3
"""Every working verb form on one page, and nothing else: docs/eval/verb_forms.html.

The forms are those of the picker page (docs/eval/verb_ending_candidates.html)
over verb_ending_notes.txt. A regular class is shown on a sample verb, its stem
greyed. A form whose note starts with "?" is tentative and is shown in italics.

Opened in the browser the picks were made in, the page also shows picks that
were not saved yet: it reads what the picker keeps there and, slot by slot,
shows whichever was written last.

    .venv/bin/python3 scripts/build_verb_forms.py
"""

from __future__ import annotations

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build_verb_picks as picks  # noqa: E402
import verb_ending_candidates as vec  # noqa: E402

OUTPUT = ROOT / "docs" / "eval" / "verb_forms.html"
PERSONS = ("I", "you", "he, she", "we", "you all", "they")
# section, heading, gloss, sample stem; the sample verbs are only samples
GROUPS = (
    ("Irregular", (("esse", "esse", "to be", ""), ("stare", "stare", "to stand, be", ""),
                   ("tenere", "tenere", "to have, hold", ""), ("habere", "avere", "to have", ""))),
    ("Irregular, after those four", (("dare", "dare", "to give, like stare", ""), ("andare", "andare", "to go, mostly like stare in the present", ""),
                                     ("savere", "savere", "to know, like avere", ""), ("venire", "venire", "to come, like tenere", ""),
                                     ("ponere", "ponere", "to put, like tenere", ""))),
    ("Regular", (("a", "-ar", "cantar", "cant"), ("e", "-er", "manjer", "manj"),
                 ("re", "-ere", "vivere", "viv"), ("i", "-ir", "ecrir", "ecr"))),
)
LABEL = {
    "indicative.present": "present", "indicative.imperfect": "imperfect", "indicative.preterite": "preterite",
    "indicative.future": "future", "indicative.pluperfect": "pluperfect", "subjunctive.present": "subj. present",
    "subjunctive.imperfect": "subj. imperfect", "subjunctive.future": "subj. future",
    "conditional": "conditional", "imperative": "imperative",
}


def slots() -> dict[str, dict]:
    """{"stare/indicative.present/1sg": {text, at}}: the notes, and over them the picker page."""
    named, _ = vec.load_named()
    regular, _ = vec.load_regular()
    out = {k: {"text": t, "at": ""} for k, t in picks.noted(picks.parse(picks.DEFAULT_NOTES), named, regular).items()}
    out.update(vec.read_picks()["picks"])
    return out


def table(section: str, title: str, gloss: str, stem: str, found: dict) -> str:
    rows = []
    for tam in vec.TAMS:
        cells = []
        for slot in vec.PERSON_SLOTS:
            pick = found.get(f"{section}/{tam}/{slot}", {"text": "", "at": ""})
            cells.append(f'<td data-key="{section}/{tam}/{slot}" data-at="{html.escape(pick["at"])}" '
                         f'data-stem="{stem}">{html.escape(pick["text"])}</td>')
        rows.append(f'<tr><th scope="row">{LABEL[tam]}</th>{"".join(cells)}</tr>')
    return (f'<section id="{section}"><h3>{title} <small>{gloss}</small>'
            f'<a href="verb_ending_candidates.html#{section}">change</a></h3><div class="wrap"><table><thead><tr><th></th>'
            + "".join(f'<th scope="col">{p}</th>' for p in PERSONS)
            + f'</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>')


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Verb forms</title>
<style>
:root { color-scheme: light dark; --bg: #fbfaf7; --panel: #fff; --ink: #1d1c1a; --muted: #6b675f; --line: #e4e0d8; --accent: #8a3b12; }
@media (prefers-color-scheme: dark) { :root { --bg: #161514; --panel: #1f1e1c; --ink: #ece9e2; --muted: #a39e94; --line: #34322e; --accent: #f0a36b; } }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 1500px; padding: 16px 20px 40px; background: var(--bg); color: var(--ink); font: 14px/1.35 system-ui, sans-serif; }
h1 { font-size: 1.3rem; margin: 0; }
p { color: var(--muted); margin: 4px 0 0; }
h2 { font-size: 1rem; margin: 22px 0 8px; }
h3 { font-size: 1.05rem; color: var(--accent); margin: 0 0 4px; display: flex; gap: 8px; align-items: baseline; }
h3 small { color: var(--muted); font-weight: 400; }
h3 a { margin-left: auto; font-size: .8rem; font-weight: 400; color: var(--muted); }
.group { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 620px), 1fr)); gap: 18px 24px; }
section { min-width: 0; }
.wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); }
table { width: 100%; border-collapse: collapse; }
th, td { text-align: left; padding: 3px 8px; white-space: nowrap; }
tbody tr { border-top: 1px solid var(--line); }
th { font-size: .78rem; font-weight: 500; color: var(--muted); }
td { font: 600 1rem "Iowan Old Style", Georgia, serif; }
td.try { font-style: italic; font-weight: 400; }
td i { font-style: inherit; font-weight: 400; color: var(--muted); }
td.none { color: var(--muted); font-weight: 400; }
@media print { h3 a { display: none; } section { break-inside: avoid; } body { font-size: 11px; } }
</style>
</head>
<body>
<h1>Verb forms</h1>
<p>Upright is picked, <em>italic</em> is tentative, · is still open. Regular classes are shown on a sample verb, its stem in grey.</p>
%s
<script>
(() => {
  let local = {};
  try { local = JSON.parse(localStorage.getItem("vulgultra.verb_picker.picks") || "{}") || {}; } catch (e) {}
  const cells = [...document.querySelectorAll("td[data-key]")].map(td => [td, td.textContent]);
  const draw = () => cells.forEach(([td, built]) => {
    const mine = local[td.dataset.key];
    const text = (mine && (mine.at || "") > td.dataset.at ? mine.text : built).trim();
    const form = text.replace(/\\s*[(\\[].*$/, ""), none = !form || form === "n/a";
    td.className = none ? "none" : /[(\\[]\\s*\\?/.test(text) ? "try" : "";
    td.replaceChildren();
    if (none) { td.textContent = form ? "–" : "·"; return; }
    if (td.dataset.stem) { const i = document.createElement("i"); i.textContent = td.dataset.stem; td.append(i); }
    td.append(td.dataset.stem ? form.replace(/^-|^∅$/, "") : form);
  });
  draw();
  // the picker open in another tab: follow it
  addEventListener("storage", e => {
    if (e.key !== "vulgultra.verb_picker.picks") return;
    try { local = JSON.parse(e.newValue || "{}") || {}; } catch (err) { return; }
    draw();
  });
})();
</script>
</body>
</html>
"""


def main() -> int:
    found = slots()
    body = "".join(
        f'<h2>{name}</h2><div class="group">{"".join(table(*verb, found) for verb in verbs)}</div>' for name, verbs in GROUPS
    )
    OUTPUT.write_text(PAGE.replace("%s", body), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
