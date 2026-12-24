#!/usr/bin/env python3
"""Ferri 1889, *Vocabolario ferrarese-italiano*
raw/vocabolarioferr00ferrgoog_voted.txt + readings/ferri-1889-headwords.tsv  ->  ferri-1889-ferrarese.tsv

Luigi Ferri, Vocabolario ferrarese-italiano, Ferrara, Premiata tipografia sociale, 1889
(archive.org `vocabolarioferr00ferrgoog`, Google scan of the Michigan copy, 518 leaves).
Variety: Ferrarese. The printed entry puts the Italian last:

    Gàta - sf - la femmina del gatto - Gatta.
    — Sachegià - pp - Saccheggiato.                 (a sub-entry: not taken)
    « Scheletràme - sm - quantità di scheletri.      (an Italian word explained: not taken)

the headword in roman type with a capital and its accents, a raised hyphen, the part of speech, a
definition where one is needed, a hyphen, the Italian equivalents, each stressed where Ferri
thought it useful ("Saccheggiàre", "Gallôria"). The page images are read again by Apple Vision and
by Tesseract, column by column, and the two readings voted line by line (north-italy-tools/, see
SOURCES-north-italy.md); archive.org's ABBYY text is the third witness. The headword of every
entry line the table takes was cut from its page image and read by eye
(readings/ferri-1889-headwords.tsv, north-italy-tools/line_tiles.py; each line takes the reading
of its own tile, voted_tables.LineHeads).

What the OCR does to this print, and what is done about it: the raised hyphen is read as a bullet
("Sulenità - sf • Solennità"), and is a hyphen again; the column rule is read as "|", and what
follows it on the line (the next column) is dropped; the long dash of a sub-entry is read as a
short one at the start of its line, and becomes the long dash again when the line before closes
a sentence (a hyphen after an unfinished line is the one before a wrapped Italian: "... in un
luogo / - Posàre."). A sub-entry ends the entry. A line that is the next entry run in (the OCR
lost its line break or its dash: "... nomignolo, Scuvà - agg - ... - Scodàto") ends it too. An
entry printed with a second form ("Infàmia o infamìtà - sf - Infàmia") takes the first form as
its headword. An entry that gives the Italian of a phrase ("Marzzìn - Si usa nella frase «
Savèr da marzzin - Saper di fracido") is left out.

Method (from the region's OCR template): a line opens an entry when it matches START below and
the line before closes a sentence; the lines after it are joined, hyphenated breaks mended. The
part-of-speech label is read off, then technical labels and notes in brackets; an entry that is
only a cross-reference ("Vedi ...") is left out. The Italian equivalents are the comma-separated
pieces of the last dash-separated segment, as long as each piece is one to three words, the first
starting with a capital, and every word Italian: a word of the word lists (voted_tables.italian),
or one shaped like Italian that both OCR engines read somewhere in the book
(voted_tables.engine_words); stress marks inside an Italian word come off (grave, acute and
Ferri's circumflex: "Gallôria" Galloria, voted_tables.unstress); a word misread by one letter is
put right when archive.org's text has the right word (voted_tables.mend_italian); labels and
"ecc." are no equivalents (voted_tables.trim_piece). The first piece that fails ends the list.
Headwords are put in lower case.

Sample (2026-12-23, two draws of 50 random rows, each read against a crop of its printed line):
44 of 50 and 43 of 50 right. The faults: a headword whose accent the reader missed (Narànzz,
Congìura, since mended; Stàrgiara, a speck or an accent), and an entry whose next entry ran in
unseen (its line break and dash both lost: "Còta", "Rudàda"), so that the next entry's Italian
was taken. The old table, from archive.org's OCR, was about 39 of 50, with 6,595 rows.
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
SCANS = ['vocabolarioferr00ferrgoog']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "ferri-1889-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = True
TARGET = HERE / "ferri-1889-ferrarese.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: the headword with a capital, a dash, the part of speech, a definition, a dash,
# the Italian equivalent last
START = re.compile(r"^(?P<head>[" + U + r"][" + L + r"'’]*)(?:\s+[oe]\s+[" + L + r"'’]+)?\s*\S?[-—–]\s*(?P<rest>.+)$")
#   "Infàmia o infamìtà - sf - Infàmia", "Dantadùra e dentadùra - sf": the first form is the headword
REQUIRE_LABEL = False
PREVIOUS_END = True                     # an entry follows a line that closes a sentence
GLOSS_MODE = "last"                     # the Italian equivalent closes the entry


def head_form(head: str) -> str:
    return head[0].lower() + head[1:]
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
    """(scan, line number in its voted text, line) for each line of text."""
    for scan, source in zip(SCANS, globals().get("SOURCES", [SOURCE])):
        previous = "."
        for number, raw in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = nfc(raw).replace("\u00ad", "").strip()
            line = re.sub(r"\s+", " ", line)
            line = line.lstrip("| ").split("|")[0].rstrip()     # a column rule; the next column run in after it
            line = re.sub(r"(?<=\S)\s*[•·]\s+", " - ", line)    # the raised hyphen, read as a bullet: "Sulenità - sf • Solennità"
            line = re.sub(r"\s*[•·]$", "", line)                 # a speck after the stop: "frinzèllo. •"
            if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
                continue             # blank, running head, page number
            if re.match(r"[-–—«]", line) and re.search(r"[.!?»)]\s*$", previous):
                line = "— " + line.lstrip("-–— ")    # a sub-entry ("— Sachegià - pp - ...") or a phrase (« ...): the vote reads "—" as "-"
            previous = line
            yield scan, number, line


def entries():
    """(headword as printed, text after it) for each line that opens an entry."""
    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=CAPITALIZED)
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


_shape_italian = italian


def italian(word: str) -> bool:
    """A word of the word lists (voted_tables.italian adds Wiktionary's Italian forms), or one shaped
    like Italian that both OCR engines read somewhere in the book (a blot one engine made up is not)."""
    plain = word.lower().replace("’", "'")
    if plain in ITALIAN or plain.replace("j", "i") in ITALIAN or voted_tables.italian(plain):
        return True
    return plain in voted_tables.engine_words(HERE / "raw", SCANS) and _shape_italian(word)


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
    text = re.sub(r"^[-–]\s+", "", text)      # "sm - Sdrucciolòne": the dash after the label
    text = re.sub(r"[âêîôû](?=[a-zà-ÿ])", lambda m: "aeiou"["âêîôû".index(m.group())], text)   # "Gallôria", "Lôtto": Ferri marks a close vowel in the Italian too
    if re.match(r"[Vv]\.\s+[" + U + r"][" + L + r"]+(?:are|ere|ire|arsi|ersi|irsi)\b", text):
        pos, text = pos or "verb", text[2:].lstrip()      # "V." printed for verbo
    if re.match(r"[Vv]\.\s+[" + U + r"]", text) or re.match(r"[Vv]edi\b", text):
        return [], pos                       # a cross-reference
    if re.match(r"(?:Si usa|Usato|Usasi|Usata|Dicesi|Voce)\b", text):
        return [], pos                       # "Marzzìn - Si usa nella frase « Savèr da marzzin - Saper di fracido": a phrase's Italian
    if GLOSS_MODE == "last":               # the Italian closes the entry: "Gàta - la femmina del gatto - Gatta."
        text = re.split(r"\s—|^—", text, maxsplit=1)[0]
        text = re.split(r"\s(?=[" + U + r"][" + L + r"'’]+\s*[-–]\s*(?:sm|sf|smf|va|vn|vr|wn|un|agg|avv|pp|PP|acc|dim|int)\b)", text, maxsplit=1)[0]
        #   the next entry run in (its line not seen as one): "Soprannòme, nomignolo, Scuvà - agg - ... - Scodàto"
        text = re.split(r"\s+[-–]\s+|\s+[-–](?=[" + U + r"])", text.strip().rstrip("."))[-1]
    sentence = re.split(r"\.(?:\s|$)|;|:|\s[-—–]\s", text, maxsplit=1)[0]
    sentence = re.sub(r"\s*\([^()]*\)", "", sentence)
    found = []
    pieces = []
    for piece in re.split(r"\s*,\s*", sentence):
        alternatives = re.split(r"\s+od?\s+", piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    for piece in pieces[:MAX_GLOSSES]:
        piece = re.sub(r"\s+(?:sm|sf|smf|va|vn|vr|ag|avv|s|v|n|m|f)\.?$", "", piece.strip(" ."))   # a label printed after it
        words = [voted_tables.mend_italian(word, HERE / "raw", SCANS) or word for word in voted_tables.unstress(piece).split()]   # "Odoralo": Odorato; "Ronzìo": Ronzio
        piece = voted_tables.trim_piece(" ".join(words))    # "Palettata ecc.": Palettata; "Art." is no equivalent
        words = piece.split()
        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):
            break                            # "Nel modo ...", "Nella frase ...": prose
        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words) \
                or (len(words) > 1 and not voted_tables.italian_phrase(words)):
            break                            # prose or an OCR blot: stop here
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]) and not found:
            break                            # equivalents are printed with a capital
        found.append(piece)
    return found, pos


def main() -> None:
    rows, seen = [], set()
    for head, text in entries():
        words, pos = glosses(text)
        headword = head_form(head)
        for word in words:
            row = (headword, word, "it", pos)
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
