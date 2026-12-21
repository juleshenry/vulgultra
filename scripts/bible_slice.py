#!/usr/bin/env python3
"""A slice of the Bible's word list as a grid the root pipeline can read: the meanings commonest today.

The test bench is 213 meanings. This takes the next ones from the Bible's
8,069 (``data/bible/lexicon/forms/{lect}.tsv``), commonest first by
present-day speech (``data/meaning_frequency.tsv``), and writes them in the
Bible-grid format ``vulgultra.pipeline prep --bible-grid`` merges beside the
213. It is an experiment: nothing here is a pick, and the output goes under
the ignored ``data/experiments/``.

A row is a meaning, so:

- **Left out:** small words, numerals and other closed classes (picked by hand,
  step 2), a meaning with a present-day count from fewer than ``--min-langs``
  of the five anchor languages (one language's count is often an alignment
  error), and a row with forms in fewer than ``--min-lects`` lects.
- **One meaning, one row.** A row whose forms in the five anchor languages
  match a test meaning's in three of them is that meaning (*sol* is "sun") and
  is left out; of two Bible rows that match each other so (*domus*, *casa*),
  the commoner one stays.
- **A lect's forms** are those ``scripts/bible_coverage.py`` counts as firm: a
  reflex, etymology, cognate note, translation table or the lect's Bible gives
  it, or two sources do, one a dictionary gloss. A reflex tells descent, not
  meaning: where a lect has a form its Bible, a translation table or a
  dictionary gloss gives for the meaning, a form only descent gives is
  dropped (French *rien* under *res*, Italian *duomo* under *domus*). Then,
  where a lect has a form two sources give, its forms with one source go.

    .venv/bin/python scripts/bible_slice.py --top 1000
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vulgultra.pipeline_constants import BIBLE_GRID_SCHEMA  # noqa: E402
from vulgultra.romance_swadesh import SOURCE_LANGS, concepts as swadesh_concepts  # noqa: E402

FORMS = ROOT / "data" / "bible" / "lexicon" / "forms"
FREQUENCY = ROOT / "data" / "meaning_frequency.tsv"
ANCHORS = ("es", "fr", "it", "pt", "ro")
STATED = ("reflex", "etymology", "cognate", "translation", "bible")
SMALL = {"pron", "prep", "conj", "det", "article", "particle", "postp", "intj", "num", "phrase", "pos"}
KEEP_POS = {"noun", "verb", "adj", "adv"}
# Evidence for the meaning, not only for descent from the Latin word.
SENSE = ("bible:", "translation:", "gloss:")
MAX_FORMS = 4
SAME = 3   # anchor languages that must agree for two rows to be one meaning


def norm(text: str) -> str:
    return unicodedata.normalize("NFC", text.strip()).lower()


def read_rows() -> list[dict]:
    with FREQUENCY.open(encoding="utf-8") as stream:
        rows = [r for r in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE) if r["modern_rank"]]
    return sorted(rows, key=lambda r: int(r["modern_rank"]))


def lect_forms(wanted: set[str]) -> dict[str, dict[str, list[tuple[str, str, int]]]]:
    """Latin word → lect → firm forms as (form, route, witnesses), strongest first."""
    out: dict[str, dict[str, list[tuple[str, str, int]]]] = collections.defaultdict(dict)
    for lect in SOURCE_LANGS:
        path = FORMS / f"{lect}.tsv"
        if not path.is_file():
            continue
        cells: dict[str, list[tuple[str, str, int]]] = collections.defaultdict(list)
        with path.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                latin = row["latin"]
                if latin not in wanted:
                    continue
                form = norm(row["form"])
                if not form or " " in form or any(ch.isdigit() for ch in form) or form.strip("-'") != form:
                    continue
                n = int(row["witnesses"] or 0)
                via = row["via"].split()
                firm = row["route"] in STATED or n >= 2 and any(v.startswith("gloss:") for v in via)
                sense = any(v.startswith(SENSE) for v in via)
                if firm and all(form != f for f, _, _, _ in cells[latin]):
                    cells[latin].append((form, row["route"], n, sense))
        for latin, forms in cells.items():
            if any(sense for *_, sense in forms):
                forms = [x for x in forms if x[3]]
            if any(n >= 2 for _, _, n, _ in forms):
                forms = [x for x in forms if x[2] >= 2]
            out[latin][lect] = [x[:3] for x in forms[:MAX_FORMS]]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--top", type=int, default=1000, help="meanings to take, after the ones left out")
    ap.add_argument("--min-langs", type=int, default=2, help="anchor languages behind the present-day count")
    ap.add_argument("--min-lects", type=int, default=10, help="lects with a firm form")
    ap.add_argument("--output", default=None)
    args = ap.parse_args()
    output = Path(args.output or ROOT / "data" / "experiments" / f"bible_grid_top{args.top}.json")

    rows = [r for r in read_rows() if int(r["langs"]) >= args.min_langs
            and (r["pos"].split(",")[0].strip() in KEEP_POS)]
    forms = lect_forms({r["latin"] for r in rows})

    swadesh_index: dict[str, dict[str, set[str]]] = {lang: collections.defaultdict(set) for lang in ANCHORS}
    for row in swadesh_concepts():
        for lang in ANCHORS:
            for form in str(row.get(lang) or "").split(","):
                if form.strip():
                    swadesh_index[lang][norm(form)].add(row["id"])
    kept_index: dict[str, dict[str, set[str]]] = {lang: collections.defaultdict(set) for lang in ANCHORS}

    def same_as(index: dict[str, dict[str, set[str]]], cells: dict) -> str | None:
        votes: collections.Counter = collections.Counter()
        for lang in ANCHORS:
            ids = set().union(*(index[lang].get(f, set()) for f, _, _ in cells.get(lang, [])))
            votes.update(ids)
        hit = [i for i, n in votes.most_common() if n >= SAME]
        return hit[0] if hit else None

    out_rows, skipped = [], collections.Counter()
    for r in rows:
        latin = r["latin"]
        cells = forms.get(latin, {})
        if sum(1 for lect in cells if cells[lect]) < args.min_lects:
            skipped["forms in too few lects"] += 1
            continue
        if same_as(swadesh_index, cells):
            skipped["a test meaning already"] += 1
            continue
        if same_as(kept_index, cells):
            skipped["a commoner Bible row already"] += 1
            continue
        cid = f"bib_{latin}"
        for lang in ANCHORS:
            for f, _, _ in cells.get(lang, []):
                kept_index[lang][f].add(cid)
        gloss = r["gloss"].split(";")[0].split(",")[0].strip() or latin
        out_rows.append({
            "id": cid, "gloss_en": gloss, "pos": r["pos"].split(",")[0].strip(),
            "latin": latin, "modern_rank": int(r["modern_rank"]), "per_million": float(r["median"]),
            "forms": {lect: [{"form": f, "evidence": f"bible-pool:{route}", "relation": "direct"}
                             for f, route, _ in cells[lect]] for lect in SOURCE_LANGS if cells.get(lect)},
        })
        if len(out_rows) >= args.top:
            break

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"schema": BIBLE_GRID_SCHEMA, "source": {
        "script": "scripts/bible_slice.py", "top": args.top, "min_langs": args.min_langs,
        "min_lects": args.min_lects, "skipped": dict(skipped)}, "concepts": out_rows},
        ensure_ascii=False, indent=1), encoding="utf-8")
    pos = collections.Counter(r["pos"] for r in out_rows)
    lects = sorted(len(r["forms"]) for r in out_rows)
    print(f"Wrote {output}: {len(out_rows)} meanings ({dict(pos)}), down to today's rank "
          f"{out_rows[-1]['modern_rank'] if out_rows else '-'}; lects a meaning: median {lects[len(lects) // 2]}; "
          f"left out: {dict(skipped)}")


if __name__ == "__main__":
    main()
