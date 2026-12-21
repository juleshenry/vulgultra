#!/usr/bin/env python3
"""José Luis Rodríguez Plasencia, "El habla de Cilleros", Alcántara (Diputación de Cáceres)
72-73 (2010), pp. 135-168: the VOCABULARIO -> rodriguez-plasencia-2010-cilleros.tsv.

Source: raw/rodriguez-plasencia/04-072-073-005-El_habla.pdf (born-digital PDF from
https://archivo.dip-caceres.es/wp-content/uploads/2024/01/04-072-073-005-El_habla.pdf), read
with pdftotext -layout. Cilleros is in the Sierra de Gata, north-west Cáceres (northern
Extremaduran). The vocabulary runs from the heading "VOCABULARIO" to the end:

    ALREOL. Alrededor. 2. Andal alreol de una moza: Cortejarla.
    ARRANCAERA, LA. Última ronda o último vaso de vino que se toma en la
        taberna.

Headword: the capitals before the first full stop (a colon in a few entries), in lower case (accents as printed), the
article after a comma ("ARRANCAERA, LA") dropped; heads printed in two forms ("X, Y" with
no article) give a row each. Gloss: each numbered sense, Spanish (gloss_lang es); a sense
that is a phrase and its meaning ("Andal alreol de una moza: Cortejarla") becomes a row of
the phrase, pos phrase (when the phrase holds the headword; "Referido a los dientes: ..." is
a gloss). Two entries printed on one line are parted. A usage example after the definition ("Dil ancá Manolu.") is kept as
printed when it is not set apart. Part of speech: not given by the source.

    python3 parse_rodriguez-plasencia-2010-cilleros.py
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "raw" / "rodriguez-plasencia" / "04-072-073-005-El_habla.pdf"
UPPER = "A-ZÁÉÍÓÚÑÜ"
START = re.compile(rf"^(?P<head>[{UPPER}][{UPPER} ,()’'-]*?)[.:]\s+(?P<rest>\S.*)$")   # "BORRU: Persona"
ARTICLE = re.compile(r",\s*(?:EL|LA|LOS|LAS|LO)$")


def main() -> None:
    raw = subprocess.run(["pdftotext", "-layout", str(SOURCE), "-"], capture_output=True, check=True).stdout
    text = unicodedata.normalize("NFC", raw.decode("utf-8"))
    text = text[text.index("\nVOCABULARIO\n"):]
    entries: list[str] = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or re.fullmatch(r"\d+\s+José Luis Rodríguez Plasencia|EL HABLA DE CILLEROS\s+\d+|\d+|VOCABULARIO", line):
            continue
        line = re.sub(r"^Z ACHAL", "ZACHAL", line)
        if START.match(line):
            entries.append(line)
        elif entries:
            entries[-1] = entries[-1][:-1] + line if re.search(r"\w-$", entries[-1]) else entries[-1] + " " + line
    entries = [part for entry in entries   # two entries run together on one line: "... aceite. BORRU. Persona"
               for part in re.split(rf"(?<=\. )(?=[{UPPER}]{{3,}}(?:[ ,][{UPPER}]+)*[.:] )", entry)]
    rows, seen = [], set()

    def add(head: str, gloss: str, pos: str) -> None:
        gloss = gloss.strip(" .,;")
        if head and gloss and (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((head, gloss, "es", pos))

    for entry in entries:
        match = START.match(entry)
        head_text = ARTICLE.sub("", match["head"].strip())
        heads = [h.strip().lower() for h in head_text.split(",") if h.strip()]
        for sense in re.split(r"\s\d{1,2}\.\s+", " " + match["rest"]):
            sense = sense.strip()
            if not sense:
                continue
            phrase = re.match(r"^([^:.]{3,60}):\s+(\S.*)$", sense)
            if phrase and phrase[1][0].isupper() and phrase[2][0].isupper() and \
                    any(head[:4] in phrase[1].lower() for head in heads):
                add(phrase[1].strip()[0].lower() + phrase[1].strip()[1:], phrase[2], "phrase")
                continue
            for head in heads:
                add(head, sense, "")
    with (HERE / "rodriguez-plasencia-2010-cilleros.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(entries), "entries,", len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
