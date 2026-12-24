#!/usr/bin/env python3
"""Turn a parser built from the region's OCR template (one that reads archive.org's _djvu.txt) into
one that reads the voted texts of vote_ocr.py, each entry line taking the headword read by eye
from that line (voted_tables.LineHeads, readings/{stem}-headwords.tsv).

    python3 convert_parser.py LECT/parse_X.py --scans SCAN[,SCAN...] --stem STEM [--capitalized] [--every-capital]

Edits the parser in place: SOURCE/SOURCES become the voted texts, READINGS is added, lines()
numbers the lines of each text, entries() asks LineHeads for every line that opens an entry (a
line it leaves out ends the entry before it and adds none), and a gloss word no word list knows
is taken only if both OCR engines read it somewhere in the book (voted_tables.engine_words); a word
misread by a letter is mended (voted_tables.mend_italian), labels trimmed (trim_piece), and an
equivalent of several words checked (italian_phrase). With --every-capital an equivalent without a
capital ends the list, not only a first one. TARGET keeps its name; the docstring's
first lines and its sample are for the person converting it to rewrite. Refuses a parser whose
lines() or entries() differ from the template's.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

LINES_OLD = '''def lines():
    for raw in (raw for source in globals().get("SOURCES", [SOURCE])
                for raw in source.read_text(encoding="utf-8", errors="replace").splitlines()):
        line = nfc(raw).replace("\\u00ad", "").strip()
        line = re.sub(r"\\s+", " ", line)
        if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
            continue             # blank, running head, page number
        yield line
'''
CHECK_OLD = '        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words):\n'
CHECK_NEW = '        if not words or len(words) > 3 or not all(GLOSS_WORD.fullmatch(word) and italian(word) for word in words) \\\n                or (len(words) > 1 and not voted_tables.italian_phrase(words)):\n'
MEND_OLD = '        words = piece.split()\n        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):\n'
MEND_NEW = '        words = [voted_tables.mend_italian(word, HERE / "raw", SCANS) or word for word in voted_tables.unstress(piece).split()]   # "Odoralo": Odorato; "Ronzìo": Ronzio\n        piece = voted_tables.trim_piece(" ".join(words))    # "Palettata ecc.": Palettata; "Art." is no equivalent\n        words = piece.split()\n        if words and (words[0].lower() in NOT_GLOSSES or len(piece) < 2):\n'
LABEL_OLD = '(?:sm|sf|smf|va|vn|vr|ag|avv|s|v)\\.?$", "", piece.strip(" ."))   # a label printed after it'
LABEL_NEW = '(?:sm|sf|smf|va|vn|vr|ag|avv|s|v|n|m|f)\\.?$", "", piece.strip(" ."))   # a label printed after it'
CAPITAL_OLD = '        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]) and not found:\n'
CAPITAL_NEW = '        if CAPITAL_GLOSS and not re.match(r"[" + U + r"]", words[0]):   # every equivalent has a capital: "Via, strade" is a blot\n'
LINES_ONE_SOURCE = '''def lines():
    for raw in SOURCE.read_text(encoding="utf-8", errors="replace").splitlines():
        line = nfc(raw).replace("\\u00ad", "").strip()
        line = re.sub(r"\\s+", " ", line)
        if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
            continue             # blank, running head, page number
        yield line
'''
LINES_NEW = '''def lines():
    """(scan, line number in its voted text, line) for each line of text."""
    for scan, source in zip(SCANS, globals().get("SOURCES", [SOURCE])):
        for number, raw in enumerate(source.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = nfc(raw).replace("\\u00ad", "").strip()
            line = re.sub(r"\\s+", " ", line)
            if not line or (len(line) <= 8 and not re.search(r"[.,;:)]$", line)):
                continue             # blank, running head, page number
            yield scan, number, line
'''
ENTRIES_OLD_HEAD = '''    head, body, previous = None, "", "."
    for line in lines():
        match = START.match(line)'''
ENTRIES_NEW_HEAD = '''    heads = voted_tables.LineHeads(HERE / "raw", SCANS, READINGS, capitalized=CAPITALIZED)
    head, body, previous = None, "", "."
    for scan, number, line in lines():
        match = START.match(line)'''
ENTRIES_OLD_OPEN = '''            if head:
                yield head, body
            head, body = match.group("head"), match.group("rest")'''
ENTRIES_NEW_OPEN = '''            if head:
                yield head, body
            head, body = heads(number, head_form(match.group("head")), scan), match.group("rest")'''


GLOSSES_OLD = "def glosses(text: str) -> tuple[list[str], str]:"
ITALIAN_NEW = '''_shape_italian = italian


def italian(word: str) -> bool:
    """A word of the word lists (voted_tables.italian adds Wiktionary's Italian forms), or one shaped
    like Italian that both OCR engines read somewhere in the book (a blot one engine made up is not)."""
    plain = word.lower().replace("’", "'")
    if plain in ITALIAN or plain.replace("j", "i") in ITALIAN or voted_tables.italian(plain):
        return True
    return plain in voted_tables.engine_words(HERE / "raw", SCANS) and _shape_italian(word)


'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("parser")
    parser.add_argument("--scans", required=True)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--capitalized", action="store_true", help="headwords are printed with a capital (not in capitals)")
    parser.add_argument("--every-capital", action="store_true",
                        help="the book capitalises every Italian equivalent, not only the first: one without a capital ends the list")
    arguments = parser.parse_args()
    path = Path(arguments.parser)
    text = path.read_text(encoding="utf-8")
    scans = arguments.scans.split(",")
    text = text.replace(LINES_ONE_SOURCE, LINES_OLD)      # one scan: same shape, read as the many-scan form
    for old in (LINES_OLD, ENTRIES_OLD_HEAD, ENTRIES_OLD_OPEN):
        if text.count(old) != 1:
            raise SystemExit(f"{path}: not the template's lines()/entries(): {old.splitlines()[0]!r}")
    text = text.replace(LINES_OLD, LINES_NEW).replace(ENTRIES_OLD_HEAD, ENTRIES_NEW_HEAD).replace(ENTRIES_OLD_OPEN, ENTRIES_NEW_OPEN)
    if text.count(MEND_OLD) == 1:
        text = text.replace(MEND_OLD, MEND_NEW)
    if text.count(CHECK_OLD) == 1:
        text = text.replace(CHECK_OLD, CHECK_NEW)
    if text.count(LABEL_OLD) == 1:
        text = text.replace(LABEL_OLD, LABEL_NEW)                   # "Cassetta f": the gender after the word
    if arguments.every_capital and text.count(CAPITAL_OLD) == 1:
        text = text.replace(CAPITAL_OLD, CAPITAL_NEW)
    if text.count(GLOSSES_OLD) == 1 and "_shape_italian" not in text:
        text = text.replace(GLOSSES_OLD, ITALIAN_NEW + GLOSSES_OLD)
    source = re.search(r"^SOURCES? = .*$", text, re.M)
    if not source:
        raise SystemExit(f"{path}: no SOURCE line")
    block = re.compile(r"^SOURCES? = .*?(?=^TARGET = )", re.M | re.S)
    new_source = (f"SCANS = {scans!r}\n"
                  "SOURCES = [HERE / \"raw\" / f\"{scan}_voted.txt\" for scan in SCANS]   # vote_ocr.py: Vision and Tesseract, voted\n"
                  "SOURCE = SOURCES[0]\n"
                  f"READINGS = HERE / \"readings\" / \"{arguments.stem}-headwords.tsv\"   # headwords read by eye (headword_tiles.py)\n"
                  f"CAPITALIZED = {bool(arguments.capitalized)}\n")
    text, count = block.subn(new_source, text, count=1)
    if count != 1:
        raise SystemExit(f"{path}: SOURCE and TARGET are not next to each other")
    ours = 'SOURCES = [HERE / "raw" / f"{scan}_voted.txt" for scan in SCANS]'
    text = "\n".join(line for line in text.split("\n")
                     if not (line.startswith("SOURCES = ") and not line.startswith(ours)))   # a later list of the OCR texts
    if "import voted_tables" not in text:
        text = text.replace('HERE = Path(__file__).resolve().parent\n',
                            'HERE = Path(__file__).resolve().parent\n'
                            'sys.path.insert(0, str(HERE.parent / "north-italy-tools"))\n'
                            'import voted_tables  # noqa: E402\n', 1)
        if "\nimport sys\n" not in text:
            text = text.replace("\nimport re\n", "\nimport re\nimport sys\n", 1)
    path.write_text(text, encoding="utf-8")
    print(f"{path}: converted ({', '.join(scans)})")


if __name__ == "__main__":
    main()
