#!/usr/bin/env python3
"""Zalli 1830, *Dizionario piemontese, italiano, latino e francese*
raw/dizionariopiemo00zallgoog_voted.txt  ->  zalli-1830-piemontese.tsv

Casimiro Zalli, Dizionario piemontese, italiano, latino e francese, 2nd edition, Carmagnola,
Barbiè, 1830, 2 vols (archive.org `dizionariopiemo00zallgoog`, Google scan). Variety: Piedmontese
(Turin koiné). The printed entry:

    ELEVÀ, add. da elevare, elevato, erectus, sublatus, élevé.
    ANTIFONA, quel versetto, che si recita, o si canta avanti, e dopo il salmo, antifona,
        antiphona, antienne.
    BOTÈLIA, bota, botja, bottiglia, amphora, lagena, bouteille.

the headword in small capitals, sometimes a part of speech, then most often a definition, then the
Italian equivalents, the Latin ones (italic) and the French ones, all in lower-case roman or italic
alike. The page images are read again by Apple Vision and by Tesseract, column by column, and the
two readings voted line by line (north-italy-tools/, see SOURCES-north-italy.md); archive.org's
ABBYY text is the third witness. The headword of every entry line the table takes was cut from its
page image and read by eye (readings/zalli-1830-headwords.tsv, north-italy-tools/line_tiles.py;
each line takes the reading of its own tile, voted_tables.LineHeads). The readers marked the
dot under E (ẹ) and the marks on eu; those are flattened (ẹ to e, a final ẹ to è, ēū to eu), and
ë ö ñ ç kept, as the book spells them.

Method (from the region's OCR template): a line opens an entry when it matches START below and
the line before closes a sentence; the lines after it are joined, hyphenated breaks mended (also
"Par- rocchia", a break the OCR left with a space). The part-of-speech label is read off, then
technical labels and notes in brackets; an entry that is only a cross-reference ("V. ...") is left
out; a variant printed after the head ("ANTERVAL, e interval, intervallo") is dropped. The
sentence up to the first "." ":" or dash is cut at commas and semicolons, and the definition
before the equivalents is passed over (SKIP_DEFINITION): a piece of more than three words, one
opening with a word that heads definitions ("quel versetto", "nome generico", "sorta d'erba",
"che interessa"), one with di/da/del/per inside ("riempir di frasche"), a word that is in no word
list ("bota, botja"), a word before a long relative clause ("luogo, dove si conservano ...";
"chierico, che serve alla Parrocchia" keeps chierico), a word before "o" and a long piece ("vetro,
o cristallo di figura simile ..."), the list after "come" ("come ceci, lenti, fave, ..., e simili,
civaja"). After a definition only one-word equivalents are taken. Each equivalent must be a word of
the Italian word lists (voted_tables.italian, it_50k, it_words; adverbs in -mente by their stem),
with no capital; the fl/fi ligature misread is put right when only one of the two is a word
("inflammare" stands: the lists have it). The list ends at the first piece that fails, at a
repeated piece or one that ends an earlier one ("acconsentire, aderire, assentiri, consentire":
the Latin has begun), at a non-adverb after an adverb ("artificiosamente, artificiose"), at a word
with a Latin ending, and after four equivalents. Headwords are put in lower case.

Sample (2026-12-23, 50 random rows, each read against a crop of its printed line): 46 of 50 right.
Two earlier samples failed (seed 83, 9 faults in its first 33 rows; seed 89, 41 of 50: definitions
taken as equivalents, "bergerìa = caula" and other Latin), and the rules above were made from their
faults; the third sample was drawn fresh after. Its faults: "arlevè = educere" and "fatesse =
forma", the Latin taken because it is also an Italian word (the italics are not in the OCR text);
"lolì = ceci", the French, after the OCR lost "ciò"; "anterval = interval", the head's variant
(the last two since put right). The old table, from archive.org's OCR, was about 26 of 50, with
9,177 rows; this one has fewer rows and more headwords, the junk gone.

    python3 parse_zalli-1830-piemontese.py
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
SCANS = ['dizionariopiemo00zallgoog']
SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted
SOURCE = SOURCES[0]
READINGS = HERE / "readings" / "zalli-1830-headwords.tsv"   # headwords read by eye (headword_tiles.py)
CAPITALIZED = False
TARGET = HERE / "zalli-1830-piemontese.tsv"

L = "a-zà-öø-ÿ"                       # lower-case letters, accented ones included
U = "A-ZÀ-ÖØ-Þ"
# an entry opens a line: the headword (small capitals, read as mixed case), a comma, the Italian
START = re.compile(r"^(?P<head>[" + U + r"][" + U + L + r"'’]*)\s*,\s+(?P<rest>.+)$")
REQUIRE_LABEL = False
PREVIOUS_END = True                     # an entry follows a line that closes a sentence
GLOSS_MODE = "first"
CAPITAL_GLOSS = False                   # the Italian is printed in lower case
MAX_GLOSSES = 4                         # the Latin and French equivalents follow the Italian ones
DEFINITION_HEADS = {"che", "chi", "quel", "quei", "quegli", "quelle", "questo", "questa", "nome", "giuoco", "gioco", "arnese",
                    "strumento", "stromento", "uno", "una", "verbo"}     # "quel versetto, che si recita": a definition
RELATIVES = {"che", "chi", "dove", "ove", "cui", "onde", "quando"}
DEFINITION_LINKS = {"di", "da", "de'", "de’", "del", "dello", "della", "dei", "degli", "delle", "dal", "dalla", "per"}
SKIP_DEFINITION = True                  # a definition often comes first: "sost. atto solenne di sciogliere un figlio ..., emancipazione"
LATIN = re.compile(r"(?:tio|sio|tia|udo|ae|æ|um|us|is|it|at|ur|unt|ens|ans|or|ex|ix)$")


def head_form(head: str) -> str:
    return head.lower()                 # small capitals: the case the OCR gives is noise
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
               "dim", "pi", "più", "accr", "pegg", "fig", "lat", "fr", "part", "add", "agg", "avv", "sost",
               "sorta", "specie", "spezie", "pianta", "erba", "cosa", "colei", "colui", "quello", "quella", "chi"}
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
    if LATIN.search(plain) and not re.search(r"(?:tia|udo)$", plain):
        return False                         # the Latin follows the Italian: ratio, modus, conductor (simpatia, scudo stay)
    if plain in ITALIAN or plain.replace("j", "i") in ITALIAN or voted_tables.italian(plain):
        return True
    return plain in voted_tables.engine_words(HERE / "raw", SCANS) and _shape_italian(word)


def listed(word: str) -> bool:
    """An Italian word of the word lists (not only shaped like one), with no Latin ending."""
    plain = word.lower().replace("’", "'")
    if LATIN.search(plain) and not re.search(r"(?:tia|udo)$", plain):
        return False
    if plain.endswith("mente") and len(plain) > 8:      # adverbs are seldom in the lists: maliziosamente from maliziosa
        stem = plain[:-5]
        return any(form in ITALIAN or voted_tables.italian(form) for form in (stem, stem + "e", stem[:-1] + "o"))
    return plain in ITALIAN or plain.replace("j", "i") in ITALIAN or voted_tables.italian(plain)


def ligature(word: str) -> str:
    """fi and fl are one piece of type and the OCR swaps them ("inflammare" for infiammare): the
    other one is taken when only it gives a word of the lists."""
    if listed(word):
        return word
    for old, new in (("fl", "fi"), ("fi", "fl")):
        if old in word and listed(word.replace(old, new)):
            return word.replace(old, new)
    return word


def glosses(text: str) -> tuple[list[str], str]:
    pos = ""
    text = re.sub(r"\b(sm|sf|agg|avv|int|tr|rfl|prt|add)\s+\.", r"\1.", text)       # "sf ." for "sf."
    text = re.split(r"\s(?:PI|Pl|P1|PL)\.\s", text)[0]                               # the plural line ("Pl. Curt")
    text = re.sub(r"(?<=[a-z])-\s*\|\s*(?=[a-z])", "", text)                        # "Car- | mine": a rule read as "|"
    text = re.sub(r"(?<=[a-z])- (?=[a-z])", "", text)                                # "alla Par- rocchia": a line's end
    text = re.sub(r"\s*[|\]]\s*", ", ", text)                                       # "|" parts senses
    variant = 0
    if SKIP_DEFINITION:
        text, variant = re.subn(r"^(?:e|ed|o|od)\s+[^\s,;]+\s*,\s*", "", text)        # "Anterval, e interval, intervallo": a variant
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
    if SKIP_DEFINITION:                      # "...potestà paterna; emancipazione, emancipatio": ";" parts like ","
        sentence = re.split(r"\.(?:\s|$)|:|\s[-—–]\s", re.sub(r"\s*\([^()]*\)", "", text), maxsplit=1)[0]
    skipped, examples = variant, False      # after a variant, as after a definition: one word only
    for piece in re.split(r"\s*[,;]\s*" if SKIP_DEFINITION else r"\s*,\s*", sentence):
        if SKIP_DEFINITION and pieces and re.match(r"ed?\s", piece.strip()) and len(pieces[-1].split()) == 1:
            pieces[-1] = "e"                 # "cibo fatto con farina, zucchero, e uova": a list inside a definition
            continue
        if SKIP_DEFINITION and pieces and re.match(r"od?\s", piece.strip()) and len(piece.split()) > 3 \
                and len(pieces[-1].split()) == 1:
            pieces[-1] = "e"                 # "vetro, o cristallo di figura simile ...": vetro heads a definition
        alternatives = re.split(r"\s+od?\s+", piece.strip())
        pieces += alternatives if all(len(part.split()) == 1 for part in alternatives) else [piece]
    for index, piece in enumerate(pieces):
        if len(found) >= MAX_GLOSSES:
            break
        after = pieces[index + 1].split() if index + 1 < len(pieces) else []
        if SKIP_DEFINITION and not found and len(piece.split()) == 1 and after \
                and ((len(after) > 4 and (after[0].lower() in RELATIVES or {"cui", "quale", "quali"} & {word.lower() for word in after[:3]}))
                     or (skipped and len(after) > 3 and all(GLOSS_WORD.fullmatch(word) and listed(word) for word in after))):
            skipped += 1                     # "luogo, dove si ...": a word before a relative heads a definition; "Che interessa,
            continue                         # commuove, eccita affezione e muove a beneficare": so does one inside a definition
        piece = re.sub(r"\s+(?:sm|sf|smf|va|vn|vr|ag|avv|s|v|n|m|f)\.?$", "", piece.strip(" ."))   # a label printed after it
        words = [voted_tables.mend_italian(word, HERE / "raw", SCANS) or word for word in voted_tables.unstress(piece).split()]   # "Odoralo": Odorato; "Ronzìo": Ronzio
        if SKIP_DEFINITION:
            words = [ligature(word) for word in words]
        piece = voted_tables.trim_piece(" ".join(words))    # "Palettata ecc.": Palettata; "Art." is no equivalent
        words = piece.split()
        if SKIP_DEFINITION and found and (piece.lower() in {earlier.lower() for earlier in found}
                                          or any(len(piece) >= 6 and earlier.lower().endswith(piece.lower()) for earlier in found)
                                          or (any(earlier.endswith("mente") for earlier in found) and not piece.endswith("mente"))):
            break                            # the Latin begins: "ovile, pecorile, ovile, caula"; "acconsentire, aderire,
                                             # assentiri, consentire"; "artificiosamente, artificiose"
        if SKIP_DEFINITION and examples:
            if words and words[0].lower() in ("e", "ed"):
                examples = False             # "come ceci, lenti, fave, cicerchie, e simili, civaja"
            continue
        if SKIP_DEFINITION and not found and words and words[0].lower() == "come" and len(words) <= 3:
            examples, skipped = True, skipped + 1
            continue
        if SKIP_DEFINITION and not found and skipped < 10 and words \
                and (len(words) > 3 or words[0].lower() in NOT_GLOSSES or words[0].lower() in ("sost", "plur", "t")
                     or (words[0].lower() in DEFINITION_HEADS and (len(words) > 1 or words[0].lower() not in ("questo", "questa", "uno", "una")))
                     or (len(words) > 1 and any(w.lower() in DEFINITION_LINKS or w.lower().startswith(("d'", "d’")) for w in words[1:]))
                     or (len(words) == 1 and (not listed(words[0]) or words[0][:1].isupper()))):   # "bota, botja, bottiglia"; "Befegiè"
            skipped += 1                     # a definition before the equivalent: "strada diritta e lunga, ..., viale"
            continue
        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):
            break                            # "Nel modo ...", "Nella frase ...": prose
        if not words or len(words) > (1 if skipped else 3) or (len(words) == 1 and len(words[0]) < 3) \
                or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words) \
                or (len(words) > 1 and not voted_tables.italian_phrase(words)):
            break                            # prose or an OCR blot: stop here (after a definition: one word only)
        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]) and not found:
            break                            # equivalents are printed with a capital
        if SKIP_DEFINITION and (not all(listed(word) for word in words) or words[0][:1].isupper()):
            break                            # "schiacciare, conterere": a word of the lists, or the Latin has begun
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
