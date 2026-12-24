#!/usr/bin/env python3
"""Ferrari 1835, *Vocabolario bolognese-italiano*
raw/b33521621_voted.txt  ->  ferrari-1835-bolognese.tsv

Claudio Ermanno Ferrari, Vocabolario bolognese-italiano colle voci francesi corrispondenti,
2nd edition, Bologna, 1835 (archive.org `b33521621`, Wellcome Library scan). The page images
(its _jp2.zip) are read again by Apple Vision and by Tesseract, column by column, and the two
readings voted line by line (north-italy-tools/, see SOURCES-north-italy.md); archive.org's
ABBYY text is the third witness. Variety: Bolognese. The printed entry:

    GRUPPIA. Greppia. Mangiatoia (Crèche. Mangeoire).
    GRUPPLUD, add. Nodoso, Noderoso, Noderuto, ... dicesi di legno, e simili.
    Piazzata, n. f. Piazzata, n. f. Voce dell'uso comune.       (small capitals after a capital)
    AT GRUNDAR. Esser sotto le grondaie.                        (a phrase: left out)

the headword in capitals (some in small capitals after a full-size capital), sometimes the part of
speech, the Italian equivalents in italics with a capital, the French ones in brackets, then a
definition. A phrase is set all in small capitals; when it runs over a line ("MNAR AL / CUL.
Culeggiare.") its last word looks like a headword.

Every headword the table takes was cut from its page image and read by eye, all at one scale so
that small capitals look small (readings/ferrari-1835-headwords.tsv, north-italy-tools/line_tiles.py;
each line takes the reading of its own tile, voted_tables.LineHeads): the OCR drops the accents of
capitals (QUSTÚ, PRÈISA, FURCÂ read as QUSTU, PREISA, FURCA), and a line whose word was set all in
small capitals (a phrase's end) was read as no headword and left out. A capital the OCR read as a
small letter ("AcUr", "AQuA") no longer loses its line.

Method (from the region's OCR template): a line opens an entry when it matches START below; the
lines after it are joined, hyphenated breaks mended. A part-of-speech label, technical labels and
notes in brackets (the French) are read off; an entry that is only a cross-reference ("V. ...") is
left out. The Italian equivalents are the comma-separated pieces before the first "." ";" ":" or
dash ("o" and "e" between single words part variants), each of one to three words, each starting
with a capital (the book capitalises every equivalent: "ata" of "Aggravato, ata" is not one), every
word Italian: a word of data/sources/frequency/it_50k.txt, data/words/it_words.json or Wiktionary's
Italian forms (voted_tables.italian), or one shaped like Italian that both OCR engines read
somewhere in the book (voted_tables.engine_words: "Egualtre", one engine's blot for Egualire, is
not). Before the entry is read (PREPARE) the stress marks the book puts inside Italian words are
taken out ("Bàvero", "Lièvito", "Melarâncio"; a final accent, città, stays), and the OCR's
misreadings of an initial A ("Æbbadare", "4batardir") are mended. The errata at the back ("Giunte
e correzioni") give a misprint, "(Corr.)", and the right text, most often a word of a definition
("AQUA, contradditoria (Corr.) Contradittoria", "FAIEINA ... (Corr.) Acciabattata"): such lines are
no entries and are left out; the additions marked "(Agg.)" are taken. An equivalent the OCR misread by a letter is put right when
archive.org's text of the book has the right word and not the wrong one (voted_tables.mend_italian:
"Odoralo" Odorato, "Gridarc" Gridare); "ecc." and the book's labels are no equivalents
(voted_tables.trim_piece); an equivalent of several words must open with a known Italian word and
hold no stray word of one or two letters (voted_tables.italian_phrase: "Sba gliarsi" is not one).
Headwords are put in lower case.

Sample (2026-12-23, 50 random rows, each read against a crop of its printed line): 46 of 50 right.
Two headwords carry an accent the print does not have (QUÍET, GÁRUFALÂ: a speck read as one), one
equivalent was the corrupt form of a "(Corr.)" pair of several words (since mended), and one row
comes from the book's table of animal cries (aquila = Trombettare). Earlier samples of the same
table: 43 of 50 before the equivalents were checked against the engines, 49 of 50 after. Since
the sample the errata are left out (about 100 rows, mostly junk: "anem = Sta'", "smustizzar = Su",
"fêrr = Ross"; about 25 right ones go with them) and 40 lines with a misread capital came in.

    python3 parse_ferrari-1835-bolognese.py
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
SCANS = ['b33521621']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "ferrari-1835-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = False
TARGET = HERE / "ferrari-1835-bolognese.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: the headword in capitals, a stop or comma, maybe the part of speech, the Italian with a capital
START = re.compile(r"^(?P<head>[" + U + r"][" + U + r"'’]*(?:[" + L + r"][" + U + r"'’]+)*[" + L + r"]?[" + U + r"'’]*)\s*[.,]\s*(?P<rest>.+)$")
# capitals; the OCR reads one now and then as a small letter ("AcUr", "AQuA"): the head is read by eye
REQUIRE_LABEL = False                   # a part of speech is printed only now and then
PREVIOUS_END = True                     # an entry does not follow a hyphenated line break
GLOSS_MODE = "first"                    # the Italian equivalents open the entry
MAX_GLOSSES = 6
ALTERNATIVE = re.compile(r"\s+(?:od?|e)\s+")


def head_form(head: str) -> str:
    return head.lower()                 # printed in capitals
PREVIOUS = re.compile(r"[^-—–\s]\s*$")   # the OCR loses many closing stops: any line not ending in a hyphen will do


CIRCUMFLEX = str.maketrans("âêîôûÂÊÎÔÛ", "aeiouAEIOU")
STRESS = dict(zip("àèéìíòóùú", "aeeiioouu"))


def PREPARE(text: str) -> str:
    """OCR repairs: an initial A of the Italian read as Æ or 4 ("Æbbadare", "4batardir"), a b read
    as 0 after it ("40bracciament", "A0baiare"); a bare "v." is the verb label; "ada." is add.; the
    circumflex the book puts on the stressed vowel of an Italian word ("Melarâncio", "Arâncio") and
    the grave or acute inside one ("Bàvero", "Lièvito") are left out, as Italian spelling has none
    (a final accent, città, stays); of "Acquarello (Corr.) Acquerello" only the right form is kept (of a corrupt form of several words
    that opens the entry, all of it)."""
    text = re.sub(r"(?<![\w])[Æ4](?=[a-z0])", "A", text)
    text = re.sub(r"(?<=\bA)0", "b", text)
    text = re.sub(r"^v\.\s*(?=[A-Z(])", "v. a. ", text)
    text = re.sub(r"^ad[ad]\.", "add.", text)                     # "ada." for add.
    text = re.sub(r"^[^()]{0,80}?\(\s*Corr\.\s*\)\s*", "", text)        # "Calterittura ... dai cerusici (Corr.) Calteritura ...": all of it
    text = re.sub(r"[^\s,.;:()]+\s*\(\s*Corr\.\s*\)\s*", "", text)     # "Acquarello (Corr.) Acquerello": the corrupt form out
    text = re.sub(r"[àèéìíòóùú](?=[a-zà-ÿ])", lambda m: STRESS[m.group()], text)   # "Bàvero", "Lièvito": stress marks
    return text.translate(CIRCUMFLEX)                                # the stress marks of the Italian ("Melarâncio")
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
    like Italian that both OCR engines read somewhere in the book ("Egualtre", one engine's blot
    for Egualire, is not)."""
    plain = word.lower().replace("’", "'")
    if plain in ITALIAN or plain.replace("j", "i") in ITALIAN or voted_tables.italian(plain):
        return True
    return plain in voted_tables.engine_words(HERE / "raw", SCANS) and _shape_italian(word)


def glosses(text: str) -> tuple[list[str], str]:
    pos = ""
    if re.search(r"\(\s*Corr(?:\.|eggi)", text):
        return [], pos      # the errata ("Giunte e correzioni"): the misprint, "(Corr.)", the right text, most often
                            # a word of the definition ("AQUA, contradditoria (Corr.) Contradittoria"): no entry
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
        words = [voted_tables.mend_italian(word, HERE / "raw", SCANS) or word for word in piece.split()]   # "Odoralo": Odorato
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
            if not word[:1].isupper():
                continue     # the book capitalises every equivalent: "ata" (of "Aggravato, ata"), "vale Guasto" are not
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
