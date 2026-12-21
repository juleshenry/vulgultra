#!/usr/bin/env python3
"""Annotated Corpus for Picard (RESTAURE project) -> word-gloss table.

data/sources/restaure_picard/picud/*.csv (in git; Zenodo record 1484398,
CC BY-SA 4.0) are 25 Picard texts of 1862-2012 in CoNLL-U-like columns: token,
lemma, part of speech and, in the last column, `Gloss=` the French word the
token stands for in context ("pinse  pinser  VERB ... Gloss=pense").

Each distinct (token, French gloss) pair gives a row: headword = the token
as written (inflected, as the texts give it; lower-cased unless a proper noun,
which are dropped), gloss = the French gloss, pos = the corpus's UPOS tag.
Punctuation, numbers and proper nouns are dropped, as are tokens ending in an
elision apostrophe ("l'", "d'"), which are clitics, not words.

    python3 parse_restaure-2018-picud.py
"""
from __future__ import annotations

import collections
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "restaure_picard" / "picud"
OUT = HERE / "restaure-2018-picud.tsv"
SKIP = {"PUNCT", "PROPN", "NUM", "SYM", "X"}


def main() -> None:
    counts = collections.Counter()
    pos_of = {}
    for path in sorted(SRC.glob("*.csv")):
        for line in path.read_text(encoding="utf-8").split("\n"):
            cells = line.split("\t")
            if len(cells) < 9 or line.startswith("#"):
                continue
            form, upos, misc = cells[1], cells[3], cells[-1]
            gloss = next((m[6:] for m in misc.split("|") if m.startswith("Gloss=")), "")
            form = unicodedata.normalize("NFC", form.strip()).replace("’", "'")
            gloss = unicodedata.normalize("NFC", gloss.strip()).replace("’", "'")
            if upos in SKIP or not form or not gloss or form.endswith("'") or gloss in {"_", "?"} or gloss.lower().startswith("idem"):
                continue
            if not any(ch.isalpha() for ch in form):
                continue
            form, gloss = form.lower(), gloss.lower()
            counts[(form, gloss)] += 1
            pos_of.setdefault((form, gloss), upos)
    rows = sorted(counts, key=lambda k: (k[0], -counts[k]))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss in rows:
            fh.write(f"{form}\t{gloss}\tfr\t{pos_of[(form, gloss)]}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
