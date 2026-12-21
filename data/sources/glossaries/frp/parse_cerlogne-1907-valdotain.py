#!/usr/bin/env python3
"""Cerlogne 1907, Dictionnaire du patois valdôtain -> headword-gloss table.

Source: J.-B. Cerlogne, *Dictionnaire du patois valdôtain, précédé de la petite grammaire*,
Aoste, 1907. archive.org item `dictionnairedupa00cerluoft`; its scan PDF
raw/dictionnairedupa00cerluoft.pdf (https://archive.org/download/dictionnairedupa00cerluoft/dictionnairedupa00cerluoft.pdf)
re-read with Tesseract 5 (`fra`, --psm 3, 300 dpi) by ocr_tesseract.py into
raw/cerlogne-1907_tesseract-fra.txt, which this parser reads. archive.org's own OCR
(raw/dictionnairedupa00cerluoft_djvu.txt) garbles about a quarter of the headwords
(`nsnfrni` for `usufrui`) and is no longer used. Cerlogne d. 1910.

The dictionary (from `aaf` to the errata) has articles `adë, adv. Pourtant, nonobstant.`,
`abattu-ya, pp. Abattu, ue`, `adogné = viteyé, v. Répugner.` (Cerlogne marks French loans
with a leading `*`, removed here). Rows: each headword variant (`=` and `,` separate
variants), gloss = the French up to the first full stop, first capital lowered. Feminine
endings glued with a hyphen are cut (`abattu-ya` -> `abattu`, `aat-a` -> `aat`). The
grammar before the dictionary is not used. The OCR is not corrected; Tesseract
reads many `=` as `—`, so both separate variants.

    python3 parse_cerlogne-1907-valdotain.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "cerlogne-1907_tesseract-fra.txt"
OUT = HERE / "cerlogne-1907-valdotain.tsv"
START = "\na, seconde personne"
STOP = "ERRATA-CORRIGE"

POS = (r"sm\.\s*pl\.|sf\.\s*pl\.|s[mf]\s*\.|v\.\s*[ni]\s*\)?\s*r\.|pp\.|a<lj\.|s\.\s*m\.(?:\s*pl\.)?|s\.\s*f\.(?:\s*pl\.)?|s\.\s*m\.\s*et\s*f\.|s[mf]\.(?:\s*pl\.)?|smpl\.|sfpl\.|"
       r"v\.\s*[anr]\.|v\.\s*pr\.|v\.|adj\.(?:\s*et\s*s\.)?|adv\.|prép\.|conj\.|pron\.(?:\s*\w+\.)?|int\.|interj\.|"
       r"excl\.|art\.|part\.\s*p\.|loc\.\s*\w+\.|loc\.|pl\.")
ENTRY = re.compile(rf"^(?P<head>[^\s,.;:—\-–][^.;:]{{0,60}}?),\s*(?P<pos>{POS})\s*(?P<rest>.*)$")
ENDING = re.compile(r"-(?:a|ya|ye|ïe|eiye|eye|ëre|ëse|euza|ousa|osa|oua|ua|ia|ya|da|ta|sa|za|ra|na|la|ye|e|ë|aye|âye|ire|ïre|euse|ze|che|chi)$")
PAGE = re.compile(r"^\s*[—-]\s*\d+\s*[—-]\s*$|^\s*\d+\s*$|^### page \d+$|^[A-Z]$")


def lines_of_vocabulary():
    text = TXT.read_text(encoding="utf-8")
    start = text.find(START)
    stop = text.find(STOP, start)
    return text[start:stop].split("\n")


def entries():
    head = None
    for raw in lines_of_vocabulary():
        line = raw.replace("\f", "").replace("’", "'").strip().strip("`'").lstrip("* ").strip()
        if not line or PAGE.match(line):
            continue
        m = ENTRY.match(line)
        if m and m.group("head")[0].islower():
            if head:
                yield head
            head = [m.group("head"), m.group("pos"), m.group("rest")]
        elif head:
            rest = head[2]
            if rest.endswith("¬"):
                head[2] = rest[:-1] + line
            elif rest.endswith("-") and not rest.endswith(" -"):
                head[2] = rest[:-1] + line
            else:
                head[2] = rest + " " + line
    if head:
        yield head


def variants(head: str):
    head = re.sub(r"\([^)]*\)", " ", head)
    out = []
    for part in re.split(r",|\bou\b|\bet\b|=|—", head):  # Tesseract reads many "=" as "—"
        part = " ".join(part.split()).strip(" -")
        if not part or not re.search(r"[a-zà-ÿ]", part):
            continue
        if out and len(part) <= 3 and not part.startswith(out[0][:1]):
            continue  # feminine ending such as "ta", "a"
        if any(c.isdigit() for c in part) or len(part.split()) > 4:
            continue
        part = re.sub(r"(?<=[a-zà-ÿ])A(?![A-Z])", "â", part)  # the scan's â reads as A
        part = ENDING.sub("", part)  # convenablo-a -> convenablo
        out.append(part)
    return out


def gloss_of(rest: str) -> str:
    rest = rest.replace("¬ ", "")
    rest = re.sub(r"\((?:lat|b\.-lat|all|celt|germ|anc|vx|prov|fr|ital|it|esp|gr)[^)]*\)", "", rest)
    rest = re.sub(r"\([^)]*\)", "", rest)
    m = re.match(r"(.+?)(?:\.\s|\.$|$)", rest.strip())
    gloss = m.group(1) if m else rest
    gloss = " ".join(gloss.split()).strip(" ;,:—-")
    gloss = re.sub(r"\s+([;,])", r"\1", gloss)
    if len(gloss) > 1 and gloss[0].isupper() and not gloss[1].isupper():
        gloss = gloss[0].lower() + gloss[1:]
    return gloss


def main():
    rows, seen = [], set()
    for head, pos, rest in entries():
        gloss = gloss_of(rest)
        if not gloss or len(gloss) > 150 or not re.search(r"[a-zà-ÿ]{2}", gloss):
            continue
        for form in variants(head):
            form = unicodedata.normalize("NFC", form.lower() if form.isupper() else form)
            key = (form, gloss)
            if key not in seen:
                seen.add(key)
                rows.append((form, gloss, re.sub(r"\s+", "", pos)))
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss, pos in rows:
            out.write(f"{form}\t{unicodedata.normalize('NFC', gloss)}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
