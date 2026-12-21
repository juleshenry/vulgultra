#!/usr/bin/env python3
"""How common each meaning of the Bible's word list is in today's speech.

The lexicon's rows are the Vulgate's 8,069 dictionary words (step 6), and the
Vulgate's own counts say what a fourth-century Bible needs (*dominus*,
*Israel*), not what people say. This puts a present-day count on each row.

The counts are the subtitle lists (OpenSubtitles 2018, the 50,000 commonest
words; ``data/sources/frequency/``) of the five daughters whose Bibles are
lined up with the Latin one: Spanish, French, Italian, Portuguese, Romanian.
A count belongs to a spelling, and a row is a meaning, so three steps line
them up:

1. **Spelling to dictionary word.** Each word of the list is brought to its
   headword with the aligner's own rule (``align_bible.headwords``): *comemos*
   to *comer*, *dijo* to *decir*. A spelling of two headwords goes to the
   commoner one.
2. **Dictionary word to meaning.** The modern Bibles show which Latin word a
   headword stands for, and how often (``anchor_keys.tsv``). A headword's
   count is shared among the Latin words it translates in proportion to those
   pairings: French *si* is mostly Latin *si* ("if"), partly *sic*. A pairing
   under ``MIN_SHARE`` of its Latin word's pairings is alignment noise: it
   still takes its part of the headword's count, and that part is dropped.
3. **Across the five.** Each language's count is per million subtitle words,
   and a row's count is the **median** over the languages that have a word for
   it, so that one language's grammar does not decide: French must say *nous*,
   Spanish puts "we" in the verb (*nosotros* is a fifth as common), and
   Vulgultra keeps six verb forms, so it can drop the pronoun like Spanish.

Known faults, which the median softens but does not remove: subtitles are
speech, so *yes*, *no* and *we* stand higher than in books; a spelling of two
headwords goes wholly to one of them (French *est* to *être* or to "east");
and a row the modern Bibles never pair with anything has no count.

    .venv/bin/python scripts/meaning_frequency.py
"""

from __future__ import annotations

import collections
import csv
import statistics
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import align_bible  # noqa: E402

LANGS = ("es", "fr", "it", "pt", "ro")
NAMES = {"es": "Spanish", "fr": "French", "it": "Italian", "pt": "Portuguese", "ro": "Romanian"}
FREQUENCY = ROOT / "data" / "sources" / "frequency"
LATIN = ROOT / "data" / "bible" / "lexicon" / "la_words.tsv"
KEYS = align_bible.KEYS
OUTPUT = ROOT / "data" / "meaning_frequency.tsv"
REPORT = ROOT / "docs" / "eval" / "meaning_frequency.md"
MIN_SHARE = 0.2
SHOWN = 300


def subtitle_counts(lang: str) -> collections.Counter:
    counted: collections.Counter = collections.Counter()
    with (FREQUENCY / f"{lang}_50k.txt").open(encoding="utf-8") as stream:
        for line in stream:
            word, _, n = line.rstrip("\n").rpartition(" ")
            if word and n.isdigit():
                counted[unicodedata.normalize("NFC", word).lower()] += int(n)
    return counted


def latin_rows() -> dict[str, dict]:
    rows = {}
    with LATIN.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            rows[row["word"]] = {"rank": int(row["rank"]), "count": int(row["count"]),
                                 "pos": row["pos"], "gloss": row["gloss"]}
    return rows


def pairings() -> dict[str, list[tuple[str, str, int, bool]]]:
    """language → (Latin word, modern headword, pairings, kept): kept is False for noise."""
    out: dict[str, list[tuple[str, str, int, bool]]] = collections.defaultdict(list)
    with KEYS.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            out[row["language"]].append((row["latin"], unicodedata.normalize("NFC", row["word"]).lower(),
                                         int(row["links"]), float(row["share"]) >= MIN_SHARE))
    return out


def per_language(lang: str, pairs: list[tuple[str, str, int, bool]]) -> tuple[dict[str, float], dict[str, list[str]]]:
    counted = subtitle_counts(lang)
    total = sum(counted.values())
    head_of = align_bible.headwords(lang, counted)
    heads: collections.Counter = collections.Counter()
    for word, n in counted.items():
        heads[head_of.get(word, word)] += n
    # The Bible's headwords were found on the Bible's own text; bring them to the subtitles' headwords.
    # A headword's count is shared by all its pairings, noise included, so that a stray pairing
    # takes only its own small part; the noise's part is then dropped.
    links: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    kept: dict[str, set[str]] = collections.defaultdict(set)
    for latin, word, n, keep in pairs:
        head = head_of.get(word, word)
        links[head][latin] += n
        if keep:
            kept[head].add(latin)
    count: dict[str, float] = collections.defaultdict(float)
    words: dict[str, list[str]] = collections.defaultdict(list)
    for head, by_latin in links.items():
        if not heads[head]:
            continue
        per_million = 1e6 * heads[head] / total
        whole = sum(by_latin.values())
        for latin in kept[head]:
            count[latin] += per_million * by_latin[latin] / whole
            words[latin].append(head)
    return count, words


def main() -> None:
    rows = latin_rows()
    pairs = pairings()
    counts, words = {}, {}
    for lang in LANGS:
        counts[lang], words[lang] = per_language(lang, pairs[lang])
        print(f"{lang}: {len(counts[lang]):,} Latin words with a count", flush=True)

    table = []
    for latin, row in rows.items():
        have = [counts[lang][latin] for lang in LANGS if latin in counts[lang]]
        median = statistics.median(have) if have else None
        table.append({"latin": latin, **row, "median": median, "langs": len(have),
                      **{lang: counts[lang].get(latin) for lang in LANGS},
                      **{f"{lang}_words": ", ".join(words[lang].get(latin, [])) for lang in LANGS}})
    counted = sorted((r for r in table if r["median"] is not None), key=lambda r: (-r["median"], r["rank"]))
    for i, r in enumerate(counted, 1):
        r["modern_rank"] = i

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as stream:
        fields = ["modern_rank", "latin", "gloss", "pos", "median", "langs", *LANGS,
                  *[f"{lang}_words" for lang in LANGS], "rank", "count"]
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        for r in counted + [r for r in table if r["median"] is None]:
            writer.writerow({k: (f"{v:.2f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"Wrote {OUTPUT}")
    write_report(table, counted)


def fmt(x: float | None) -> str:
    if x is None:
        return ""
    return f"{x:,.0f}" if x >= 10 else f"{x:.1f}" if x >= 1 else f"{x:.2f}"


def write_report(table: list[dict], counted: list[dict]) -> None:
    n_all = len(table)
    by_langs = collections.Counter(r["langs"] for r in table)
    vulgate_words = sum(r["count"] for r in table)
    covered_words = sum(r["count"] for r in counted)
    lines = [
        "# How common each Bible meaning is today", "",
        "Generated by `scripts/meaning_frequency.py`. Do not edit by hand.", "",
        "Each row of the lexicon (one of the Vulgate's dictionary words) gets a present-day count: how "
        "often its meaning is said, per million words of film and television subtitles (OpenSubtitles "
        "2018), in Spanish, French, Italian, Portuguese and Romanian, the five daughters whose Bibles are "
        "lined up with the Latin one. Each subtitle word is brought to its dictionary word (*comemos* to "
        "*comer*), and a dictionary word's count is shared among the Latin words the modern Bibles use it "
        f"for, in proportion to how often (a pairing under {MIN_SHARE:.0%} of a Latin word's pairings is "
        "dropped as noise). A row's count is the median over the languages that have a word for it, so "
        "one language's grammar does not decide (French must say *nous*; Spanish puts \"we\" in the verb).", "",
        "Subtitles are speech, so *yes*, *no* and *we* stand higher than in books. The Vulgate's own "
        "rank is shown beside the modern one: it is what a fourth-century Bible needs.", "",
        f"- Rows: {n_all:,}. With a present-day count: {len(counted):,}, which are "
        f"{100 * covered_words / vulgate_words:.1f}% of the Vulgate's running words.",
        "- Languages behind a row's count: " + ", ".join(f"{k} {by_langs[k]:,}" for k in sorted(by_langs, reverse=True)) + ".",
        "",
        f"## The {SHOWN} commonest meanings today", "",
        "| today | Latin | sense | per million | langs | Vulgate rank | " + " | ".join(NAMES.values()) + " |",
        "|---:|---|---|---:|---:|---:|" + "---|" * len(LANGS),
    ]
    for r in counted[:SHOWN]:
        cells = [r[f"{lang}_words"] for lang in LANGS]
        lines.append(f"| {r['modern_rank']} | {r['latin']} | {r['gloss'][:38].replace('|', '/')} | {fmt(r['median'])} | "
                     f"{r['langs']} | {r['rank']} | " + " | ".join(cells) + " |")
    top_vulgate = sorted(counted, key=lambda r: r["rank"])[:400]
    fallen = sorted(top_vulgate, key=lambda r: -r["modern_rank"])[:25]
    lines += ["", "## Common in the Vulgate, rare today", "",
              "Of the Vulgate's 400 commonest words that have a count, the 25 that fall furthest.", "",
              "| Latin | sense | Vulgate rank | today | per million |", "|---|---|---:|---:|---:|"]
    for r in fallen:
        lines.append(f"| {r['latin']} | {r['gloss'][:40].replace('|', '/')} | {r['rank']} | {r['modern_rank']} | {fmt(r['median'])} |")
    risen = sorted((r for r in counted[:400]), key=lambda r: -r["rank"])[:25]
    lines += ["", "## Common today, rare in the Vulgate", "",
              "Of today's 400 commonest, the 25 the Vulgate uses least.", "",
              "| Latin | sense | today | Vulgate rank | per million |", "|---|---|---:|---:|---:|"]
    for r in risen:
        lines.append(f"| {r['latin']} | {r['gloss'][:40].replace('|', '/')} | {r['modern_rank']} | {r['rank']} | {fmt(r['median'])} |")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
