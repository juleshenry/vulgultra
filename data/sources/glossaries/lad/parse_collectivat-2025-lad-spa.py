#!/usr/bin/env python3
"""Col·lectivaT's Ladino-Spanish lists -> collectivat-2025-lad-spa.tsv.

Source: raw/collectivat-lad-spa/, the Hugging Face dataset collectivat/lad-spa-dictionary
(commit 604d9ec, 2025-10-20; CC BY 4.0 by its card), "created from the Diksionaryo de
Ladino a Espanyol por Güler, Portal i Tinoco" for Col·lectivaT's rule-based
Spanish-to-Ladino translator. Each line is `spanish;ladino`:

- lista_palabras_ladino.txt: words, many of them inflected forms (abordaste;abodrates);
- lista_verbos_ladino_conjugados.txt: conjugated forms of irregular verbs (veis;vesh);
- dic_esp_lad_phr_v2.txt: short phrases and corrections (kept; multiword headwords).

lista_verbos_irregulares.txt is a list of Spanish infinitives only and is not read.
One row per pair: headword = the Ladino side, gloss = the Spanish side, gloss_lang es.
No part of speech in the source.

    python3 parse_collectivat-2025-lad-spa.py
"""
from __future__ import annotations

import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "collectivat-lad-spa"
FILES = ("lista_palabras_ladino.txt", "lista_verbos_ladino_conjugados.txt", "dic_esp_lad_phr_v2.txt")


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def main() -> None:
    rows, seen = [], set()
    for name in FILES:
        for line in (RAW / name).read_text(encoding="utf-8").splitlines():
            if line.count(";") != 1:
                continue
            spanish, ladino = (clean(part) for part in line.split(";"))
            if not spanish or not ladino or (ladino, spanish) in seen:
                continue
            seen.add((ladino, spanish))
            rows.append((ladino, spanish, "es", ""))
    with (HERE / "collectivat-2025-lad-spa.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
