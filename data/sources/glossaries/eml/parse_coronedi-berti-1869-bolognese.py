#!/usr/bin/env python3
"""Coronedi Berti 1869-1874, *Vocabolario bolognese italiano*
raw/vocabolariobolo0{0,1}bertgoog_voted.txt  ->  coronedi-berti-1869-bolognese.tsv

Carolina Coronedi Berti, Vocabolario bolognese italiano, Bologna, Monti, 1869-1874, 2 vols
(archive.org `vocabolariobolo00bertgoog`, vol. 1, and `vocabolariobolo01bertgoog`, vol. 2;
Google scans). Variety: Bolognese. The printed entry:

    * Carpir, v. a. Carpire. Pigliar con violenza e improvvisamente. Chiappare, Acchiappare.
    * Carpon — Carponi, Carpone, mod. avverb.
    Andar carpón — Andar carpone, Camminare ...                     (a phrase: left out)
    Squez — Schizzetto, Archibugietto.                              (an italic sub-entry: taken)

the headword in heavy bold with a capital and its accents (an asterisk before many), a comma and
the part of speech or a dash, the Italian equivalents with a capital, then a definition and more
synonyms; single words in italics open sub-entries (reflexives, Infervurars; second senses). The
page images are read again by Apple Vision and by Tesseract, column by column, and the two readings
voted line by line (north-italy-tools/, see SOURCES-north-italy.md); archive.org's ABBYY text is
the third witness. Vision, given the whole page, had left out blocks of lines on most pages of
this book, so the short pages were read again a column at a time (vision_columns.py). The headword
of every entry line the table takes was cut from its page image and read by eye
(readings/coronedi-berti-1869-headwords.tsv, north-italy-tools/line_tiles.py; each line takes the
reading of its own tile, voted_tables.LineHeads): the OCR drops the accents (ô ê è à) and reads
initial C as G. With every headword read, the old repair of that misreading (Garpon: carpon) is
off: it turned gardlein, grôsta into cardlein, crôsta.

Method (from the region's OCR template): a line opens an entry when it matches START below and
the line before closes a sentence; the lines after it are joined, hyphenated breaks mended. The
part-of-speech label is read off, then technical labels and notes in brackets; an entry that is
only a cross-reference ("V. ...") is left out. The Italian equivalents are the comma-separated
pieces before the first "." ";" ":" or dash, as long as each piece is one to three words, the
first starting with a capital, and every word Italian: a word of the word lists
(voted_tables.italian), or one shaped like Italian that both OCR engines read somewhere in the book
(voted_tables.engine_words); stress marks inside an Italian word come off (voted_tables.unstress);
a word misread by one letter is put right when archive.org's text has the right word
(voted_tables.mend_italian). Where the OCR lost the comma between two equivalents, a capital after
a capitalised word opens the next one ("Airone Aghirone", "Anitra e Anatra"; not "Ave Maria",
"Falsa Acacia", "Abbaglio per Sbaglio": unfuse below). The first piece that fails ends the list.
Headwords are put in lower case.

Sample (2026-12-23, 50 random rows, each read against a crop of its printed line): 48 of 50 right.
The faults: "urdinaziôn = Ordinazione Ordinare", two equivalents run together where a blot took
the stop (since split, with the 55 like it), and "perdina = Perdinci", one of four Bolognese
headwords printed in a row ("Perdina, Perdinto, Perdinci, Perdinadora. Esclamazioni ..."). Some
equivalents are printed in lower case ("Appianare, spianare"), so lower case does not end the list;
a phrase broken over a line can leave its second word as an equivalent ("squez = asinino", from
"Cocomero / asinino"). The old table, from archive.org's OCR, was about 33 of 50, with 13,117 rows.

    python3 parse_coronedi-berti-1869-bolognese.py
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
SCANS = ['vocabolariobolo00bertgoog', 'vocabolariobolo01bertgoog']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "coronedi-berti-1869-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = True
TARGET = HERE / "coronedi-berti-1869-bolognese.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: often an asterisk, the headword with a capital, a comma and the part of
# speech or a dash, the Italian with a capital
START = re.compile(r"^(?:[*♦•]\s*)?(?P<head>[" + U + r"][" + L + r"'’]+)\s*(?:,|—|--?)\s*(?P<rest>.+)$")
REQUIRE_LABEL = False                   # entries with a dash name no part of speech
PREVIOUS_END = True                     # an entry follows a line that closes a sentence
GLOSS_MODE = "first"                    # the Italian equivalents open the entry
MAX_GLOSSES = 6


def head_form(head: str) -> str:
    return head[0].lower() + head[1:]


def HEAD_REPAIR(head: str, found: list[str]) -> str:
    """Every headword is read by eye, so the initial C the OCR read as G needs no repair (see above)."""
    return head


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
SENTENCE = globals().get("SENTENCE") or re.compile(r"\.(?:\s|$)|;|:|\s[-—–]\s")   # what closes the equivalents
ALTERNATIVE = globals().get("ALTERNATIVE") or re.compile(r"\s+od?\s+")              # "Bava o Bavella"
PIECE = globals().get("PIECE") or re.compile(r"\s*,\s*")                            # what parts two equivalents
PREPARE = globals().get("PREPARE") or (lambda text: text)                          # OCR repairs of the entry text
HEAD_REPAIR = globals().get("HEAD_REPAIR") or (lambda head, found: head)           # OCR repairs of the headword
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
        for number, raw in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = nfc(raw).replace("\u00ad", "").strip()
            line = re.sub(r"\s+", " ", line)
            if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
                continue             # blank, running head, page number
            yield scan, number, line


def entries():
    """(headword as printed, text after it) for each line that opens an entry."""
    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=CAPITALIZED)
    head, body, previous = None, "", "."
    for scan, number, line in lines():
        match = START.match(line)
        if match and (not PREVIOUS_END or re.search(r"[.!?)\]]\s*$", previous)) and good_head(match.group("head")) \
                and (not REQUIRE_LABEL or LABEL.match(PREPARE(match.group("rest")))) and match.group("head").lower() not in NOT_HEADS:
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


JOINERS = {"far", "fare", "piccolo", "piccola", "ave", "san", "santa", "santo", "falsa", "falso", "giovanni",
           "buon", "buona", "quinta", "spigo"}


def unfuse(piece: str) -> list[str]:
    """Every equivalent is printed with a capital, so a capital inside a piece opens the next one where
    the comma or stop between them was lost to the OCR ("Airone Aghirone", "Dimostrazione Il dimostrare",
    "Anitra e Anatra"), but not after a small word ("Abbaglio per Sbaglio", "Bruttare con Macchie");
    "Ave Maria", "Falsa Acacia", "Far Ombra", "Piccolo Baffo" are kept whole."""
    out, current = [], []
    for word in piece.split():
        if len(current) > 1 and current[-1] in ("e", "ed") and re.match(r"[" + U + r"]", current[-2]) \
                and re.match(r"[" + U + r"]", word):
            out.append(" ".join(current[:-1]))      # "Anitra e Anatra"
            current = []
        elif current and re.match(r"[" + U + r"]", word) and re.match(r"[" + U + r"]", current[-1]) \
                and current[-1].lower() not in JOINERS:
            out.append(" ".join(current))           # "Airone Aghirone"; not "Abbaglio per Sbaglio"
            current = []
        current.append(word)
    return out + [" ".join(current)] if current else out


def glosses(text: str) -> tuple[list[str], str]:
    pos = ""
    text = PREPARE(text)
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
    sentence = SENTENCE.split(text, maxsplit=1)[0]
    sentence = re.sub(r"\s*\([^()]*\)", "", sentence)
    found = []
    pieces = []
    for piece in PIECE.split(sentence):
        alternatives = ALTERNATIVE.split(piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    pieces = [part for piece in pieces for part in unfuse(piece)]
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
        headword = HEAD_REPAIR(head_form(head), words)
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
