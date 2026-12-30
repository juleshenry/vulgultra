#!/usr/bin/env python3
"""Morri 1840, *Vocabolario romagnolo-italiano*
raw/vocabolarioromag00morruoft_voted.txt + readings/morri-1840-headwords.tsv  ->  morri-1840-romagnolo.tsv

Antonio Morri, Vocabolario romagnolo-italiano, Faenza, Pietro Conti all'Apollo, 1840 (archive.org
`vocabolarioromag00morruoft`, Toronto scan, 910 leaves). Variety: Romagnol of Faenza. The printed entry:

    ANDÈ, s. m. Andare, Andatura, Andamento, Modo di camminare.
    ANDÈDA, s. f. Andata, Andatura, Andare.
    ANDESSAN, Pigliar l' ambio, Andare, Farsi con Dio, ...         (a word of the family, small capitals)
    LASSÈS ANDÊ, Aggravarsi su checchessia.                         (a phrase: not taken)

the headword in capitals (the words of its family in small capitals) with the accents that carry
Romagnol spelling (è é ê ë, ò ó ô ö, à â, ì î, ù û), a comma, the part of speech, then the Italian
equivalents in italics, each with a capital, then prose. archive.org's OCR (ABBYY, raw/*_djvu.txt)
has no accent at all, so it serves only as the vote's third witness.

The text: the page images (the item's _jp2.zip, as grayscale JPEG in raw/*_pages/) read again by
Apple Vision and by Tesseract (ita) column by column, the two readings voted line by line
(../north-italy-tools: vision_ocr.swift, vision_columns.py, ocr_columns.py; vote_ocr.py through
vote_morri-1840-romagnolo.py, which compares the witness without accents). Lines start after
Tesseract's column rule or a speck taken off (LEAD), a lost comma before the label put back.
The headwords: the headword of every entry line that gives a row was cut from the page image and read
by eye, letter for letter with every mark (north-italy-tools/line_tiles.py: all 14,858 cuts, read
December 2026), and each line takes the reading of its own cut (voted_tables.LineHeads); a cut read "?"
(no headword), or read as several words (a phrase the OCR ran together), drops its line. 1,030 cuts
were read again by a second reader who did not see the first reading: every cut a first reader named
as unsure, and every cut of nine sheets (where the two readers agreed on 393 of 405). A cut the two
read differently was read a third time and takes the reading two readers share (173 cuts; 104
headwords changed from the first reading); 7 cuts kept three different readings (the doubtful table).
Every reading of the cuts read more than once: readings/morri-1840-headwords.votes.tsv.

Tables:
- morri-1840-romagnolo.tsv: rows whose headword was read by eye.
- morri-1840-romagnolo.doubtful.tsv: rows whose headword was read by eye but a mark on it was left
  unsettled (the reading ends in "?", "ANDÊ?"); the headword as the first reader read it, without the "?".
Rows whose headword was not read by eye go nowhere (there are none now): where Vision and Tesseract
read a headword alike (vote kind "agreed") they still had it as printed only 71% of the time (5,068
of 7,183 lines; the accents lost or misread), so the vote is no ground for a .scan.tsv table.

Method (the region's OCR template, converted by north-italy-tools/convert_parser.py): a line opens an
entry when it is one word in capitals and a comma or stop, after a line that does not end in a hyphen.
The part-of-speech label is read off (s. m., s. f., v. a., v. n., add., avv., ...), then technical labels
and notes in brackets; a cross-reference ("V. Ajut.") gives nothing. The Italian equivalents are the
comma-separated pieces of the first sentence, each one to three words that look Italian and begin
with a capital; the first piece that fails ends the list. Rows: headword in lower case, equivalent,
gloss_lang it, pos.

Checked against the print (north-italy-tools/sample_lines.py, 29 December 2026): 50 rows drawn at
random (seed 41) and read against their printed lines, every headword and equivalent right, though
on one (sughê) the mark is too worn to tell ê from é for sure (two readers of three read ê). Where
headwords were read twice, readers differed on about one cut in thirty, nearly always grave against
worn circumflex (è/ê, ò/ô): the headwords read once carry that much doubt on their marks.

    python3 vote_morri-1840-romagnolo.py && python3 parse_morri-1840-romagnolo.py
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
SCAN = "vocabolarioromag00morruoft"
SCANS = ['vocabolarioromag00morruoft']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "morri-1840-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = False
TARGET = HERE / "morri-1840-romagnolo.tsv"
DOUBTFUL = HERE / "morri-1840-romagnolo.doubtful.tsv"       # read by eye, a mark left unsettled ("ANDÊ?")

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: one word in capitals (main headwords) or in small capitals after a capital (the
# words of an entry's family, "ANDESSAN", "ANDGHÈS"), which the OCR reads as capitals, now and then one
# letter small ("LASSÈs"); a comma (a stop now and then); then the label, the Italian with a capital
START = re.compile(r"^(?P<head>[" + U + r"][" + U + r"'’]*(?:[" + L + r"][" + U + r"'’]+)*[" + L + r"]?[" + U + r"'’]*)\s*[.,]\s*(?P<rest>.+)$")
LEAD = re.compile(r"^[|\\/'‘’\"“”«»•*·_\-—–:;,.()\[\]{}!¡]+\s*(?=[" + U + r"])")   # Tesseract's column rule, specks
NO_COMMA = re.compile(r"^([" + U + r"][" + U + r"'’s]+) (?=(?:s\.|v\.|add\.|avv\.)\s)")
PREVIOUS_END = True                    # an entry does not follow a hyphenated line break
PREVIOUS = re.compile(r"[^-—–¬\s]\s*$")   # the OCR loses many closing stops: any line not ending in a hyphen will do
# a phrase in small capitals run over two lines ("FIOM PJIN / SVAGLIENT, Fiume grosso", "FRUTT / MAGAGNÊ,"):
# a line after one that ends in a word in capitals goes on with that phrase; its first word is no headword
# (a word of two capitals or more, the last a capital: the OCR reads small capitals "CôsA", "FrRMAI"; or one of the one-letter words of the phrases: D, A, E, È, O, J, L', S', T', Z';
# a lone I, N, P ... is the column rule or a speck). A line whose word is followed by a part of speech is an entry all the same.
PHRASE_GOES_ON = re.compile(r"(?:^|\s)(?:[" + U + L + r"'’]*[" + U + r"][" + U + L + r"'’]*[" + U + r"]['’]?|[DAEÈOJ]['’]?|[LSTZ]['’])\s*$")
REQUIRE_LABEL = False                   # the family words ("ANDESSAN, Pigliar l' ambio") carry no label
MAX_GLOSSES = 8
CAPITAL_GLOSS = True                    # every Italian equivalent is printed with a capital


def head_form(head: str) -> str:
    return head.lower()                 # printed in capitals


# Morri's labels: s. m., s. f., s. m. plur., v. a., v. n., v. n. pass., add., add. e sust., avv., part.,
# prep., cong., pron., inter. (the OCR's readings of them: "aw." for avv., "s. in." for s. m.)
LABEL = re.compile(
    r"^(?:(?P<noun>[s8S5]\.\s*(?:[mf]|in|ni|rn|ra|ro|tn|iu|ui)\.(?:\s*(?:e\s*)?[mf]\.)?(?:\s*plur\.)?|s\.\s*(?=[" + U + r"])|sust\.|sost\.)"
    r"|(?P<verb>[vVyr]\.\s*(?:a|n|u|r|att|neut|rifl|intr|tr)\.(?:\s*(?:e\s*)?(?:a|n|r|p|pass|rifl)\.)*|[vV]\.\s*(?=[" + U + r"][" + L + r"]+(?:are|ere|ire|arsi|ersi|irsi)\b))"
    r"|(?P<adj>add\.|agg\.|ad\.|adj\.|part\.)"
    r"|(?P<adv>avv\.|aw\.|av\.)"
    r"|(?P<prep>prep\.)|(?P<conj>cong\.|cog\.)|(?P<interj>interj?\.|interiez\.|esclam\.)|(?P<pron>pron\.)"
    r"|(?P<other>m\.|f\.|pl\.|plur\.|pass\.|sing\.|e\b|ed\b))\s*")
NOT_HEADS = {"fig", "vedi", "dimin", "accr", "met", "prov", "lat", "fr", "ital", "detto", "dicesi", "anche",
             "come", "per", "dal", "del", "della", "lo", "la", "il", "le", "gli", "un", "una", "si", "pl", "sing"}
NOT_GLOSSES = {"nel", "nella", "nello", "nei", "nelle", "voce", "voci", "detto", "dicesi", "si", "lo", "la", "il", "per",
               "dal", "del", "della", "di", "da", "in", "con", "come", "che", "e", "ed", "o", "od", "ma", "anche", "vedi",
               "dim", "pi", "più", "accr", "pegg", "fig", "lat", "fr", "part", "add", "agg", "avv", "sost",
               "cioè", "cioe", "ciò", "vale", "ossia", "ovvero", "propriamente", "detta", "dicono", "termine", "specie",
               "sorta", "modo", "maniera", "chi", "quel", "quello", "quella", "colui", "colei", "uno", "una", "un"}
LEADING_NOTE = re.compile(r"^(?:T\.\s*(?:d\S{0,4}\s+)?\S+?\.\s*|Fig\.\s*|fig\.\s*|met\.\s*|Met\.\s*|scherz\.\s*|Scherz\.\s*|Dimin\.\s*|Accr\.\s*|\([^()]*\)\s*)")
VOWEL_END = re.compile(r"[aeiouàèéìòóù]['’]?$")
UNITALIAN = re.compile(r"[kwxy]|[^aeiouàèéìòóù'’]{4,}|(?<![cgs])h|^h(?![aoi]$)|j(?![aeiouàèéìòóù])|tl|dl|fb|bc|cb|ìi|iì|ii.")
LATIN = re.compile(r"(?!x)x")
SENTENCE = re.compile(r"\.(?:\s|$)|;|:|\s[-—–]\s")     # what closes the equivalents
ALTERNATIVE = re.compile(r"\s+od?\s+")                 # "Bava o Bavella"
PIECE = re.compile(r"\s*,\s*")                         # what parts two equivalents
FREQUENCY = HERE.parents[1] / "frequency" / "it_50k.txt"
WORDS = HERE.parents[2] / "words" / "it_words.json"
ITALIAN = {line.split()[0].lower() for line in FREQUENCY.read_text(encoding="utf-8").splitlines() if line.strip()}
ITALIAN |= {key.lower() for key in json.loads(WORDS.read_text(encoding="utf-8"))["entries"]}
GLOSS_WORD = re.compile(r"[" + U + L + r"]?[" + L + r"]+(?:['’][" + L + r"]+)?['’]?")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def PREPARE(text: str) -> str:
    """The second form of a headword printed after it ("ACAMPE, ACAMPES, v. n.", "APELE, o APELES,")
    taken off (only the first is cut from the page and read); the stress marks the book puts inside
    an Italian word taken out (a final accent, città, stays)."""
    for _ in range(2):
        text = re.sub(r"^(?:od?\s+)?[" + U + r"][" + U + r"'’]+\s*,\s*", "", text)
    return text


def lines():
    """(scan, line number in its voted text, line) for each line of text."""
    for scan, source in zip(SCANS, globals().get("SOURCES", [SOURCE])):
        for number, raw in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = nfc(raw).replace("\u00ad", "").strip()
            line = re.sub(r"\s+", " ", line)
            line = LEAD.sub("", line)                       # "| ABUMINAZION, s. f.": the rule or a speck before it
            line = NO_COMMA.sub(r"\1, ", line)              # "ACQUIRENT s. m.": the comma lost
            if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
                continue             # blank, running head, page number
            yield scan, number, line


class Head(str):
    """A headword and how it was settled: `read` by eye (readings/morri-1840-headwords.tsv) or not;
    `kind`, how the vote settled the line's first word (vote_ocr.py: agreed, vision, tesseract, unsure...)."""
    read = False
    kind = ""

    @classmethod
    def of(cls, word, read, kind):
        if word is None:
            return None
        head = cls(word)
        head.read, head.kind = read, kind
        return head


def vote_kinds() -> dict[tuple[str, int], str]:
    """(scan, line of the voted text) -> how the vote settled its first word (SCAN_lines.tsv)."""
    found = {}
    for scan in SCANS:
        path = HERE / "raw" / f"{scan}_lines.tsv"
        if path.is_file():
            with path.open(encoding="utf-8") as stream:
                for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                    found[(scan, int(row["line"]))] = row["kind"]
    return found


def entries():
    """(headword as printed, text after it) for each line that opens an entry."""
    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=CAPITALIZED)
    kinds = vote_kinds()
    head, body, previous = None, "", "."
    for scan, number, line in lines():
        match = START.match(line)
        if match and (not PREVIOUS_END or PREVIOUS.search(previous)) and not (PHRASE_GOES_ON.search(previous) and not labelled(match.group("rest"))) and good_head(match.group("head")) \
                and (not REQUIRE_LABEL or LABEL.match(PREPARE(match.group("rest")))) and match.group("head").lower() not in NOT_HEADS:
            if head:
                yield head, body
            head, body = Head.of(heads(number, head_form(match.group("head")), scan),
                                 (scan, number) in getattr(heads, "by_line", {}), kinds.get((scan, number), "")), match.group("rest")
        elif head:
            if body.endswith("-") and re.match(r"[" + L + r"]", line):
                body = body[:-1] + line
            else:
                body = body + " " + line
        previous = line
    if head:
        yield head, body


def labelled(rest: str) -> bool:
    """The text after a headword opens with a part of speech (s. m., v. a., add. ...)."""
    match = LABEL.match(PREPARE(rest))
    return bool(match) and any(value for name, value in match.groupdict().items() if name != "other")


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
    text = re.sub(r"\s*[|\]]\s*", ", ", text)                                       # "|" parts senses
    for _ in range(4):
        match = LABEL.match(text)
        if not match:
            break
        pos = pos or next((name for name, value in match.groupdict().items() if value and name != "other"), "")
        text = text[match.end():]
    for _ in range(3):
        text = LEADING_NOTE.sub("", text, count=1)
    text = re.sub(r"^[=.,;\s]+", "", text)     # the stop after a note
    if re.match(r"[VvY]\.\s+[" + U + r"]", text) or re.match(r"[Vv]edi\b", text):
        return [], pos                       # a cross-reference ("AID, AIDA, V. Ajut.")
    sentence = SENTENCE.split(text, maxsplit=1)[0]
    sentence = re.sub(r"\s*\([^()]*\)", "", sentence)
    found = []
    pieces = []
    for piece in PIECE.split(sentence):
        piece = re.sub(r"^od?\s+(?=[" + U + r"])", "", piece.strip())     # "Basta, o Sessitura": a variant
        alternatives = ALTERNATIVE.split(piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    for piece in pieces[:MAX_GLOSSES]:
        piece = re.sub(r"\s+(?:sm|sf|smf|va|vn|vr|ag|avv|s|v|n|m|f)\.?$", "", piece.strip(" ."))   # a label printed after it
        words = [voted_tables.mend_italian(word, HERE / "raw", SCANS) or word for word in voted_tables.unstress(piece).split()]   # "Odoralo": Odorato; "Ronzìo": Ronzio
        piece = voted_tables.trim_piece(" ".join(words))    # "Palettata ecc.": Palettata; "Art." is no equivalent
        words = piece.split()
        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):
            break                            # "Nel modo ...", "cioè ...": prose
        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words) \
                or (len(words) > 1 and not voted_tables.italian_phrase(words)):
            break                            # prose or an OCR blot: stop here
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]):   # every equivalent has a capital: "Via, strade" is a blot
            break                            # equivalents are printed with a capital
        found.append(piece)
    return found, pos


def write(path: Path, rows: list[tuple]) -> None:
    if not rows and path != TARGET:
        path.unlink(missing_ok=True)
        return
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        writer.writerows(rows)
    print(path.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


def main() -> None:
    tables = {TARGET: [], DOUBTFUL: []}
    seen = set()
    for head, text in entries():
        words, pos = glosses(text)
        headword = head_form(head)
        if head.read and headword.endswith("?"):
            table, headword = DOUBTFUL, headword.rstrip("?")     # read, but a mark on it left unsettled
        elif head.read:
            table = TARGET
        else:
            continue                 # not read by eye: the OCR's accents cannot be trusted (see above), nowhere
        pos = {"interj": "other"}.get(pos, pos)
        for word in words:
            if not word[:1].isupper():
                continue     # the book capitalises every equivalent
            row = (headword, word, "it", pos)
            if (table, row) not in seen:
                seen.add((table, row))
                tables[table].append(row)
    for path, rows in tables.items():
        write(path, rows)


if __name__ == "__main__":
    main()
