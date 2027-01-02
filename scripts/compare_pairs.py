#!/usr/bin/env python3
"""v1 beside the two-lect experiments: the same root rule (scripts/shared_words.py) on all 36 daughters and on
pairs alone (``shared_words.py --lects es,pt``).

    .venv/bin/python scripts/compare_pairs.py es_pt it_fr ro_rm

Writes docs/eval/pairs.html: each run's numbers, then the commonest Bible words in each.
"""

from __future__ import annotations

import html
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "eval" / "pairs.html"
ROWS = 60
NAMES = {"es": "Spanish", "pt": "Portuguese", "it": "Italian", "fr": "French", "ro": "Romanian", "rm": "Romansh"}


def run(tag: str | None) -> tuple[dict, dict, dict]:
    """(summary, words, pool) of v1 (tag None) or of a pair."""
    out = ROOT / "data" / ("shared_words.json" if tag is None else f"mix/{tag}.json")
    cache = ROOT / "data" / "shared_words" / ("" if tag is None else tag) / "families.pkl"
    data = json.loads(out.read_text(encoding="utf-8"))
    pool, _ = pickle.loads(cache.read_bytes())
    return data["summary"], data["words"], pool


def main() -> None:
    tags = sys.argv[1:] or ["es_pt", "it_fr", "ro_rm"]
    runs = {"v1": run(None), **{t: run(t) for t in tags}}
    label = {"v1": "v1, 36 daughters", **{t: " + ".join(NAMES.get(l, l) for l in t.split("_")) for t in tags}}
    esc = html.escape
    facts = [("roots", "words", "{:,}"), ("syllables a root", "syllables_a_root", "{}"),
             ("one syllable", "one_syllable_percent", "{}%"), ("homophones", "homophones_percent", "{}%"),
             ("near misses", "near_miss_percent", "{}%"),
             ("recognised by, on average", "recognised_by_mean", "{}"),
             ("recognised by one daughter only", "recognised_by_one_percent", "{}%")]
    head = "".join(f"<th>{esc(label[k])}" for k in runs)
    numbers = "".join(f"<tr><td>{name}" + "".join(f"<td class=n>{fmt.format(runs[k][0][key])}" for k in runs)
                      for name, key, fmt in facts)
    v1_words = runs["v1"][1]
    order = sorted(v1_words, key=lambda w: v1_words[w]["rank"])[:ROWS]
    rows = []
    for w in order:
        cells = [f"<td>{esc(w)}<td class=g>{esc(v1_words[w]['gloss'][:40])}"]
        for k, (_, words, pool) in runs.items():
            o = words.get(w)
            if not o or "spelling" not in o:
                cells.append("<td class=x>–")
                continue
            lects = k.split("_") if k != "v1" else ("es", "pt", "fr", "it", "ro")
            said = " · ".join(pool[w]["first"].get(l, "–") for l in lects)
            cells.append(f"<td><b>{esc(o['spelling'])}</b><br><span class=f>{esc(said)}</span>")
        rows.append("<tr>" + "".join(cells))
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>v1 and the two-lect experiments</title>
<style>
body {{ margin:0; background:#fbfbfa; color:#1d2329; font:15px/1.5 "Charis SIL","Iowan Old Style",Georgia,serif; }}
main {{ max-width:1180px; margin:0 auto; padding:36px 24px 80px; }}
h1 {{ font-size:28px; margin:0 0 6px; }} h2 {{ font-size:20px; margin:36px 0 8px; }}
p {{ max-width:820px; color:#4a535c; }}
table {{ border-collapse:collapse; width:100%; }}
th, td {{ text-align:left; padding:5px 10px; border-bottom:1px solid #e3e6ea; vertical-align:top; }}
th {{ font-family:-apple-system,"Segoe UI",sans-serif; font-size:13px; color:#6b7580; font-weight:600; }}
td.n {{ font-variant-numeric:tabular-nums; }} td.g, .f {{ color:#6b7580; font-size:13px; }} td.x {{ color:#b0b6bc; }}
</style></head><body><main>
<h1>v1 and the two-lect experiments</h1>
<p>The same rule picks every root (<code>scripts/shared_words.py</code>): fewest syllables, then no homophones,
then the form the most daughters recognise. v1 runs it on all 36 daughters, with your hand-picked words and verbs
kept out of its reach; each pair runs it on two daughters alone, nothing picked by hand. With two daughters a form
can be recognised by two at most, so the floor is what two can give.</p>
<h2>The numbers</h2>
<table><thead><tr><th>{head}</tr></thead><tbody>{numbers}</tbody></table>
<h2>The {ROWS} commonest Bible words</h2>
<p>Each pick, and below it what the daughters say (v1: Spanish · Portuguese · French · Italian · Romanian).</p>
<table><thead><tr><th>Latin<th>meaning{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>
</main></body></html>
"""
    PAGE.write_text(page, encoding="utf-8")
    print(f"wrote {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
