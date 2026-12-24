#!/usr/bin/env python3
"""Casaccia 1876, *Dizionario genovese-italiano*
raw/dizionariogenove00casauoft_voted.txt  ->  casaccia-1876-genovese.tsv

Giovanni Casaccia, Dizionario genovese-italiano, 2nd edition, Genova, Schenone, 1876
(archive.org `dizionariogenove00casauoft`, University of Toronto scan, 890 leaves). Variety:
Genoese. The printed entry:

    Ciarlon s. m. Ciarlone, Chiacchierone, Cicalone: ...
    Sollevaziōn s. f. Sollevazione, Tumulto, Sedizione: Rumore e Fracasso di popolo ...
    § Ommo d'importansa; Uomo d'importanza ...                  (a phrase: left out)

the headword in heavy bold with a capital and the book's marks (â ê î ô û, ë ä ö, ō, æ, ç), the
part of speech, the Italian equivalents each with a capital, a colon and a definition, then
phrases opened by "§". The page images are read again by Apple Vision and by Tesseract, column by
column, and the two readings voted line by line (north-italy-tools/, see SOURCES-north-italy.md);
archive.org's ABBYY text is the third witness. The headword of every entry
line the table takes was cut from its page image and read by eye
(readings/casaccia-1876-headwords.tsv, north-italy-tools/line_tiles.py; each line takes the
reading of its own tile, voted_tables.LineHeads): the OCR loses the marks and reads æ as "ae"
or worse ("faeo" for Ræo), and a bold initial C as "o". With every head read, the old repair of
that last misreading is off (HEAD_REPAIR).

Method (from the region's OCR template): a line opens an entry when it matches START below and a
part-of-speech label follows; the lines after it are joined, hyphenated breaks mended.
Misreadings of the label ("s. ra.", "s, f.") are mended before it is read (see PREPARE), and a
past participle ("p. pass.") counts as an adjective. Technical labels ("T. bot.") and notes in
brackets are read off; an entry that is only a cross-reference ("V. ...") is left out. The Italian
equivalents are the comma-separated pieces before the first "." ";" ":" or dash ("o" and "e"
between single words part variants), as long as each piece is one to three words, every word
Italian (voted_tables.italian, or shaped like Italian and read by both engines somewhere in the
book), and each starts with a capital, as the book prints them; the first piece that fails ends
the list. Phrase entries are not taken. The headword's first letter is put in lower case.

Sample (2026-12-23, 50 random rows, each read against a crop of its printed line): 49 of 50 right.
The fault: "negretto = Nerello", the OCR's tt read as ll in "Neretto" (both are words, so nothing
catches it). The old table, from archive.org's OCR, was about 34 of 50, with 9,490 rows.

    python3 parse_casaccia-1876-genovese.py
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
SCANS = ['dizionariogenove00casauoft']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "casaccia-1876-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = True
TARGET = HERE / "casaccia-1876-genovese.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: the headword with a capital, the part of speech, the Italian with a capital
START = re.compile(r"^(?P<head>[" + U + r"][" + L + r"'’]+)\s*[.,]?\s+(?P<rest>.+)$")
REQUIRE_LABEL = True                    # an entry names its part of speech
PREVIOUS_END = False                    # the OCR often drops the stop that closes the entry before
GLOSS_MODE = "first"                    # the Italian equivalents open the entry, ":" opens the definition
MAX_GLOSSES = 6
ALTERNATIVE = re.compile(r"\s+(?:od?|e)\s+")                # "Starnuto e Sternuto"


def head_form(head: str) -> str:
    return head[0].lower() + head[1:]


def HEAD_REPAIR(head: str, found: list[str]) -> str:
    """Off: every headword is read by eye now. (The OCR read a bold initial C as O, "oascio" for
    Cascio, and this put it right when the first Italian equivalent started with C; on read heads
    it could only turn a true o into c.)"""
    return head


def PREPARE(text: str) -> str:
    """OCR repairs of the label: "s. ra.", "s. ni.", "s, m." for s. m., "s, f." for s. f.; "p. pass." (a past
    participle) is read as add."""
    text = re.sub(r"^s\s*[.,]\s*(?:ra|ni|rn|in|m)\s*[.,]", "s. m.", text)
    text = re.sub(r"^s\s*,\s*f\s*\.", "s. f.", text)
    text = re.sub(r"^p\.\s*pass\.", "add.", text)
    return text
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
PREVIOUS = globals().get("PREVIOUS") or re.compile(r"[.!?)\]]\s*$")               # how the line before an entry ends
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
        if match and (not PREVIOUS_END or PREVIOUS.search(previous)) and good_head(match.group("head")) \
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
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]):   # every equivalent has a capital: "Via, strade" is a blot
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
