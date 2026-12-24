#!/usr/bin/env python3
"""Mattioli 1879, *Vocabolario romagnolo-italiano*
raw/vocabolarioroma01mattgoog_voted.txt  ->  mattioli-1879-romagnolo.tsv

Antonio Mattioli, Vocabolario romagnolo-italiano, Imola, Galeati, 1879. archive.org holds three
Google scans of the book (`vocabolarioroma00mattgoog`, `...01...`, `...02...`); the page images
of `vocabolarioroma01mattgoog` (its _jp2.zip) are read again by Apple Vision and by Tesseract,
column by column, and the two readings voted line by line (north-italy-tools/, see
SOURCES-north-italy.md); archive.org's ABBYY text of all three scans is the third witness.
Variety: Romagnol of Imola and its plain. The printed entry:

    Bufét. BUFFETTO, sm. Colpo di un dito che ...
    Bugadér. BUCATAJO, LAVANDAJO, CURANDAJO, sm. Chi lava i panni a prezzo.
    Buferia. V. Bófa.                                          (a cross-reference: left out)

a bold headword, a stop, the Italian equivalents in small capitals, its part of speech (sm. sf.
va. vn. ...), a definition. Each headword the table takes is cut from its page image and read by
eye (readings/mattioli-1879-headwords.tsv, north-italy-tools/headword_tiles.py), the line's own
reading going to its rows (voted_tables.LineHeads): the bold headwords are what the OCR reads worst.
The book spells z "aspro" z and z "dolce" ż (its table of signs: Zéi zio, Żéi giglio); every
headword with a z or one the OCR read with s for z was read a second time, enlarged, for the dot.

Method: a line opens an entry when it is a headword of one or two words, a stop, one or more
equivalents in capitals parted by commas, and either a part-of-speech label (the OCR's misreadings
of the label, "8m." "em." "ef." "vo.", taken too) or the end of the line (the list goes on below),
and when it sticks out to the left of the lines around it (the book is set with a hanging indent;
voted_tables.line_indents): lines inside an entry that look the same ("Mendicare. ACCATTO, sm.",
the derived words) do not. A line level with its neighbours is still taken when its headword is
one capitalised word that is no Italian word (a run of one-line entries has no indented lines).
Every equivalent whose words are all Italian (voted_tables.italian: the 50,000 most frequent words
and Wiktionary's Italian forms, j read as i) is a row; the rest are OCR misreadings ("BUPrONE"). The headword gets a
lower-case first letter, the equivalents lower case. Rows: headword, Italian equivalent, gloss_lang
it, pos (sm sf -> noun, va vn vr -> verb, ag -> adj, av -> adv).

Checked against the print (north-italy-tools/sample_lines.py, 23 December 2026): 50 rows drawn at
random (seed 31) and read against their printed lines, 46 right. The four wrong are marks on a
headword: Albërgh for Albèrgh, Grèl for Grél, Discéndér for Discénder, Arivè where the print's
mark is half lost. A first draw (seed 29) found 45 of 50, the wrong ones mostly a headword taken from
a second entry the OCR read alike ("Set." for Màmel, now each line takes its own reading) and a
cross-reference "(morsa)" taken for an equivalent.

    python3 parse_mattioli-1879-romagnolo.py
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "north-italy-tools"))
import voted_tables  # noqa: E402

SCAN = "vocabolarioroma01mattgoog"
SOURCE = HERE / "raw" / f"{SCAN}_voted.txt"
READINGS = HERE / "readings" / "mattioli-1879-headwords.tsv"
TARGET = HERE / "mattioli-1879-romagnolo.tsv"
CAPS = r"[A-ZÀ-Ý][A-ZÀ-Ý'’ ]*[A-ZÀ-Ý]"
ENTRY = re.compile(r"^(?P<head>[^\W\d_][^\s.,\\|}]*?(?:\s[^\W\d_][^\s.,\\|}]*)?)\s*[.,\\|})\]]\s*"
                   r"(?P<it>" + CAPS + r"(?:\s*,\s*" + CAPS + r")*)"
                   r"(?:\s*[,.]\s*(?P<pos>[a-z8]{2,4})\b\.?|\s*,?\s*(?P<end>[A-ZÀ-Ý]*-?)$)")
POS = {"sm": "noun", "sf": "noun", "smf": "noun", "ag": "adj", "av": "adv", "va": "verb", "vn": "verb", "vr": "verb",
       "vrec": "verb", "prep": "prep", "cong": "conj", "int": "interj", "pron": "pron", "num": "num", "art": "det",
       # the OCR's misreadings of the label
       "8m": "noun", "8f": "noun", "em": "noun", "ef": "noun", "am": "noun", "af": "noun", "sin": "noun",
       "vo": "verb", "ya": "verb", "vu": "verb", "yn": "verb", "agg": "adj", "avv": "adv"}
OUTDENT = 12  # px: the first line of an entry starts this far left of the lines around it, or more
HEAD = re.compile(r"[A-ZÀ-Ý]?[a-zà-öø-ÿ'’]+(?: [a-zà-öø-ÿ'’]{2,})?")
# abbreviations that open a line inside an entry ("dim. BUFFONCELLO, BUFFONCINO. pegg. ...")
NOT_HEADS = {"dim", "pegg", "agg", "accr", "sup", "avv", "vezz", "fig", "cfr", "v", "pl", "fem", "masc", "sm", "sf", "va",
             "vn", "vr", "prov", "dett", "term", "lat", "fr", "it", "voc", "ant", "id", "ib", "es", "nell", "nel", "anche"}


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def entries(path: Path) -> list[tuple[str, list[str], str]]:
    indents = voted_tables.line_indents(path.parent, SCAN)
    heads = voted_tables.LineHeads(path.parent, [SCAN], READINGS, capitalized=True)
    found = []
    for number, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = re.sub(r"\s+", " ", nfc(raw)).strip()
        match = ENTRY.match(line)
        if not match or match["head"].lower() in NOT_HEADS:
            continue
        head = match["head"]
        if indents.get(number, -OUTDENT) > -OUTDENT:
            # not sticking out: a line inside an entry ("Mendicare. ACCATTO, ..."), unless it is a
            # one-word capitalised headword that is no Italian word (runs of one-line entries)
            if " " in head or not head[0].isupper() or voted_tables.italian(head):
                continue
        label = match["pos"]
        if label is not None and label not in POS:
            continue
        if not HEAD.fullmatch(head) or (" " in head and not head[0].isupper()):
            continue  # two words without a capital: the end of a sentence above ("del giuoco. RIVINCERE")
        head = heads(number, head[0].lower() + head[1:])
        if head is None:
            continue
        equivalents = [piece.strip().replace("’", "'") for piece in match["it"].split(",")]
        found.append((head, equivalents, POS.get(label or "", "")))
    return found


def main() -> None:
    rows, seen = [], set()
    for head, equivalents, pos in entries(SOURCE):
        headword = head[0].lower() + head[1:]
        for italian in equivalents:
            italian = italian.lower()
            if len(italian) < 2 or italian.endswith("-") or not all(voted_tables.italian(word) for word in italian.replace("'", "' ").split()):
                continue
            row = (headword, italian, "it", pos)
            if row not in seen:
                seen.add(row)
                rows.append(row)
    with TARGET.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(TARGET.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
