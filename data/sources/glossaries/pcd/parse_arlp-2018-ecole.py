#!/usr/bin/env python3
"""ARLP, *Ech vogabulaire ed l'ecole in picard* (2018) -> headword-gloss table.

The Agence régionale de la langue picarde's school vocabulary, French ->
Picard, about 280 lines `French  gender  Picard` (gender/part of speech of the
Picard word: m, f, v, n, adj, n/adj, exp, pl). raw/arlp_2018_vogabulaire_ecole_picard.pdf
is the booklet (CC BY-NC-ND, as the booklet states); raw/arlp_2018_vogabulaire_ecole_picard.txt
is `pdftotext -layout` of it, which this script reads.

Rules: headword = the Picard cell, gloss = the French cell. A note in brackets
in the Picard cell "(var. récrivage nm)" gives a second row with the variant.
Picard cells with "/" or "," give one row per variant; gender marks "(f)" in
the Picard cell are taken off. Three entries that wrap onto a second line are
missed.

    python3 parse_arlp-2018-ecole.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "arlp_2018_vogabulaire_ecole_picard.txt"
OUT = HERE / "arlp-2018-ecole.tsv"

LINE = re.compile(r"^\s*(?P<fr>\S.*?)\s+(?P<pos>m|f|v|n|adj|n/adj|exp|pl|m pl|f pl|mpl|fpl|adv|prép)\s+(?P<pcd>\S.*?)\s*$")
VAR = re.compile(r"\(\s*var\.?\s*([^)]*?)\s*(?:\b(?:nm|nf|n|m|f|v|adj)\b)?\s*\)")


def main() -> None:
    rows, seen = [], set()
    for raw_line in SRC.read_text(encoding="utf-8").split("\n"):
        line = unicodedata.normalize("NFC", raw_line)
        m = LINE.match(line)
        if not m:
            continue
        fr, pos, pcd = (" ".join(m.group(k).split()) for k in ("fr", "pos", "pcd"))
        if re.search(r"\s{2,}", m.group("pcd")):
            continue
        variants = [VAR.sub("", pcd).strip()]
        variants += [v.strip() for v in VAR.findall(pcd)]
        for cell in variants:
            for word in re.split(r"\s*[/,]\s*", cell):
                word = re.sub(r"\s*\((?:f|m|nm|nf|pl)\)", "", word).strip(" .")
                if word and (word, fr) not in seen:
                    seen.add((word, fr))
                    rows.append((word, fr, pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, fr, pos in rows:
            fh.write(f"{word}\t{fr}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
