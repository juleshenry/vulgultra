#!/usr/bin/env python3
"""Anadil.org Ladino word lists -> anadil-2026.tsv.

Source: raw/anadil/anadil-wordlist-lad-eng.csv (4,265 Ladino-English pairs) and
raw/anadil/anadil-wordlist-lad-tur.csv (9,489 Ladino-Turkish pairs), the Hugging Face
dataset Anadilorg/Anadil_Ladino_Wordlist (commit e21b22c, 2026-11-18), also at
https://anadil.org/VeriSetleri. Two CSV columns named by language code (lad,eng / lad,tur).

One row per pair: headword = the Ladino cell, gloss = the English or Turkish cell, as the
file gives them. Four Turkish-list headwords open with "%" (an editorial mark the dataset
does not explain); the mark is dropped. The source gives no part of speech.

    python3 parse_anadil-2026.py
"""
from __future__ import annotations

import csv
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "anadil"
FILES = (("anadil-wordlist-lad-eng.csv", "eng", "en"), ("anadil-wordlist-lad-tur.csv", "tur", "tr"))


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def main() -> None:
    rows, seen = [], set()
    for name, column, lang in FILES:
        with (RAW / name).open(encoding="utf-8", newline="") as stream:
            for record in csv.DictReader(stream):
                head = clean(record["lad"]).lstrip("%").strip()
                gloss = clean(record[column])
                if not head or not gloss or (head, gloss, lang) in seen:
                    continue
                seen.add((head, gloss, lang))
                rows.append((head, gloss, lang, ""))
    with (HERE / "anadil-2026.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
