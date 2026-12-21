#!/usr/bin/env python3
"""Living Dictionaries "Mirandese" (https://livingdictionaries.app/mirandese, one native-speaker
contributor) -> livingdictionaries-2026.tsv.

Source: raw/scrape-livingdictionaries.app/mirandese-entries.json, the site's own JSON
(`/api/dictionary/mirandese/first-page?per_page=200`, fetched 2026-12-20). The endpoint
returns at most 60 of the dictionary's 143 entries; the rest load in the browser by other
means and were not fetched.

Headword: the entry's lexeme, its notation spelled out: "anté/até/té/inté" gives four
headwords (a comma separates forms too: "dalgeiro/a, delgeiro/a, legeiro/a"), "(a)bó"
gives abó and bó (bracketed letters are optional), "amperrunhado/a" gives the masculine
only (a slash part of one or two letters is a feminine ending).
One row per sense gloss (Portuguese, gloss_lang pt). Parts of speech: the site's codes
(n, v, adj, ...) mapped to the table's names.

    python3 parse_livingdictionaries-2026.py
"""
from __future__ import annotations

import itertools
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "scrape-livingdictionaries.app" / "mirandese-entries.json"
POS = {"n": "noun", "v": "verb", "adj": "adj", "adv": "adv", "pro": "pron", "prep": "prep", "conj": "conj",
       "interj": "intj", "num": "num", "art": "det", "det": "det"}


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def spelled_out(lexeme: str) -> list[str]:
    found = []
    for part in re.split(r"[/,]", lexeme):             # "dalgeiro/a, delgeiro/a, legeiro/a"
        part = part.strip()
        if len(re.sub(r"\W", "", part)) <= 2 and found:
            continue                                   # feminine ending: amperrunhado/a
        pieces = re.split(r"(\([^)]*\))", part)
        options = [[piece[1:-1], ""] if piece.startswith("(") else [piece] for piece in pieces]
        found += ["".join(choice) for choice in itertools.product(*options)]
    return [clean(form) for form in dict.fromkeys(found) if clean(form)]


def main() -> None:
    rows, seen = [], set()
    for entry in json.loads(SOURCE.read_text(encoding="utf-8"))["first_page"]["entries"]:
        lexeme = clean((entry["main"].get("lexeme") or {}).get("default") or "")
        for sense in entry.get("senses") or []:
            pos = POS.get((sense.get("parts_of_speech") or [""])[0], "")
            for lang, gloss in (sense.get("glosses") or {}).items():
                gloss = clean(gloss or "")
                for head in spelled_out(lexeme):
                    if gloss and (head, gloss) not in seen:
                        seen.add((head, gloss))
                        rows.append((head, gloss, lang, pos))
    with (HERE / "livingdictionaries-2026.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
