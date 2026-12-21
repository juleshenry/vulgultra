#!/usr/bin/env python3
"""SuperDizionari word list pages  ->  superdizionari-2026.tsv

Source: SuperDizionari, https://superdizionari.arlef.it (ARLeF, Agjenzie Regjonâl pe Lenghe
Furlane), the web edition of the Grant Dizionari Bilengâl Talian-Furlan (GDBtf). Its search
run from Friulian with the wildcard term `*` lists every Friulian word ("bilengâl") and every
Friulian locution ("locuzions") of the dictionary in alphabetical order, each followed by
links to the Italian lemmas of the entries it translates:

    brutalitât   ->  brutalità, spietatezza
    brut imprest ->  arnese da galera, pendaglio da forca      (locuzions)

raw/scrape-superdizionari/lista_fr_{page}.html.gz holds the 989 pages, fetched by
fetch_superdizionari.py. Rows: the Friulian word or locution as printed, each Italian lemma
it links to as printed (the link text), gloss_lang it. The small grey note after a Friulian
word, when there is one, is a grammatical label; it goes to pos when it names a part of
speech. Left out: the 3,477 links listed under the placeholder "~~~" (no Friulian form), and
affixes ("-biont" -> "-bionte"). Exact duplicate rows are dropped.

    python3 parse_superdizionari.py
"""
from __future__ import annotations

import csv
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-superdizionari"
TARGET = HERE / "superdizionari-2026.tsv"
BLOCK = 'class="sd:shrink-0'
WORD = re.compile(r"[^\W\d_]")      # a headword must hold a letter ("~~~" is a blank)
AFFIX = re.compile(r"^-|-$")        # affixes ("-biont" -> "-bionte") are not words
POS = [
    (re.compile(r"^(s\.\s*m|s\.\s*f|sm|sf|m|f)\b"), "noun"),
    (re.compile(r"^v\b"), "verb"),
    (re.compile(r"^adi?\b|^agg\b"), "adj"),
    (re.compile(r"^av\b|^avv\b"), "adv"),
]


def text(fragment: str) -> str:
    fragment = re.sub(r"<[^>]*>", " ", fragment)
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", html.unescape(fragment))).strip()


def pos_of(label: str) -> str:
    for pattern, name in POS:
        if pattern.match(label.lower()):
            return name
    return ""


def page_rows(page: str) -> list[tuple[str, str, str, str]]:
    rows = []
    for chunk in page.split(BLOCK)[1:]:
        chunk = chunk.split("<h2", 1)[0]
        head_end = chunk.find("</div>")
        head = chunk[chunk.find(">") + 1:head_end]
        label = ""
        if "<span" in head:
            head, _, label = head.partition("<span")
            label = text("<span" + label)
        headword = text(head)
        pos = pos_of(label)
        for anchor in re.findall(r'<a class="lemma-link[^>]*>([^<]*)', chunk[head_end:]):
            gloss = text(anchor)
            if gloss and WORD.search(headword) and not AFFIX.search(headword):
                rows.append((headword, gloss, "it", pos))
    return rows


def main() -> None:
    rows, seen = [], set()
    for path in sorted(RAW.glob("lista_fr_*.html.gz")):
        for row in page_rows(gzip.decompress(path.read_bytes()).decode("utf-8")):
            if row not in seen:
                seen.add(row)
                rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
