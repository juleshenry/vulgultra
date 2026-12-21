#!/usr/bin/env python3
"""barcon.it Venetian glossary  ->  barcon-2026.tsv

Source: "Dizionario" of the Barcon di Vedelago local-history site, https://barcon.it/tradizioni-venete/dizionario/
(fetched 2026-12-20, one page, kept as raw/scrape-barcon/dizionario.html.gz). The page says the
list is taken from Alessandro Polo, Ritratto di un dialetto, el trevisàn, Treviso, Canova, 1974.
Variety: Trevigiano (Venetian of Treviso), with ļ for the intervocalic "evanescent" l and ș for
the voiced s, as printed. An entry:

    <li><em>agro</em> = acido; annoiato, infastidito.</li>
    <li><em>andàr</em> = andare; <em>– in oca</em> = dimenticarsi.</li>

Rows: the first headword of each item as printed, each Italian equivalent (the pieces of the
gloss split at ";" and ","), gloss_lang it, no pos. Sub-entries inside an item ("– in oca",
"de-") and cross-references ("cfr. ...") are left out: they stand for phrases built on the
headword. A headword printed "muci (far -)" or "costièra (in – del sol)" is written as the phrase,
the dash standing for the headword ("far muci", "in costièra del sol"); brackets
around an optional word ("pèrdarse (via)") are dropped; notes in brackets in the gloss
("(fig.)") are dropped.

    python3 parse_barcon.py
"""
from __future__ import annotations

import csv
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "scrape-barcon" / "dizionario.html.gz"
TARGET = HERE / "barcon-2026.tsv"


def text(fragment: str) -> str:
    fragment = html.unescape(re.sub(r"<[^>]*>", " ", fragment))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", fragment)).strip()


def main() -> None:
    page = gzip.decompress(SOURCE.read_bytes()).decode("utf-8")
    page = page[page.find('id="lettera-a"'):]
    rows, seen = [], set()
    for item in re.findall(r"<li>(.*?)</li>", page, re.S):
        match = re.match(r"\s*<em>(.*?)</em>\s*=\s*(.*)$", item, re.S)
        if not match:
            continue
        headword = text(match.group(1)).strip(" ,.")
        # "muci (far -)": the phrase "far muci"; "pèrdarse (via)": an optional word, kept
        phrase = re.fullmatch(r"(.+?) \(\s*((?:[^()]*\s)?[-–](?:\s[^()]*)?)\s*\)", headword)
        if phrase:                                  # the dash stands for the headword
            headword = re.sub(r"\s+", " ", re.sub(r"(?:^|(?<=\s))[-–](?=\s|$)", phrase.group(1), phrase.group(2))).strip()
        headword = re.sub(r"\(([^()]*)\)", r"\1", headword).strip()
        gloss_text = re.split(r"\(?cfr\.|<em>", match.group(2), maxsplit=1)[0]        # stop at a sub-entry or cross-reference
        if not headword or not re.search(r"[^\W\d_]", headword) or headword.endswith("-"):
            continue
        for piece in re.split(r"[;,]", text(gloss_text)):
            piece = re.sub(r"\([^()]*\)|[“”\"§]", "", piece).strip(" .:()")
            if piece and len(piece.split()) <= 5 and (headword, piece) not in seen:
                seen.add((headword, piece))
                rows.append((headword, piece, "it", ""))
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
