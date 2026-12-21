#!/usr/bin/env python3
"""DEIZE entry pages  ->  deize-2026.tsv and deize-2026.ipa.tsv

Source: DEIZE, Diçionäio elettrònico italian-zeneise, Conseggio pe-o patrimònio linguistico
ligure, https://conseggio-ligure.org/dicionaio/deize/ (one static page per Italian lemma),
fetched by fetch_deize.py into raw/scrape-deize/pages/. Variety: Genoese (zeneise), in the
Conseggio's spelling. An entry page:

    <h1>casa</h1> <span class="label" title="sostantivo femminile">s. f.</span>
    <li> <span class="definition">abitazione, edificio ...</span>
         <span class="lemma" lang="lij">casa</span> <span class="ipa">[ˈkaːza]</span>
         (<span class="label">var.</span> <span class="lemma" lang="lij">cà</span>) ...

the Italian lemma, its part of speech, and per sense the Genoese equivalents (with IPA and
variants), then examples, the Genoese inflection and the multi-word expressions (each its own
page). Rows: every Genoese equivalent or variant of the senses (span.lemma lang="lij" inside
the "translatants" block) as headword, the Italian lemma of the page as gloss, gloss_lang it,
pos from the part-of-speech label of its block (s. -> noun, v. -> verb, agg. -> adj, avv. ->
adv, prep., cong., pron., inter., num., art.). Argument slots and optional words in brackets are
dropped from the Genoese ("(à qcn.) piaxei (qcs.)" -> "piaxei", "(con) doe vòtte" -> "doe
vòtte"); the IPA printed after it leaves them out too. Exact duplicate rows are dropped.
deize-2026.ipa.tsv pairs each Genoese equivalent with the IPA printed after it (gloss_lang
"ipa", brackets dropped), for the transcription pool.

The crawl is resumable; this parser reads whatever pages are on disk.

    python3 parse_deize.py
"""
from __future__ import annotations

import csv
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-deize" / "pages"
TARGET = HERE / "deize-2026.tsv"
IPA_TARGET = HERE / "deize-2026.ipa.tsv"
POS = [("s.", "noun"), ("loc. s", "noun"), ("v.", "verb"), ("loc. v", "verb"), ("agg.", "adj"), ("loc. agg", "adj"),
       ("avv.", "adv"), ("loc. avv", "adv"), ("prep.", "prep"), ("cong.", "conj"), ("pron.", "pron"),
       ("inter.", "interj"), ("num.", "num"), ("art.", "det"), ("nome", "noun")]


def text(fragment: str) -> str:
    fragment = html.unescape(re.sub(r"<[^>]*>", " ", fragment))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", fragment)).strip()


def bare(lemma: str) -> str:
    """"(à qcn.) gustâ (qcs.)" -> "gustâ": argument slots and optional words in brackets are dropped."""
    return re.sub(r"\s+", " ", re.sub(r"\([^()]*\)", " ", lemma)).strip()


def pos_of(label: str) -> str:
    label = label.lower()
    return next((name for mark, name in POS if label.startswith(mark)), "")


IPA = re.compile(r'<span class="lemma" lang="lij">((?:(?!</span>).)*)</span>((?:(?!<span class="lemma").)*?)'
                 r'<span class="ipa">\[([^\]<]*)\]</span>', re.S)


def page_rows(page: str, ipa_rows: list | None = None) -> list[tuple[str, str, str, str]]:
    entry = page.split('<section id="deize-entry">', 1)
    if len(entry) < 2:
        return []
    body = entry[1].split('<div class="declensions">', 1)[0].split('<div class="phrasemes">', 1)[0]
    headings = re.findall(r"<h1>(.*?)</h1>", body, re.S)
    if not headings:
        return []
    italian = text(headings[0])
    rows = []
    for block in re.split(r'<div class="pos">', body)[1:]:
        label = re.search(r'<span class="label"[^>]*>(.*?)</span>', block, re.S)
        pos = pos_of(text(label.group(1))) if label else ""
        for translatants in re.findall(r'<div class="translatants">(.*?)</div>', block, re.S):
            if ipa_rows is not None:
                for lemma, _, ipa in IPA.findall(translatants):
                    if bare(text(lemma)) and text(ipa):
                        ipa_rows.append((bare(text(lemma)), text(ipa), "ipa", pos))
            for lemma in re.findall(r'<span class="lemma" lang="lij">(.*?)</span>', translatants, re.S):
                genoese = bare(text(lemma))
                if genoese and re.search(r"[^\W\d_]", genoese):
                    rows.append((genoese, italian, "it", pos))
    return rows


def main() -> None:
    rows, seen, ipa_found = [], set(), []
    for path in sorted(RAW.glob("*.html.gz")):
        for row in page_rows(gzip.decompress(path.read_bytes()).decode("utf-8", errors="replace"), ipa_found):
            if row not in seen:
                seen.add(row)
                rows.append(row)
    ipa_rows = list(dict.fromkeys(ipa_found))
    for target, table in ((TARGET, rows), (IPA_TARGET, ipa_rows)):
        with target.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            writer.writerows(table)
    print(IPA_TARGET.name, len(ipa_rows), "rows")
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords from",
          len(list(RAW.glob("*.html.gz"))), "pages")


if __name__ == "__main__":
    main()
