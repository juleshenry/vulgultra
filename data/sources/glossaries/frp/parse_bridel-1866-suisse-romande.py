#!/usr/bin/env python3
"""Bridel 1866, Glossaire du patois de la Suisse romande -> headword-gloss table.

Source: Ph.-C. Bridel, *Glossaire du patois de la Suisse romande*, ed. L. Favrat,
Lausanne, 1866 (Mémoires et documents de la Société d'histoire de la Suisse romande 21).
archive.org item `glossairedupatoi00briduoft`, OCR text raw/glossairedupatoi00briduoft_djvu.txt
(https://archive.org/download/glossairedupatoi00briduoft/glossairedupatoi00briduoft_djvu.txt).
Varieties: Vaud, Fribourg (Gruyère), Valais, Neuchâtel, Jura bernois (a few Jura entries are
Franc-Comtois-like); the area is often named in parentheses at the end of the article.

An article starts a line with the headword in capitals: `EINSOSSA, EINSOKKA, v. Salir ses
souliers ... L. soccus. (Val d'Illiez.)`. Rows: each headword variant (lower-cased), gloss =
the French text after the part of speech up to the first full stop, the first capital lowered.
Variants given inside the article as `— Untheta, id.` get the same gloss. Feminine endings
(`EINROMMA, AHIE`) are dropped. The appendix (parables, songs) is not used.

    python3 parse_bridel-1866-suisse-romande.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "glossairedupatoi00briduoft_djvu.txt"
OUT = HERE / "bridel-1866-suisse-romande.tsv"

CAPS = "A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒÆ"
POS = (r"s\.\s*[mf/]\.(?:\s*p[li1]\.)?|s\.\s*m\.\s*et\s*f\.|[vV]\.\s*[anr]\.|[vV]\.|adj\.(?:\s*\w+\.)?|adv\.|"
       r"prép\.|conj\.|pron\.(?:\s*\w+\.)?|interj\.|int\.|part\.(?:\s*p\w*\.)?|art\.|loc\.(?:\s*\w+\.)?|pl\.|s\.")
ENTRY = re.compile(rf"^(?P<head>[{CAPS}][{CAPS}'’ \-;,()a-z]{{0,70}}?),\s*(?P<pos>{POS})\s*(?P<rest>.*)$")
PAGE = re.compile(r"^\s*\d+\s+[A-Z]{2,4}\s*$|^\s*[A-Z]{2,4}\s+\w{1,4}\s*$|^\s*\d+\s*$")
ID_VARIANT = re.compile(r"—\s*([A-ZÀ-Ü][a-zà-ÿ'’\-]+(?:\s[a-zà-ÿ'’\-]+)?)\s*,\s*id\.")


def lines():
    text = TXT.read_text(encoding="utf-8")
    start = text.find("\nABADDA")
    stop = text.find("\nAPPENDICE", start)
    return text[start:stop].split("\n")


def entries():
    head = None
    for raw in lines():
        line = raw.strip()
        if not line or PAGE.match(line):
            continue
        m = ENTRY.match(line)
        if m and sum(c.isupper() for c in m.group("head")) >= 2:
            if head:
                yield head
            head = [m.group("head"), m.group("pos"), m.group("rest")]
        elif head:
            rest = head[2]
            head[2] = rest[:-1] + line if rest.endswith("-") and not rest.endswith(" -") else rest + " " + line
    if head:
        yield head


def variants(head: str):
    head = re.sub(r"\((?:s'|se|s’)\)", "", head)
    out = []
    for part in re.split(r"[,;]|\bou\b", head):
        part = " ".join(part.split()).strip(" -()")
        letters = [c for c in part if c.isalpha()]
        if not letters or sum(c.isupper() for c in letters) < len(letters) * 0.7:
            continue
        if out and len(letters) <= 4:
            continue  # feminine ending: AHIE, IA, SA
        if any(c.isdigit() for c in part) or len(part.split()) > 4:
            continue
        out.append(part.lower())
    return out


def gloss_of(rest: str) -> str:
    rest = re.sub(r"\([^)]*\)", "", rest)
    m = re.match(r"(.+?)(?:\.\s|\.$|$)", rest.strip())
    gloss = " ".join((m.group(1) if m else rest).split()).strip(" ;,:—-")
    gloss = re.sub(r"\s+([;,])", r"\1", gloss)
    if len(gloss) > 1 and gloss[0].isupper() and not gloss[1].isupper():
        gloss = gloss[0].lower() + gloss[1:]
    return gloss


def main():
    rows, seen = [], set()

    def add(form, gloss, pos):
        form = unicodedata.normalize("NFC", form)
        gloss = unicodedata.normalize("NFC", gloss)
        if (form, gloss) not in seen:
            seen.add((form, gloss))
            rows.append((form, gloss, pos))

    for head, pos, rest in entries():
        gloss = gloss_of(rest)
        if not gloss or len(gloss) > 150 or not re.search(r"[a-zà-ÿ]{2}", gloss) or gloss.startswith(("voy", "Voy")):
            continue
        pos = re.sub(r"\s+", "", pos).replace("V.", "v.").replace("/.", "f.").replace("pi.", "pl.").replace("p1.", "pl.")
        for form in variants(head):
            add(form, gloss, pos)
        for extra in ID_VARIANT.findall(rest):
            add(extra.lower(), gloss, pos)
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss, pos in rows:
            out.write(f"{form}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
