#!/usr/bin/env python3
"""Diksionaryo de Ladino a Espanyol (Diksionaryo de Ladinokomunita; A. Güler, A. Portal,
I. Ruiz Tinoco; DPZ / Espacio Sefarad PDF of 2003) -> guler-portal-tinoco-2003-diksionaryo.tsv.

Source: raw/collectivat-judeo-espanyol-resources/diksionaryo_ladino_espanyol.txt, the text of
the PDF beside it, both from github.com/CollectivaT-dev/judeo-espanyol-resources
(resources/dictionaries/). One entry a line: `ladino: spanish. Egz: example`; an example
may run on to the next lines, and page footers ("Pajina N/54", "Diksionaryo de
Ladinokomunita") are interleaved. Only lines holding ": ... Egz:" are entries.

Headword: the Ladino side; "deskarado / a" (feminine ending) keeps the masculine;
"deskuvrir, deskuvijar" (two forms) gives a row for each. Gloss: the Spanish side as
printed (with its "/ a"), gloss_lang es. Parenthesised notes on the headword side are
dropped. No part of speech.

    python3 parse_guler-portal-tinoco-2003-diksionaryo.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "collectivat-judeo-espanyol-resources" / "diksionaryo_ladino_espanyol.txt"
ENTRY = re.compile(r"^(?P<head>[^:]+?):\s*(?P<gloss>.*?)\.?\s*Egz?\.?:")


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def heads(side: str) -> list[str]:
    side = re.sub(r"\([^)]*\)", " ", side)
    side = re.sub(r"\s*/\s*[a-z]{1,3}\b", "", side)       # deskarado / a -> deskarado
    return [clean(part) for part in side.split(",") if clean(part)]


def main() -> None:
    rows, seen = [], set()
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        match = ENTRY.match(line.strip())
        if not match:
            continue
        gloss = clean(match["gloss"])
        if not gloss:
            continue
        for head in heads(match["head"]):
            if (head, gloss) not in seen:
                seen.add((head, gloss))
                rows.append((head, gloss, "es", ""))
    with (HERE / "guler-portal-tinoco-2003-diksionaryo.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
