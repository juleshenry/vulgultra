#!/usr/bin/env python3
"""Morri 1840: north-italy-tools/vote_ocr.py, its third witness compared without accents.

    python3 vote_morri-1840-romagnolo.py      (from data/sources/glossaries/rgn/)

The third witness of the vote (archive.org's ABBYY text of vocabolarioromag00morruoft) prints no
accent at all ("ANDE" for ANDÈ), so a headword Vision reads with its accent ("andè") was never
witnessed, while a short word Tesseract made up from a small-capital line ("mi", "la") was, and
won the line. Here a reading is witnessed when the witness has it with its accents taken off.
Writes raw/vocabolarioromag00morruoft_voted.txt, _lines.tsv, _unsure.txt as vote_ocr.py does.
"""
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "north-italy-tools"))
import vote_ocr  # noqa: E402


def fold(word: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))


class Folded(set):
    def __contains__(self, word):
        return set.__contains__(self, fold(word))


_witnesses = vote_ocr.witnesses
vote_ocr.witnesses = lambda *args: Folded(fold(word) for word in _witnesses(*args))

if __name__ == "__main__":
    sys.argv = ["vote_ocr.py", "rgn", "vocabolarioromag00morruoft", "--book", "morri-1840-romagnolo",
                "--witness", "vocabolarioromag00morruoft_djvu.txt"]
    vote_ocr.main()
