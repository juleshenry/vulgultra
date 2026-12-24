#!/usr/bin/env python3
"""Ercolani, *Vocabolario romagnolo-italiano* (Ravenna, 1960s)
raw/vocabolarioromag00ercouoft_voted.txt + readings/ercolani-1960-headwords.tsv  ->  ercolani-1960-romagnolo.tsv

Libero Ercolani, Vocabolario romagnolo-italiano, Ravenna, Edizioni del Girasole for the Monte di
Ravenna (archive.org `vocabolarioromag00ercouoft`, Toronto scan, 542 leaves; the year is not on
the item; the 1960s edition). Variety: Romagnol of Ravenna (Bastia). The printed entry:

    Clumbēla, sf. Colombella, Palumbella.
    Pl. Clumbēli.
    Ciuẓèta, sf. La costellazione delle Pleiadi.

the headword in bold with its accents, the part of speech (sm. sf. agg. prt. int. tr. rfl. avv.),
the Italian equivalents, then plural and feminine lines, notes and phrases. Only entries with a
part-of-speech label are taken (plural lines end without a stop, so a following line cannot be
told from a continuation otherwise). The book prints letters no OCR model has: ē (macron) beside
ë, ĕ ŏ (breve), and s z with a dot below (ṣ ẓ).

The text: the page images (the item's jp2 scans) read again by Apple Vision and by Tesseract
column by column, the two readings voted line by line (../north-italy-tools: vision_ocr.swift,
ocr_columns.py, vote_ocr.py; Vision's ș for ṣ put back). The headwords: every headword the parser
takes from that text was cut from the page image and read by eye, letter for letter with every
mark (headword_tiles.py; 8,771 headwords on 118 sheets, read 2026-12-23), and the reading
replaces the OCR one: readings/ercolani-1960-headwords.tsv (ocr, leaf, box, read). A cut that held
no bold headword (a phrase line or a running head taken for an entry) is read "?" and its rows
dropped. The readings changed about four headwords in ten, nearly all for a dot or a macron. Each
entry line takes the reading of its own cut (voted_tables.LineHeads): two entries the OCR read
alike ("Zacval" for both Ẓacval and Ẓàcval, "Taje" for the two Tajê) are read one by one, 432 of
them in a second pass (north-italy-tools/line_tiles.py).

Method (the same in every OCR dictionary parser of this region, built from one template): the
text is read line by line; page numbers and running heads (short lines) are skipped; a line opens
an entry when it matches START below (and, where REQUIRE_LABEL is set, a part-of-speech label
follows); the lines after it are joined, hyphenated breaks mended. The part-of-speech label is
read off, then technical labels ("T. di Cuc.") and notes in brackets; an entry that is only a
cross-reference ("V. ...") is left out. The Italian equivalents are the comma-separated pieces of
the first sentence, as long as each piece is one to three words, every word looks like Italian (a
word of data/sources/frequency/it_50k.txt or data/words/it_words.json, or a word ending in a vowel
without letter sequences Italian does not have); the first piece that fails ends the list. Phrase
entries (several dialect words) are not taken. Headwords are put in lower case. An equivalent with
a capital inside ("Calpestio Scalpicio": the "|" between them lost) is cut in two
(voted_tables.split_capitals).

Sample (2026-12-23, 50 random rows, each read against a crop of its printed line,
north-italy-tools/sample_lines.py): 48 of 50 right, every headword right; the two wrong rows were
two equivalents run together, since cut apart. The 506 rows the line-by-line readings added: 24
drawn at random and read against their printed lines, all right.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "north-italy-tools"))
import voted_tables  # noqa: E402

SCAN = "vocabolarioromag00ercouoft"
SCANS = [SCAN]
SOURCE = HERE / "raw" / f"{SCAN}_voted.txt"
READINGS = HERE / "readings" / "ercolani-1960-headwords.tsv"
TARGET = HERE / "ercolani-1960-romagnolo.tsv"

L = "a-zà-öø-ÿāăēĕīĭōŏūŭṣẓ"           # lower-case letters: accented ones, the macron, the breve, the dot below
U = "A-ZÀ-ÖØ-ÞĀĂĒĔĪĬŌŎŪŬṢẒ"
# an entry opens a line: the headword with a capital and its accents, a comma, the part of speech
START = re.compile(r"^(?P<head>[" + U + r"][" + L + r"'’]*)\s*,\s+(?P<rest>.+)$")
REQUIRE_LABEL = True                    # every entry names its part of speech
PREVIOUS_END = False                    # plural lines ("Pl. Curt") end without a stop
GLOSS_MODE = "first"                    # the Italian equivalents open the entry


def head_form(head: str) -> str:
    return head[0].lower() + head[1:]
# Ercolani's labels: sm. sf. agg. prt. (participle) int. tr. rfl. avv. (read "aw.") pr. (pronome) ...
LABEL = re.compile(
    r"^(?:(?P<noun>sm\.|sf\.|smf\.|s\.\s*[mf]\.|m\.|f\.|n\.\s*pr\.)|(?P<verb>int\.|intr\.|tr\.|rfl\.|v\.)"
    r"|(?P<adj>agg\.|prt\.|add\.)|(?P<adv>avv\.|aw\.|av\.)|(?P<pron>pr\.|pron\.)|(?P<prep>prep\.)"
    r"|(?P<conj>cong\.)|(?P<interj>esci\.|escl\.|inter\.|interiez\.)|(?P<other>pl\.|e\b|,))\s*")
# part-of-speech labels at the start of an entry (OCR variants: 8. for s., V. for v.)
LABEL = globals().get("LABEL") or re.compile(
    r"^(?:(?P<noun>[s8S5]\.\s*[mf]\.?(?:\s*pl\.?)?|n\.(?:\s*[mf]\.)?|sm\b\.?|sf\b\.?|sost\.)"
    r"|(?P<verb>[vV]\.\s*(?:a|n|r|att|neut|rifl|intr|tr)\.(?:\s*e\s*(?:a|n|r|p)\.)*(?:\s*p\.)?|verb\.|int\.|intr\.|tr\.|rifl\.)"
    r"|(?P<adj>add\.|agg\.|ad\.|adj\.)"
    r"|(?P<adv>avv\.|av\.)"
    r"|(?P<prep>prep\.)|(?P<conj>cong\.|cog\.)|(?P<interj>interj?\.|interiez\.)|(?P<pron>pron\.)"
    r"|(?P<other>m\.|f\.|pl\.|sing\.|e\b|ed\b))\s*")
CAPITAL_GLOSS = globals().get("CAPITAL_GLOSS", True)
MAX_GLOSSES = globals().get("MAX_GLOSSES", 12)
NOT_HEADS = {"fig", "vedi", "dimin", "accr", "met", "prov", "lat", "fr", "ital", "detto", "dicesi", "anche",
             "come", "per", "dal", "del", "della", "lo", "la", "il", "le", "gli", "un", "una", "si", "pl", "sing"}
NOT_GLOSSES = {"nel", "nella", "nello", "nei", "nelle", "voce", "voci", "detto", "dicesi", "si", "lo", "la", "il", "per",
               "dal", "del", "della", "di", "da", "in", "con", "come", "che", "e", "ed", "o", "od", "ma", "anche", "vedi",
               "dim", "pi", "più", "accr", "pegg", "fig", "lat", "fr", "part", "add", "agg", "avv", "sost"}
LEADING_NOTE = re.compile(r"^(?:T\.\s*(?:d\S{0,4}\s+)?\S+?\.\s*|Fig\.\s*|fig\.\s*|met\.\s*|Met\.\s*|scherz\.\s*|Scherz\.\s*|Dimin\.\s*|Accr\.\s*|\([^()]*\)\s*)")
VOWEL_END = re.compile(r"[aeiouàèéìòóù]['’]?$")
UNITALIAN = re.compile(r"[kwxy]|[^aeiouàèéìòóù'’]{4,}|(?<![cgs])h|^h(?![aoi]$)|j(?![aeiouàèéìòóù])|tl|dl|fb|bc|cb|ìi|iì|ii.")
LATIN = globals().get("LATIN") or re.compile(r"(?!x)x")    # books that print Latin beside the Italian set this
FREQUENCY = HERE.parents[1] / "frequency" / "it_50k.txt"
WORDS = HERE.parents[2] / "words" / "it_words.json"
ITALIAN = {line.split()[0].lower() for line in FREQUENCY.read_text(encoding="utf-8").splitlines() if line.strip()}
ITALIAN |= {key.lower() for key in json.loads(WORDS.read_text(encoding="utf-8"))["entries"]}
GLOSS_WORD = re.compile(r"[" + U + L + r"]?[" + L + r"]+(?:['’][" + L + r"]+)?['’]?")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def lines():
    """(scan, line number in the voted text, line) for each line of text."""
    for number, raw in enumerate(SOURCE.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = nfc(raw).replace("\u00ad", "").strip()
        line = re.sub(r"\s+", " ", line)
        if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
            continue             # blank, running head, page number
        yield SCAN, number, line


def entries():
    """(headword as printed, text after it) for each line that opens an entry."""
    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=True)
    head, body, previous = None, "", "."
    for scan, number, line in lines():
        match = START.match(line)
        if match and (not PREVIOUS_END or re.search(r"[.!?)\]]\s*$", previous)) and good_head(match.group("head")) \
                and (not REQUIRE_LABEL or LABEL.match(match.group("rest"))) and match.group("head").lower() not in NOT_HEADS:
            if head:
                yield head, body
            head, body = heads(number, head_form(match.group("head")), scan), match.group("rest")
        elif head:
            if body.endswith("-") and re.match(r"[" + L + r"]", line):
                body = body[:-1] + line
            else:
                body = body + " " + line
        previous = line
    if head:
        yield head, body


def good_head(head: str) -> bool:
    word = head.lower()
    return bool(re.fullmatch(r"[" + L + r"]+(?:['’][" + L + r"]+)*['’]?", word)) and len(word) >= 2 \
        and not re.search(r"(.)\1\1", word) and re.search(r"[aeiouàèéìòóùâêîôû]", word)


def italian(word: str) -> bool:
    """A known Italian word, or one shaped like one (OCR blots seldom are)."""
    word = word.lower().replace("’", "'")
    if word in ITALIAN or word.replace("j", "i") in ITALIAN:
        return True
    return bool(VOWEL_END.search(word)) and not UNITALIAN.search(word) and not LATIN.search(word)


def glosses(text: str) -> tuple[list[str], str]:
    pos = ""
    text = re.sub(r"\b(sm|sf|agg|avv|int|tr|rfl|prt|add)\s+\.", r"\1.", text)       # "sf ." for "sf."
    text = re.split(r"\s(?:PI|Pl|P1|PL)\.\s", text)[0]                               # the plural line ("Pl. Curt")
    text = re.sub(r"\s*[|\]]\s*", ", ", text)                                       # "|" parts senses
    for _ in range(4):
        match = LABEL.match(text)
        if not match:
            break
        pos = pos or next((name for name, value in match.groupdict().items() if value and name != "other"), "")
        text = text[match.end():]
    for _ in range(3):
        text = LEADING_NOTE.sub("", text, count=1)
    text = re.sub(r"^[=.,;\s]+", "", text)     # "gèst, s. m. = gesto"; the stop after a note
    if re.match(r"[Vv]\.\s+[" + U + r"][" + L + r"]+(?:are|ere|ire|arsi|ersi|irsi)\b", text):
        pos, text = pos or "verb", text[2:].lstrip()      # "V." printed for verbo
    if re.match(r"[Vv]\.\s+[" + U + r"]", text) or re.match(r"[Vv]edi\b", text):
        return [], pos                       # a cross-reference
    if GLOSS_MODE == "last":               # the Italian closes the entry: "Gàta - la femmina del gatto - Gatta."
        text = re.split(r"\s—|^—", text, maxsplit=1)[0]
        text = re.split(r"\s+[-–]\s+|\s+[-–](?=[" + U + r"])", text.strip().rstrip("."))[-1]
    sentence = re.split(r"\.(?:\s|$)|;|:|\s[-—–]\s", text, maxsplit=1)[0]
    sentence = re.sub(r"\s*\([^()]*\)", "", sentence)
    found = []
    pieces = []
    for piece in re.split(r"\s*,\s*", sentence):
        alternatives = re.split(r"\s+od?\s+", piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    for piece in pieces[:MAX_GLOSSES]:
        piece = re.sub(r"\s+(?:sm|sf|smf|va|vn|vr|ag|avv|s|v)\.?$", "", piece.strip(" ."))   # a label printed after it
        words = piece.split()
        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):
            break                            # "Nel modo ...", "Nella frase ...": prose
        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words):
            break                            # prose or an OCR blot: stop here
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]) and not found:
            break                            # equivalents are printed with a capital
        found.append(piece)
    return found, pos


def main() -> None:
    rows, seen = [], set()
    for head, text in entries():
        words, pos = glosses(text)
        headword = head.lower()
        for word in words:
            for piece in voted_tables.split_capitals(word):
                row = (headword, piece, "it", pos)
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
