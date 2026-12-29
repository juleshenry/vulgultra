#!/usr/bin/env python3
"""Louis Barral with Suzanne Simone, *Dictionnaire français-monégasque*, Mairie de Monaco 1983, as
traditions-monaco.com serves it with a text layer (raw/traditions-monaco/Dico_Fr_Mc_TXT.pdf, 423 pages;
DicoFr-MC.pdf is the same scan with a worse text layer). French → Monégasque, read the other way:
each Monégasque word is a head, the French word its gloss.

The pages are two columns: `pdftotext -layout` keeps them side by side, and each line is cut where the
right column begins (the start most lines of the page share). An entry starts at the column's edge
("*" marks the words the book stars), its continuation lines are indented:
    chape sf capa.                 charge {fardeau) sf carga - charge d'une bouche à feu,: gargussa sf
    charnu a. carnusu, curpüu, purpusu.
The French head (a bracketed sense dropped) and its part of speech come first; the Monégasque up to the
first " - " (sub-entries and phrases follow it) or "•", "." is the translation, "," and ";" separating
words. The text layer reads r as î' (eî'uismu, aî'idu: eroismu, aridu), put back; a word cut at a
line's end is joined. Heads are the Monégasque words of one to three words; machine reading, so the table is marked
.scan (the coverage count weighs a scan below a read text).
Writes lij/barral-1983-monegasque.scan.tsv: headword, gloss (French), gloss_lang fr, pos.

    .venv/bin/python3 -I parse_barral-1983-monegasque.py
"""
from __future__ import annotations

import collections
import csv
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "traditions-monaco" / "Dico_Fr_Mc_TXT.pdf"
OUT = HERE / "barral-1983-monegasque.scan.tsv"
POS = {"sm": "noun", "sf": "noun", "s": "noun", "nm": "noun", "nf": "noun", "smpl": "noun", "sfpl": "noun",
       "a": "adj", "adj": "adj", "v": "verb", "vi": "verb", "vt": "verb", "vpr": "verb", "adv": "adv", "prép": "prep",
       "prep": "prep", "conj": "conj", "pr": "pron", "pron": "pron", "interj": "intj", "int": "intj", "a.s": "adj"}
POS_AT = r"(?:s\.?m\.?|s\.?f\.?|s/|si|nm|nf|s|a\.s|a\.ind|a|adj|v|vi|vt|vpr|adv|prép|prep|conj|pron|pr|interj|int)\.?"
ENTRY = re.compile(rf"^\*?\s*(?P<french>[a-zàâäçéèêëîïôöùûüœ' \-]+?(?:\s*[({{][^)]*\))?)\s+(?P<pos>{POS_AT})\s+(?P<rest>.+)$")


def columns(page: str) -> tuple[list[str], list[str]]:
    lines = [line for line in page.splitlines() if line.strip()]
    starts = collections.Counter()
    for line in lines:
        for match in re.finditer(r"\S\s{2,}(\S)", line):
            if 30 <= match.start(1) <= 90:
                starts[match.start(1)] += 1
    if not starts:
        return lines, []
    cut = max(starts, key=lambda position: sum(n for p, n in starts.items() if abs(p - position) <= 2))
    left, right = [], []
    for line in lines[1:]:   # the first line is the running head (CHA - 60 - CHÂ)
        gap = re.search(r"\s{2,}", line[max(0, cut - 6):cut + 2])
        split = (max(0, cut - 6) + gap.start()) if gap else (cut if len(line) > cut and line[cut - 1] == " " else len(line))
        left.append(line[:split].rstrip())
        right.append(line[split:].rstrip())
    return left, right


def entries(column: list[str]) -> list[str]:
    found: list[str] = []
    edge = min((len(line) - len(line.lstrip(" *.")) for line in column if line.strip()), default=0)
    for line in column:
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" *."))
        if indent <= edge + 1 or not found:
            found.append(line.strip())
        elif re.search(r"[^\W\d_]-$", found[-1]):   # a word cut at the line's end: trabü- / chetu
            found[-1] = found[-1][:-1] + line.strip()
        else:
            found[-1] += " " + line.strip()
    return found


def rows_of(entry: str) -> list[tuple[str, str, str]]:
    entry = re.sub(r"^[*.·•'\s]+", "", entry).replace("{", "(")
    match = ENTRY.match(entry)
    if not match:
        return []
    french = re.sub(r"\s*\([^)]*\)", "", match.group("french")).strip()
    pos = POS.get(match.group("pos").replace(".", "").replace("/", "f").replace("si", "sf"), "")
    translation = re.split(r"\s[-–•]\s|\s[•']\s|\.\s|\.$|:", match.group("rest"))[0]
    rows = []
    for word in re.split(r"\s*[,;]\s*", translation.replace("î'", "r").replace("i'", "r")):
        word = re.sub(r"([^\W\d_])- ([^\W\d_])", r"\1\2", word)   # cut and not rejoined: remastc- gà
        word = re.sub(rf"^(?:{POS_AT}\s+)+", "", word.strip(" .,;-"))   # sm. messagiu, sf letra
        word = re.sub(rf"(?:\s+{POS_AT})+[\s\-]*$", "", " " + word).strip(" -")
        if re.fullmatch(POS_AT, word) or " - " in word:
            continue
        if (word and len(word.split()) <= 3 and re.fullmatch(r"[a-zàâäçéèêëîïìòôöùûüœñ' \-]+", word)
                and len(word) > 1 and french and word != french):
            rows.append((word, french, pos))
    return rows


def main() -> None:
    text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", str(PDF), "-"], capture_output=True, text=True,
                          check=True).stdout
    rows: dict[tuple[str, str, str], None] = {}
    for page in text.split("\f"):
        left, right = columns(page)
        for column in (left, right):
            for entry in entries(column):
                for row in rows_of(entry):
                    rows[row] = None
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        for head, gloss, pos in rows:
            writer.writerow([head, gloss, "fr", pos])
    print(f"lij/{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
