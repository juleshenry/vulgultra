#!/usr/bin/env python3
"""Modern words: the senses the Bible's list lacks, a root for each by the
same rule as the Bible's (scripts/shared_words.py; decision 6.6).

- **The senses** are the English Wiktionary's translation tables
  (data/sources/glottosphere/translations/english.tsv): one row a sense, with
  the daughters' words for it. Only one-word forms count (a phrase is built
  from its parts, not picked), and only nouns, verbs and adjectives: an
  adverb is a small word (picked by hand) or built from an adjective
  (*-mente*, decision 6.8). Left out: a word that is also a small word
  (*that*, *in*, *on*), a headword with a capital (*IT*), a letter's name,
  and a headword's lesser senses, those with under half the daughters of its
  best one (*go* as a board game, *tell* as a mound): the English count is
  the headword's, not the sense's. A sense needs ``MIN_DAUGHTERS`` daughters. They are taken commonest first,
  by the English word's count in the OpenSubtitles corpus
  (data/sources/frequency/en_50k.txt), then by how many daughters have one.
- **A sense the Bible already has keeps its Bible root**: where half or more
  of its daughters' words are the words of one Bible row, it is no new row
  (*bread* is *pan*). The same Latin word is not enough: *computer* (Spanish
  *computadora*) is not *computo*'s row (*contar*, "to count").
- **The family** of a new sense is found as the Bible's is
  (``shared_words.share``): the Latin word most of its daughters' forms are
  recorded as coming from, look-alikes joining. Where a group of forms that
  look alike is larger (*computer*, *tomato*: most daughters' forms are
  recorded as coming from no Latin word), it is the family.
- **Two senses are one row** where half or more of their forms coincide
  (*car* as a vehicle and *car* as a railway car).
- **The choice** is ``shared_words.choose``, tier by tier, with every Bible
  root and every hand-picked form taken first: no modern root takes one.

    .venv/bin/python scripts/modern_words.py              # 6,000 new rows, reusing the cached stages
    .venv/bin/python scripts/modern_words.py --rows 8000 --fresh

Writes data/modern_words.json and docs/eval/modern_words.html.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime
import json
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import shared_words as sw  # noqa: E402
from align_bible import resemblance, shape  # noqa: E402
from bible_slice import norm  # noqa: E402
from vulgultra.near_sounds import near_misses  # noqa: E402
from vulgultra.pipeline_constants import LANGUAGES  # noqa: E402

TABLE = ROOT / "data" / "sources" / "glottosphere" / "translations" / "english.tsv"
ENGLISH = ROOT / "data" / "sources" / "frequency" / "en_50k.txt"
CACHE = ROOT / "data" / "modern_words"
OUT = ROOT / "data" / "modern_words.json"
PAGE = ROOT / "docs" / "eval" / "modern_words.html"
POS = {"noun", "verb", "adj"}
SMALL = {"prep", "pron", "conj", "det", "article", "particle", "num", "contraction"}   # the hand-picked classes
MIN_DAUGHTERS = 3
ROWS = 6000

Seq = tuple[str, ...]


def stage(name: str, fresh: bool, make):
    path = CACHE / f"{name}.pkl"
    if path.is_file() and not fresh:
        return pickle.loads(path.read_bytes())
    print(f"{name}...", flush=True)
    made = make()
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(made))
    return made


def senses() -> list[dict]:
    """Every sense with one-word forms in ``MIN_DAUGHTERS`` daughters, commonest first."""
    counts = {}
    with ENGLISH.open(encoding="utf-8") as stream:
        for rank, line in enumerate(stream, 1):
            word, _, n = line.rstrip("\n").rpartition(" ")
            counts.setdefault(word, (rank, int(n)))
    by: dict[tuple[str, str, str], dict[str, list[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    latin: dict[tuple[str, str, str], set[str]] = collections.defaultdict(set)
    small: set[str] = set()
    with TABLE.open(encoding="utf-8") as stream:
        for r in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["pos"] in SMALL:
                small.add(r["headword"])
            if r["pos"] not in POS or not r["headword"].islower() or r["sense"].startswith("name of the letter"):
                continue
            form = norm(r["form"])
            if not form or " " in form or any(ch.isdigit() for ch in form) or form.strip("-'") != form:
                continue
            key = (r["headword"], r["pos"], r["sense"])
            if r["code"] == "la":
                latin[key].add(form)
            elif r["code"] in LANGUAGES and form not in by[key][r["code"]]:
                by[key][r["code"]].append(form)
    best = collections.Counter()
    for key, cells in by.items():
        best[key[0]] = max(best[key[0]], len(cells))
    out = []
    for key, cells in by.items():
        if 2 * len(cells) < best[key[0]]:
            continue
        if len(cells) < MIN_DAUGHTERS or key[0] not in counts or key[0] in small:
            continue
        rank, n = counts[key[0]]
        out.append({"key": key, "cells": dict(cells), "latin": sorted(latin[key]), "rank": rank, "count": n})
    return sorted(out, key=lambda s: (s["rank"], -len(s["cells"]), s["key"]))


def look_alikes(cells: dict[str, list[str]], shapes: dict) -> tuple[str | None, dict[str, str]]:
    """The largest group of forms that look alike, one a lect: (the form at its centre, lect → form)."""
    best: tuple[str | None, dict[str, str]] = (None, {})
    seen = {f: shapes.setdefault(f, shape(f)) for forms in cells.values() for f in forms}
    for centre in sorted(seen):
        group = {}
        for lect, forms in cells.items():
            hit = next((f for f in forms if resemblance(seen[centre], seen[f]) >= sw.LIKE), None)
            if hit:
                group[lect] = hit
        if len(group) > len(best[1]):
            best = (centre, group)
    return best


def rows_of(found: list[dict], descent: dict, bible: dict, wanted: int) -> tuple[dict, dict]:
    """(key → a new row, counts): senses commonest first, until ``wanted`` new rows. ``bible`` is the Bible's
    pool (shared_words' families stage)."""
    in_bible: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for word, p in bible.items():
        for lect, forms in p["forms"].items():
            for form in forms:
                in_bible[lect, form].add(word)
    shapes: dict = {}
    pool: dict[str, dict] = {}
    holders: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    kept_by_bible: dict[str, list[str]] = collections.defaultdict(list)
    for s in found:
        if len(pool) >= wanted:
            break
        cells = {lect: [(f, "translation", 1) for f in forms] for lect, forms in s["cells"].items()}
        _, latin, members = sw.share(cells, descent, shapes)
        hits = collections.Counter(w for cell in members.items() for w in in_bible[cell])
        word, n = hits.most_common(1)[0] if hits else (None, 0)
        if word and 2 * n >= len(members):
            kept_by_bible[word].append(f"{s['key'][0]}: {s['key'][2]}")
            continue
        centre, group = look_alikes(s["cells"], shapes)
        if len(group) > len(members):
            latin, members = None, group
        if len(members) < MIN_DAUGHTERS:
            continue
        mine = set(members.items())
        alike = collections.Counter(other for cell in mine for other in sorted(holders[cell]))
        twin = next((other for other, n in alike.most_common(1) if 2 * n >= len(mine)), None)
        head, pos, sense = s["key"]
        if twin:
            pool[twin]["meanings"].append(f"{head}: {sense}")
            continue
        key = f"{head}#{len(pool)}"
        pool[key] = {"meanings": [f"{head}: {sense}"], "pos": pos, "gloss": f"{head} ({sense})"[:90],
                     "first": members, "forms": {l: [f] for l, f in members.items()}, "daughters": len(members),
                     "by_descent": 0, "latin": latin, "today": -s["rank"], "count": s["count"]}
        for cell in mine:
            holders[cell].add(key)
    return pool, {"kept_by_bible": sum(map(len, kept_by_bible.values())), "bible_words_reused": len(kept_by_bible),
                  "senses_of_bible_words": dict(kept_by_bible)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", type=int, default=ROWS, help="new rows to make")
    ap.add_argument("--fresh", action="store_true", help="redo every stage")
    ap.add_argument("--output", default=str(OUT))
    ap.add_argument("--page", default=str(PAGE), help="'-' for no page")
    args = ap.parse_args()

    descent = pickle.loads((sw.CACHE / "descent.pkl").read_bytes())
    bible_out = json.loads(sw.OUT.read_text(encoding="utf-8"))["words"]
    bible, _ = pickle.loads((sw.CACHE / "families.pkl").read_bytes())
    from pinned_words import PINNED_VERBS, pinned

    found = stage("senses", args.fresh, senses)
    pool, counts = stage(f"rows{args.rows}", args.fresh, lambda: rows_of(found, descent, bible, args.rows))

    def read_sounds() -> dict:
        wanted: dict[str, set[tuple[str, str]]] = collections.defaultdict(set)
        for p in pool.values():
            for lect, forms in p["forms"].items():
                wanted[lect] |= {(form, p["pos"]) for form in forms}
        jobs = sorted(((l, sorted(f)) for l, f in wanted.items()), key=lambda job: -len(job[1]))
        with ProcessPoolExecutor(sw.WORKERS) as ex:
            return {l: seqs for l, seqs, _ in ex.map(sw.sounds_of, jobs)}

    def read_options() -> dict:
        jobs = []
        for key, p in pool.items():
            attested: dict[Seq, set[str]] = collections.defaultdict(set)
            for lect, forms in p["forms"].items():
                for form in forms:
                    if (form, p["pos"]) in sounds.get(lect, {}):
                        attested[sounds[lect][form, p["pos"]]].add(lect)
            if attested:
                jobs.append((key, p["pos"], dict(attested), tuple(LANGUAGES)))
        inventory = sorted({s for seqs in sounds.values() for seq in seqs.values() for s in seq})
        with ProcessPoolExecutor(sw.WORKERS, initializer=sw.configure, initargs=(inventory,)) as ex:
            return {w: o for part in ex.map(sw.options_of, [jobs[i::56] for i in range(56)]) for w, o in part.items()}

    sounds = stage(f"sounds{args.rows}", args.fresh, read_sounds)
    options = stage(f"options{args.rows}", args.fresh, read_options)

    # Every Bible root and hand-picked form is taken: a modern root takes none of them unless it has no other form.
    taken = set(pinned()) | {o["spelling"] for o in bible_out.values()}
    options = {w: [o for o in opts if o["spelling"] not in taken] or opts for w, opts in options.items()}
    senses_alike = sw.one_word_two_senses(pool, sounds)
    order = sorted(options, key=lambda w: (-pool[w]["today"], -pool[w]["count"], w))
    floors = {w: sw.floor_for(pool[w]["daughters"]) for w in order}
    chosen, homophones, proven = sw.choose(order, options, senses_alike, floors, sw.CEILING)
    clashes = sum(1 for o in chosen.values() if o["spelling"] in taken)

    n = len(chosen)
    near = near_misses({w: o["sounds"] for w, o in chosen.items()})
    summary = {
        "made": datetime.date.today().isoformat(), "words": n, "min_daughters": MIN_DAUGHTERS, "floor": sw.FLOOR,
        "ceiling_percent": sw.CEILING, "homophones_percent": round(100 * len(homophones) / n, 2),
        "near_worth": sw.NEAR_WORTH, "near_misses": len(near),
        "near_miss_percent": round(100 * len({w for pair in near for w in pair}) / n, 1),
        "syllables_a_root": round(sum(o["syllables"] for o in chosen.values()) / n, 2),
        "one_syllable_percent": round(100 * sum(o["syllables"] == 1 for o in chosen.values()) / n, 1),
        "recognised_by_one_percent": round(100 * sum(o["recognised_by"] == 1 for o in chosen.values()) / n, 1),
        "recognised_by_mean": round(sum(o["recognised_by"] for o in chosen.values()) / n, 2),
        "widely_shared": sum(pool[w]["daughters"] >= sw.WIDE for w in chosen),
        "no_latin_word": sum(pool[w]["latin"] is None for w in chosen), "same_as_a_taken_form": clashes,
        "over_ceiling": getattr(sw.choose, "over_ceiling", 0), "proven": proven,
        "taken_by_hand": len(taken), "verbs_by_hand": sorted(PINNED_VERBS), "curve": [],
        **{k: v for k, v in counts.items() if k != "senses_of_bible_words"},
    }
    Path(args.output).write_text(json.dumps({"summary": summary, "words": {
        w: {"rank": i, "gloss": pool[w]["gloss"], "pos": pool[w]["pos"], "daughters": pool[w]["daughters"],
            "latin": pool[w]["latin"], "meanings": pool[w]["meanings"], "homophone": w in homophones,
            **{k: v for k, v in chosen[w].items() if k not in ("excess", "units")}}
        for i, w in enumerate(order, 1)},
        "senses_of_bible_words": {w: {"spelling": bible_out[w]["spelling"] if w in bible_out else None, "senses": s}
                                  for w, s in counts["senses_of_bible_words"].items()}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    if args.page != "-":
        text = sw.page(pool, chosen, homophones, summary)
        text = text.replace("The Bible's words and their roots", "Modern words and their roots").replace(
            "of the Bible's list, small words and numerals left out.",
            f"of the English Wiktionary's translation tables, commonest first, that the Bible's list lacks "
            f"({counts['kept_by_bible']:,} senses met on the way keep a Bible root). "
            f"{summary['no_latin_word']:,} come from no recorded Latin word.")
        Path(args.page).write_text(text, encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "curve"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
