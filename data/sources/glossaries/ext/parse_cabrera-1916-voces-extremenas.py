#!/usr/bin/env python3
"""A. Cabrera, "Voces extremeñas recogidas del habla vulgar de Alburquerque y su comarca",
Boletín de la Real Academia Española III (1916) 653-666 and IV (1917) 84-106
-> cabrera-1916-voces-extremenas.tsv.

Source: archive.org's OCR of the two volumes of the Boletín, raw/boletn03acaduoft_djvu.txt
and raw/boletn04acaduoft_djvu.txt (items boletn03acaduoft, boletn04acaduoft). Only the lines
of Cabrera's article are read (III: from the first entry "Abangao" to "(Continuará";
IV: from the heading "VOCES EXTREMEÑAS" to the next article, "VOCABLOS Y FRASES DEL
JUDEO-ESPAÑOL"). The OCR keeps paragraphs apart with blank lines. An entry is a paragraph
that opens "Headword[, fem. ending]. pos. definition", the headword capitalised or in small
capitals (read "AcoNDUCHAR"); notes, etymologies and quoted examples are paragraphs of their
own and are not read. Where the OCR ran two entries into one line, the gloss is cut where
the second begins (the second is lost). Entries the OCR prints without a part of speech are left out (they
cannot be told from the notes).

Headword: lower-cased, as printed otherwise (Alburquerque forms: aguao, jormiguiyo).
Gloss: the definition paragraph, line-end hyphens joined, a closing "Úsase también en
Salamanca"-type remark dropped; gloss_lang es. An entry whose line ends without a full stop
goes on over a blank line when the next line starts in lower case. OCR mends: a gender or
number tag left at the head of the gloss (",m.", "pl.") is dropped, a comma inside a word
("Pa,mplina") is removed, "2.^ acep" is written "2.ª acep", and a verb headword ending in
"p" ("Arrepuñap. v. a.") is read with "r". Running heads ("654 BOLETÍN DE LA REAL
ACADEMIA ESPAÑOLA", "VOCES EXTREMEÑAS 85") are removed first.

    python3 parse_cabrera-1916-voces-extremenas.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
PARTS = (("boletn03acaduoft_djvu.txt", r"^Abangao,", r"^\(Continuar"),
         ("boletn04acaduoft_djvu.txt", r"^VOCES\s+EXTREMEÑAS\s*$", r"^VOCABLOS\s+Y\s+FRASES"))
RUNNING_HEAD = re.compile(r"^\s*\S{0,6}\s*BOLET[IÍ]N\s+DE\s+LA\s+REAL.*$|^\s*VOCES\s+EXTREMEÑAS\s+\S{1,5}\s*$|^\s*\d{1,3}\s*$")
POS = (r"[sS][.,]\s*pl[.,]\s*[mf][.,]|[sS][.,]\s*[mf][.,]|adj\.|ad\.|m\.\s*adv\.|adv\.|[vV][.,]\s*(?:[arnpu]|intr)[.,]|"
       r"p\.\s*p\.|f\.|m\.|interj\.|loc\.|fr\.|expr\.|s\.")
ENTRY = re.compile(r"^(?P<head>[A-ZÁÉÍÓÚÑ][A-Za-záéíóúñü]+(?:\s*\([^)]{1,20}\))?)\s*[,.]\s*"
                   r"(?:(?P<fem>[A-Za-záéíóúÁÉÍÓÚñ^]{1,4})\.\s*)?(?P<pos>" + POS + r")\s+(?P<gloss>.+)$", re.S)
POS_NAME = {"s": "noun", "f": "noun", "m": "noun", "adj": "adj", "ad": "adj", "adv": "adv", "v": "verb", "p": "adj",
            "interj": "intj", "loc": "phrase", "fr": "phrase", "expr": "phrase"}
RUN_ON = re.compile(r"\s[A-ZÁÉÍÓÚÑ][A-Za-záéíóúñüÁÉÍÓÚÑ;]+(?:,\s*[a-z]{1,3}\.)?[,.]\s+(?:" + POS + r")\s.*$")
LEFTOVER_POS = re.compile(r"^(?:[,.]?\s*(?:pl|m|f)\s*[.,]\s*)+,?\s*")
TRAILING = re.compile(r"\s*(?:Ú|U)sase\s+también.*$|\s*Lo\s+mismo\s+en\s+Salamanca.*$")


def paragraphs(name: str, start: str, stop: str) -> list[str]:
    """Entry texts: an entry opens on a line that starts like one and runs to a blank line
    or to the next line that starts like an entry (the OCR often drops the blank line)."""
    lines = (RAW / name).read_text(encoding="utf-8").splitlines()
    begin = next(i for i, line in enumerate(lines) if re.search(start, line.strip()))
    end = next(i for i in range(begin + 1, len(lines)) if re.search(stop, lines[i].strip()))
    found, current, held = [], None, None
    for line in lines[begin:end]:
        if RUNNING_HEAD.match(line):
            continue
        if ENTRY.match(line.strip()):
            if current:
                found.append(current)
            elif current == "" and held:
                found.append(held)
            held, current = None, line.strip()
        elif not line.strip():
            if current and re.search(r"[.!?»\"]\s*$", current):
                found.append(current)
                current = None
            elif current:
                held = current             # no full stop yet: a lower-case line may go on
                current = ""
        elif current == "" and held and line.strip()[:1].islower():
            current = held + " " + line.strip()     # "llamadas así" / "por el ruido que hacen"
            held = None
        elif current == "":
            found.append(held)
            held, current = None, None
        elif current is not None:
            current = re.sub(r"(\w)[-¬]\s*$", r"\1", current) + ("" if re.search(r"\w[-¬]\s*$", current) else " ") + line.strip()
    if current == "" and held:
        found.append(held)
    elif current:
        found.append(current)
    return [" ".join(chunk.split()) for chunk in found]


def main() -> None:
    rows, seen = [], set()
    for name, start, stop in PARTS:
        for paragraph in paragraphs(name, start, stop):
            match = ENTRY.match(paragraph)
            if not match:
                continue
            head = unicodedata.normalize("NFC", match["head"].lower())
            head = re.sub(r"\s*\(.*\)", "", head)
            gloss = TRAILING.sub("", RUN_ON.sub("", match["gloss"])).strip()
            gloss = LEFTOVER_POS.sub("", gloss)                       # ",m. Instante." "pl. Llares."
            gloss = re.sub(r"(?<=[a-záéíóúñ]),(?=[a-záéíóúñ])", "", gloss)  # "Pa,mplina"
            gloss = re.sub(r"^[a-z],\s+(?=[A-ZÁÉÍÓÚ])", "", gloss)        # "t, Todavía."
            gloss = re.sub(r"\bi\.(?=\s*\^)", "1.", gloss)                # "i.^ acepc."
            gloss = re.sub(r"(\d)\.\s*(?:''|\"|\*)?\s*\^?\s*(?=acep)", r"\1.ª ", gloss)  # "2.^ acep"
            if re.match(r"[vV]", match["pos"]) and head.endswith("p"):
                head = head[:-1] + "r"                                # OCR r -> p: "Arrepuñap. v. a."
            if not gloss or len(head) < 2:
                continue
            key = re.split(r"[.,]", match["pos"])[0].strip().lower()
            pos = POS_NAME.get(key, "")
            if (head, gloss) not in seen:
                seen.add((head, gloss))
                rows.append((head, unicodedata.normalize("NFC", gloss), "es", pos))
    with (HERE / "cabrera-1916-voces-extremenas.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
