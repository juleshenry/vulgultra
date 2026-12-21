#!/usr/bin/env python3
"""Diksionario de Ladinokomunita: Diksionario de Djudeo-Espanyol a Castellano and ... a Inglez,
"por Orgun, Portal i Tinoco" (A. Güler Orgun, A. Portal, I. Ruiz Tinoco), PDFs made with FPDF,
dated 2018 on archive.org -> orgun-portal-tinoco-2018-diksionario.tsv.

Source: raw/archive-org/orgun-portal-tinoco-2018-castellano.pdf (archive.org item
diksionario-de-djudeo-espanyol-a-castellano-diksionario-de-castellano-a-djudeo-espanyol-pdfdrive-1)
and raw/archive-org/orgun-portal-tinoco-2018-inglez.pdf (item
diksionario-de-djudeo-espanyol-a-inglez-diksionario-de-inglez-a-djudeo-espanyol-pdfdrive-1), read
with pdftotext. This is a later, larger edition of the 2003 dictionary that
guler-portal-tinoco-2003-diksionaryo.tsv reads, with the stress marked on every headword.
Only the first half of each (Djudeo-Espanyol a ...) is read; the second half is the same
pairs reversed. An entry is

    abrígo, avrígo (m): abrigo, refugio. Eg.:Kada padre de famiya deve de asigurar ...
    abafádo / abafáda (adj.): estofado / estofada. Eg.:Mos plaze komer ...

Headword: each form (split at "," and ";"); of "abafádo / abafáda" and "famozo/a" the masculine; stress
accents as printed. Gloss: the text between the colon and "Eg.:", as printed (gloss_lang es
or en). Part of speech: the bracketed tag (m, f noun; v verb; adj; adv; prep; ...).

    python3 parse_orgun-portal-tinoco-2018-diksionario.py
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "archive-org"
SOURCES = (("orgun-portal-tinoco-2018-castellano.pdf", "es", "Diksionario de Castellano a Djudeo-Espanyol"),
           ("orgun-portal-tinoco-2018-inglez.pdf", "en", "Diksionario de Inglez a Djudeo-Espanyol"))
POS = {"m": "noun", "f": "noun", "m/f": "noun", "f/m": "noun", "n": "noun", "v": "verb", "adj": "adj",
       "adv": "adv", "prep": "prep", "konj": "conj", "kon": "conj", "pron": "pron", "interj": "intj",
       "enterj": "intj", "lok. adv": "adv", "lok": "phrase", "art": "det", "num": "num"}
HEAD_LINE = re.compile(r"^(?P<head>[a-zñçáéíóúü'’ ,;/.\-]+?)(?: \((?P<pos>[^)]{1,20})\))?:\s(?P<rest>.*)$")


def text_of(name: str, stop: str) -> str:
    raw = subprocess.run(["pdftotext", str(RAW / name), "-"], capture_output=True, check=True).stdout.decode("utf-8")
    raw = raw.split(stop)[0]
    lines = [line.strip() for line in raw.split("\n")
             if line.strip() and not re.match(r"Pajina \d+/\d+|Diksionario de Ladinokomunita|Diksionario de Djudeo|por Orgun", line.strip())]
    return unicodedata.normalize("NFC", "\n".join(lines))


def main() -> None:
    rows, seen = [], set()
    for name, lang, stop in SOURCES:
        chunks = text_of(name, stop).split("Eg.:")
        for chunk in chunks[:-1]:
            lines = chunk.split("\n")
            start = max((i for i, line in enumerate(lines) if HEAD_LINE.match(line)), default=None)
            if start is None:
                continue
            match = HEAD_LINE.match(lines[start])
            gloss = " ".join([match["rest"]] + lines[start + 1:]).strip()
            gloss = re.sub(r"\s+", " ", gloss).strip(" .")
            pos = POS.get((match["pos"] or "").strip(" ."), "")
            heads = [re.sub(r"/\w{1,3}$", "", re.split(r"\s+/\s+", form.strip())[0]) for form in re.split(r"[,;]", match["head"])]
            for head in heads:
                head = head.strip(" .")
                if head and gloss and (head, gloss, lang) not in seen:
                    seen.add((head, gloss, lang))
                    rows.append((head, gloss, lang, pos))
    with (HERE / "orgun-portal-tinoco-2018-diksionario.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
