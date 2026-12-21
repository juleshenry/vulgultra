#!/usr/bin/env python3
"""Motier Galo-Françaez (Atelier de gallo, Résidence La Perrière, Héric, 2019) -> table.

A Gallo-French dictionary of the Héric area (Loire-Atlantique) collected in a
care home's Gallo workshop: about 530 entries, each
    Headword [IPA] : pos. Definition. Gallo example. French translation.
raw/motier_galo_francaez_2019.pdf is the booklet; raw/motier_galo_francaez_2019.txt
is `pdftotext` (reading order, no -layout) of it, which this script reads.

Rules: an entry starts on a line "Word [ipa] :" and runs to the next entry or
blank line. The headword is the text before the IPA bracket, with bracketed
notes ("(se)", "(44)") taken off; "A / B" gives two rows. The part of speech
is the run of abbreviations after the colon (n. m., v. tr., adj., ...). The
gloss is the first sentence of the definition (labels such as "Région." are
skipped; numbered senses "1. ... 2. ..." give one row each; the first letter
is lower-cased). Toponyms (topon.) and first names (nb.) are dropped.

    python3 parse_motier-2019-heric.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "motier_galo_francaez_2019.txt"
OUT = HERE / "motier-2019-heric.tsv"

START = re.compile(r"^[\f\ufeff\s]*([^\[\]:~]{1,60}?)\s*\[([^\]]*)\]\s*[\]̃]?\s*\??\s*:\s*(.*)$")
ABBR = (r"n\.\s*m\.|n\.\s*f\.|n\.m\.|n\.f\.|n\.|nom\b|adj\.(?:\s*(?:num|qual)\.)?|adv\.|art\.|bot\.|conj\.|"
        r"exp\.|expr\.|interj\.|loc\.(?:\s*(?:adv|verb|prép|adj)\.)?|nb\.|pl\.|prép\.|"
        r"pron\.(?:\s*(?:dém|indéf|interr|pers|pos)\.)?|région\.|v\.\s*(?:tr|intr|pron|t|i)\.|v\.|topon\.|"
        r"et\b|ou\b|m\.|f\.")
POS = re.compile(rf"^((?:(?:{ABBR})\s*,?\s*)+)", re.I)
LABELS = re.compile(r"^(?:région|régionalisme|fig|vieux|péj|syn)\.\s*", re.I)
BRACKETS = re.compile(r"\s*\([^)]*\)\s*")


def entries():
    head = None
    body: list[str] = []
    for raw_line in SRC.read_text(encoding="utf-8").split("\n"):
        m = START.match(raw_line)
        if m:
            if head:
                yield head, " ".join(body)
            head = m.group(1)
            body = [m.group(3)]
        elif head and raw_line.strip() and not raw_line.strip().startswith("~"):
            body.append(raw_line.strip())
        elif head:
            yield head, " ".join(body)
            head, body = None, []
    if head:
        yield head, " ".join(body)


def first_sentence(text: str) -> str:
    text = LABELS.sub("", text.strip())
    m = re.search(r"[.!?](?=\s+[A-ZÀ-ÖØ-Þ‘'\"«]|\s*$)", text)
    return (text[: m.start()] if m else text).strip(" .;:")


def rows():
    seen = set()
    for head, body in entries():
        body = unicodedata.normalize("NFC", " ".join(body.split()))
        pm = POS.match(body)
        pos = " ".join(pm.group(1).split()).rstrip(" ,") if pm else ""
        if re.search(r"\b(?:topon|nb)\.", pos):
            continue
        rest = body[pm.end():] if pm else body
        senses = [first_sentence(part) for part in re.split(r"(?:^|\s)\d\.\s+", rest)]
        for gloss in senses:
            if gloss:
                yield from variants(head, gloss, pos, seen)


def variants(head, gloss, pos, seen):
    gloss = gloss[0].lower() + gloss[1:] if not gloss[1:2].isupper() else gloss
    for variant in head.split("/"):
        word = BRACKETS.sub(" ", unicodedata.normalize("NFC", variant))
        word = " ".join(word.split()).strip(" .!?,")
        if not word:
            continue
        word = word[0].lower() + word[1:] if not word[1:2].isupper() else word
        if (word, gloss) in seen:
            continue
        seen.add((word, gloss))
        yield word, gloss, pos


def main() -> None:
    out = list(rows())
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in out:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(out)} rows, {len({r[0] for r in out})} headwords")


if __name__ == "__main__":
    main()
