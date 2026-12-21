#!/usr/bin/env python3
"""Tiot diqchionnaire Chti (paroledechti.com, 2003) -> headword-gloss table.

A small dictionary of the Picard of the Nord (Lille-Valenciennes mining
basin, "chti"), each entry `Headword [ipa] (pos) : French gloss` followed by an
example from songs. The PDF (https://web.archive.org/web/2012id_/http://www.paroledechti.com/dico.pdf,
sources.toml) was turned into text with `pdftotext` (reading order):
raw/tiot_diqchionnaire_chti.raw.txt, which this script reads;
raw/tiot_diqchionnaire_chti.txt is the -layout text, kept for reading by eye.

Rules: a line `Head (pos) : gloss` (IPA in brackets optional, a reflexive
"(s')" allowed before the part of speech) starts an entry; if the gloss is
empty, the numbered lines "1. ..." "2. ..." that follow give one row each.
"A ou B" in the headword gives two rows; "(e)" feminine endings and the
reflexive mark are taken off the headword. "Syn: ..." tails and "(Merci à ... pour ce
mot)" are cut from the gloss; letter-spaced lines ("b r i quet") are dropped.
A gloss that wraps onto the next line is cut at the line end. Proper names (n.prop.) are dropped.

    python3 parse_tiot-2003-chti.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "tiot_diqchionnaire_chti.raw.txt"
OUT = HERE / "tiot-2003-chti.tsv"

ENTRY = re.compile(
    r"^(?P<head>[^()\[\]:]{1,50}?)\s*(?:\[[^\]]*\]\s*)?(?:\((?:e|s’|s'|se)\)\s*)*"
    r"\((?P<pos>[^)]{1,25})\)\s*(?::\s*(?P<gloss>.*)|$)")  # no colon when numbered senses follow
SENSE = re.compile(r"^\s*\d\.\s*(.+)$")
SYN = re.compile(r"\s*\b(?:Syn|syn)\.?\s*:.*$")
THANKS = re.compile(r"\s*\(Merci[^)]*\)?", re.I)
SPACED = re.compile(r"(?:\b\w\s){3,}")  # "b r i quet": letter-spaced text in the PDF


def spaced(text: str) -> bool:
    """Letter-spaced text ("c ai l l au"): most tokens one or two characters long."""
    tokens = text.split()
    return bool(SPACED.search(text)) or (len(tokens) >= 3 and sum(len(t) <= 2 for t in tokens) * 2 > len(tokens))


def clean_gloss(text: str) -> str:
    text = THANKS.sub("", SYN.sub("", text))
    text = " ".join(text.split()).strip(" .;:-")
    if text[:1].isupper() and not text[1:2].isupper():
        text = text[0].lower() + text[1:]
    return text


def entries():
    lines = SRC.read_text(encoding="utf-8").replace("\f", "\n").split("\n")
    for i, line in enumerate(lines):
        line = unicodedata.normalize("NFC", line.strip())
        m = ENTRY.match(line)
        if not m:
            continue
        head, pos, gloss = m.group("head"), m.group("pos").strip(), m.group("gloss") or ""
        if "prop" in pos:
            continue
        glosses = [gloss] if clean_gloss(gloss) else []
        if not glosses:
            for nxt in lines[i + 1:i + 12]:
                sm = SENSE.match(unicodedata.normalize("NFC", nxt))
                if sm:
                    glosses.append(sm.group(1))
                elif ENTRY.match(nxt.strip()) or re.match(r"^[A-ZÀ-Ý][^()]{0,40}\([^)]{1,25}\)\s*$", nxt.strip()):
                    break  # the next entry, with or without its colon ("Babache (n.f.)")
        for g in glosses:
            g = clean_gloss(g)
            if g and not re.match(r"voir\b", g):  # "voir Biroute": a cross-reference
                yield head, g, pos


def main() -> None:
    seen, rows = set(), []
    for head, gloss, pos in entries():
        if spaced(head) or spaced(pos) or SPACED.search(gloss):
            continue
        for variant in re.split(r"\s+ou\s+|\s*[/,]\s*", head):
            word = re.sub(r"\s*\((?:e|s’|s'|se)\)\s*", "", variant).strip(" .!?")
            word = " ".join(word.split())
            if not word or not any(ch.isalpha() for ch in word):
                continue
            if word[:1].isupper() and not word[1:2].isupper():
                word = word[0].lower() + word[1:]
            if (word, gloss) in seen:
                continue
            seen.add((word, gloss))
            rows.append((word, gloss, pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
