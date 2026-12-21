#!/usr/bin/env python3
"""Viudas Camarasa, *Diccionario extremeño* (Cáceres 1980) → headword–gloss table.

`raw/viudas-camarasa-1980_diccionario-extremeno.pdf` is a scan of the book, two book pages to a PDF
page, with Adobe Paper Capture's OCR as its text layer; pdftotext keeps the columns in reading order.
An entry is `HEADWORD. m. (Places). Gloss. 2. Second sense.`: the headword in capitals in the
author's spelling (H for the aspirated s: *bihpa* "avispa"), then part of speech, the towns, and a
Spanish definition. Front matter and the index fall between dictionary pages; they are left out
because their lines do not have an entry's shape.

The OCR's faults the parser mends in headwords: stray dots and bullets inside words, `0` and `1`
for O and I, a lowercase `l` for I, and `IÍI` for Ñ. A headword still holding anything but letters
after that is dropped. One row per sense; a gloss keeps its first sentence; a sense that is only a
cross-reference (`V. BIELDO`) is dropped. Headwords with a visible OCR
garble (`SUSPECT`) go to `viudas-camarasa-1980-diccionario.doubtful.tsv`.

    python3 data/sources/glossaries/ext/parse_viudas-camarasa-1980-diccionario.py
"""

from __future__ import annotations

import csv
import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "viudas-camarasa-1980_diccionario-extremeno.pdf"
OUT = HERE / "viudas-camarasa-1980-diccionario.tsv"
DOUBTFUL = HERE / "viudas-camarasa-1980-diccionario.doubtful.tsv"
# A headword the OCR visibly garbled: Q read as O before ui/ue ("boouioue" for boquituerto), a doubled i.
SUSPECT = re.compile(r"ou[ieé]|ii")

POS = {"m": "noun", "f": "noun", "adj": "adj", "v": "verb", "adv": "adv", "loc": "phrase", "loe": "phrase",
       "interj": "interj", "prep": "prep", "conj": "conj", "pron": "pron"}
POS_RUN = re.compile(r"^((?:m|rn|f|adj|v|adv|loc|loe|interj|prep|conj|pron|pl|pi|y|tr|intr|prnl|r|s|n)[.,]?\s+)+")
# The towns: "(Mérida, Badajoz)." The OCR may lose or garble the "(" ("1(La Codosera", "1fHurdes)").
PLACES = re.compile(r"^[\W\d]{0,3}(?:\(|\d?f?(?=[A-ZÁÉÍÓÚ]))[^.()]{0,200}\)\s*\.?\s*")
WORD = re.compile(r"^[a-záéíóúñü]+(?:[ -][a-záéíóúñü]+)*$")


def lines() -> list[str]:
    text = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, text=True, check=True).stdout
    text = unicodedata.normalize("NFC", text).replace("{", "(").replace("}", ")")
    return [re.sub(r"[·•]", "", line).strip() for line in text.split("\n")]


def capitals(head: str) -> bool:
    letters = [c for c in head if c.isalpha()]
    return len(letters) >= 2 and sum(c.isupper() for c in letters) >= 0.75 * len(letters)


def starts_entry(line: str) -> bool:
    head = line.split(". ", 1)[0]
    return ". " in line and len(head) <= 40 and capitals(head)


def entries():
    current = None
    for line in lines():
        if not line or re.fullmatch(r"[\dIVXLCl]+", line) or (capitals(line) and "." not in line):
            continue                     # page numbers and running heads
        if starts_entry(line):
            if current:
                yield current
            current = line
        elif current:
            current += " " + line
    if current:
        yield current


def clean_head(head: str) -> str:
    head = re.sub(r",\s*A$", "", head.strip())                       # CALAMORRO, A
    head = re.sub(r"[.:'´`]", "", head)
    head = re.sub(r"[Il]?ÍI", "Ñ", head).replace("0", "O").replace("1", "I")
    head = "".join("I" if c == "l" else c for c in head)
    return " ".join(head.lower().split())


def towns(all_entries: list[str]) -> set[str]:
    """Every town the book names in its parentheses: a gloss that is only one of them is a lost "("."""
    found = set()
    for entry in all_entries:
        for block in re.findall(r"\(([^()]{2,200})\)", entry):
            found.update(t.strip(" .") for t in re.split(r",| y ", block) if t.strip(" ."))
    return found


def rows():
    all_entries = list(entries())
    places = towns(all_entries)
    for entry in all_entries:
        head, rest = entry.split(". ", 1)
        head = clean_head(head)
        if not WORD.fullmatch(head):
            continue
        pos_run = POS_RUN.match(rest)
        tags = re.findall(r"[a-z]+", pos_run.group(0)) if pos_run else []
        pos = next((POS[t] for t in tags if t in POS), "")
        rest = rest[pos_run.end():] if pos_run else rest
        rest = PLACES.sub("", rest)
        for sense in re.split(r"\s(?=\d\.\s)", rest):
            sense = re.sub(r"^\d\.\s*", "", sense).strip()
            sense = re.split(r"(?<=[a-záéíóúñ)])\.\s+(?=[A-ZÁÉÍÓÚÑ])", sense)[0].strip(" .;,")
            sense = re.sub(r"^\W+", "", sense)
            if sense in places or len(sense) < 2 or re.match(r"^[Vv]\.?\s", sense) or sense.startswith("DRAE") or "(" in sense[:3] \
                    or re.match(r"^(?:m|rn|f|adj|v)\.\s*\(", sense) or sense.endswith(")") and "(" not in sense:
                continue
            yield head, sense, "es", pos


def write(path: Path, rows: list[tuple[str, str, str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(path.name, len(rows), "rows,", len({r[0] for r in rows}), "headwords")


def main() -> None:
    seen, firm, doubtful = set(), [], []
    for row in rows():
        if row[:2] not in seen:
            seen.add(row[:2])
            (doubtful if SUSPECT.search(row[0]) else firm).append(row)
    write(OUT, firm)
    write(DOUBTFUL, doubtful)


if __name__ == "__main__":
    main()
