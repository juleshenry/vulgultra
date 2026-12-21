#!/usr/bin/env python3
"""piemonteis.com entry pages  ->  piemonteis-2026.tsv (and piemonteis-2026.ipa.tsv)

Source: Grande Dizionario Piemontese, ed. Enrico Olivetti, Olivetti Media Communication,
https://www.piemonteis.com/dizionario-piemontese-italiano.php, one page per Piedmontese lemma,
fetched by fetch_piemonteis.py into raw/scrape-piemonteis/pages/. Variety: Piedmontese in the
standard (Pacòt-Brero) spelling. An entry:

    <span class=lemma>acablé</span> <span class=paradigma>pronuncia: /akaˈble/</span>
    <span class=grammatica>verbo</span> <b>1</b> <span class=italiano>opprimere</span>
    <b>2</b> <span class=italiano>tiranneggiare</span>

Rows of piemonteis-2026.tsv: the Piedmontese lemma as printed, every Italian equivalent
(span.italiano; a comma-separated span gives one row per piece of at most four words, a
bracketed note dropped), gloss_lang it, pos from the grammar label (sostantivo -> noun, verbo
-> verb, aggettivo -> adj, avverbio -> adv, preposizione, congiunzione, pronome, interiezione,
numerale, articolo). piemonteis-2026.ipa.tsv pairs the lemma with its IPA transcription
(gloss_lang "ipa"), for the transcription pool. A page may hold more than one lemma; each is read.

The crawl is resumable; this parser reads whatever pages are on disk.

    python3 parse_piemonteis.py
"""
from __future__ import annotations

import csv
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-piemonteis" / "pages"
TARGET = HERE / "piemonteis-2026.tsv"
IPA_TARGET = HERE / "piemonteis-2026.ipa.tsv"
POS = [("sostantivo", "noun"), ("nome", "noun"), ("verbo", "verb"), ("aggettivo", "adj"), ("avverbio", "adv"),
       ("preposizione", "prep"), ("congiunzione", "conj"), ("pronome", "pron"), ("interiezione", "interj"),
       ("numerale", "num"), ("articolo", "det"), ("locuzione avverbiale", "adv")]


def text(fragment: str) -> str:
    fragment = html.unescape(re.sub(r"<[^>]*>", " ", fragment))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", fragment)).strip()


def write(path: Path, rows: list) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)


def main() -> None:
    rows, ipa_rows, seen = [], [], set()
    for path in sorted(RAW.glob("*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("utf-8", errors="replace")
        for block in page.split("<span class=lemma>")[1:]:
            block = block.split("permalink", 1)[0].split("<span class=lemma>", 1)[0]
            lemma = text(block.split("</span>", 1)[0])
            if not lemma or not re.search(r"[^\W\d_]", lemma):
                continue
            grammar = re.search(r"<span class=grammatica>(.*?)</span>", block, re.S)
            label = text(grammar.group(1)).lower() if grammar else ""
            pos = next((name for mark, name in POS if label.startswith(mark)), "")
            ipa = re.search(r"pronuncia:\s*/([^/<]+)/", block)
            if ipa and (lemma, ipa.group(1)) not in seen:
                seen.add((lemma, ipa.group(1)))
                ipa_rows.append((lemma, unicodedata.normalize("NFC", ipa.group(1).strip()), "ipa", pos))
            for italian in re.findall(r"<span class=italiano>(.*?)</span>", block, re.S):
                for piece in re.sub(r"\([^()]*\)", "", text(italian)).split(","):
                    piece = piece.strip(" .;")
                    if piece and len(piece.split()) <= 4 and (lemma, piece, pos) not in seen:
                        seen.add((lemma, piece, pos))
                        rows.append((lemma, piece, "it", pos))
    write(TARGET, rows)
    write(IPA_TARGET, ipa_rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords;", IPA_TARGET.name,
          len(ipa_rows), "rows; from", len(list(RAW.glob("*.html.gz"))), "pages")


if __name__ == "__main__":
    main()
