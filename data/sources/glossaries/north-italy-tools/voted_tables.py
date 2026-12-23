"""What a dictionary parser does to its rows when it reads a voted text (vote_ocr.py) in place of archive.org's OCR.

    import voted_tables
    rows = voted_tables.finish(rows, raw_dir, scans, readings=..., lower=True, capitalized=True, split=True)

rows are (headword, gloss, gloss_lang, pos) tuples as the parser made them.

- readings (a TSV of `ocr  leaf  box  read`: headwords cut from the page images and read by eye,
  headword_tiles.py): each row takes the reading of its headword; a headword read `?` (no headword
  in the cut, or none that can be read), one read as several words, or one the book could not print
  as a headword (with `capitalized`: one not starting with a capital, or all in capitals, a running
  head) drops its rows. Rows whose headword was not read are kept as voted.
- without readings for a headword, the rows of a headword on the unsure lists of the scans
  (SCAN_unsure.txt: no two readings of the page agreed on it) are dropped.
- split: a gloss with a capital inside ("Calpestio Scalpicio") is two equivalents whose separator
  the OCR lost (a "|" or a note in brackets): it is cut before each capital, except after San, Santo, Santa.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

SAINTS = {"san", "santo", "santa", "sant'", "sant’"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def split_capitals(gloss: str) -> list[str]:
    words = gloss.split()
    pieces: list[list[str]] = []
    for word in words:
        if pieces and word[:1].isupper() and pieces[-1][-1].lower() not in SAINTS:
            pieces.append([word])
        elif pieces:
            pieces[-1].append(word)
        else:
            pieces.append([word])
    return [" ".join(piece) for piece in pieces]


def readings(path: Path) -> dict[str, str]:
    """OCR headword -> headword as printed."""
    found: dict[str, str] = {}
    with path.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            found.setdefault(row["ocr"], nfc(row["read"]))
    return found


def finish(rows: list[tuple], raw: Path, scans: list[str], readings_path: Path | None = None,
           lower: bool = True, capitalized: bool = False, split: bool = False) -> list[tuple]:
    read = readings(readings_path) if readings_path and readings_path.is_file() else {}
    unsure: set[str] = set()
    for scan in scans:
        path = raw / f"{scan}_unsure.txt"
        if path.is_file():
            unsure |= {line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}
    out, seen = [], set()
    for head, gloss, language, pos in rows:
        if head in read:
            word = read[head]
            if word == "?" or " " in word or not word or (capitalized and (not word[:1].isupper() or (word.isupper() and len(word) > 1))):
                continue
            head = word.lower() if lower else word
        elif nfc(head).casefold() in unsure:
            continue
        for piece in (split_capitals(gloss) if split else [gloss]):
            row = (head, piece, language, pos)
            if row not in seen:
                seen.add(row)
                out.append(row)
    return out
