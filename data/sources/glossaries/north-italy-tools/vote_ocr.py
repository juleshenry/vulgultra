#!/usr/bin/env python3
"""One text of a scanned dictionary from two fresh readings of its page images, the headwords voted.

    python3 vote_ocr.py LECT SCAN_ID [--witness raw/x_djvu.txt ...] [--letters ERCOLANI]

Reads `LECT/raw/SCAN_ID_vision/` (Apple Vision, vision_ocr.swift) and `LECT/raw/SCAN_ID_tesseract/`
(Tesseract by columns, ocr_columns.py), and writes

    LECT/raw/SCAN_ID_voted.txt      the page text, column by column, a blank line between pages
    LECT/raw/SCAN_ID_unsure.txt     the headwords (lower case) no vote settled, one a line
    LECT/raw/SCAN_ID_lines.tsv      where each line of the text is: leaf, column, the box of its
                                    first word and of the whole line, how its headword was settled,
                                    the two readings of it

for the book's parser to read in place of archive.org's OCR text. The two readings are paired line
by line: the words of each are put in their column (between the cuts that
ocr_columns.py made), joined into lines by their height on the page, and a Vision line is paired
with the Tesseract line it overlaps most. The headword is the first word of the line. When both
readings have the same first word, the line is taken as Vision reads it. When they differ, the
reading that a third witness also has wins: the archive.org OCR text of the same book (ABBYY
FineReader, --witness; every word in it) or a headword of another source for the lect (its
glossary tables, Wiktionary and PanLex lists). When neither or both are witnessed, the line is
kept as Vision reads it and its first word goes to the unsure list: the parser's rows with that
headword are dropped, unless the same word is read surely elsewhere in the book.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
GLOSSARIES = HERE.parent
ROOT = GLOSSARIES.parents[2]
sys.path.insert(0, str(HERE))
from ocr_columns import book_columns, column_cuts, column_of, vision_words  # noqa: E402

csv.field_size_limit(10**8)
LEAD = re.compile(r"^[\s—–\-|«»“”\"'•*·.,:;()\[\]]*")
HEAD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")

# Letters a book prints that no OCR model has, as Vision reads them -> as printed
LETTERS = {
    "ercolani": {"ș": "ṣ", "ş": "ṣ", "Ș": "Ṣ", "Ş": "Ṣ"},     # ē and ẓ: no reader has them (read by eye)
}

# Cyrillic letters Vision reads for Latin ones, small capitals above all ("BіTTER", "BAттEa" for
# BATTER): no book of the region prints Cyrillic, so they are put back always. Lower-case look-alikes
# of capitals (т н к м в п) stand for small capitals.
CYRILLIC = {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ї": "ï", "ј": "j",
            "ѕ": "s", "ԁ": "d", "һ": "h", "ӏ": "l", "т": "T", "н": "H", "к": "K", "м": "M", "в": "B", "п": "n",
            "г": "r", "и": "u", "л": "n", "ь": "b",
            "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C", "Т": "T",
            "Х": "X", "І": "I", "Ј": "J", "Ѕ": "S", "У": "Y", "Ү": "Y"}


SPECK = re.compile(r"[,.;:'`’‘\"·•˙¸]+")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def head_of(text: str) -> str:
    match = HEAD.match(LEAD.sub("", text))
    return nfc(match.group(0)).casefold() if match else ""


def lines_of(words: list[dict], cuts: list[int]) -> list[list[dict]]:
    """Words -> lines: by column, then by height on the page (pieces of a line that overlap in
    height by half the smaller one are one line), each line left to right."""
    columns: dict[int, list[dict]] = {}
    for word in words:
        centre = word["left"] + word["width"] / 2
        columns.setdefault(column_of(centre, cuts), []).append(word)
    found = []
    for column in sorted(columns):
        rows: list[list[dict]] = []
        for word in sorted(columns[column], key=lambda w: (w["top"] + w["height"] / 2, w["left"])):
            middle = word["top"] + word["height"] / 2
            for row in rows[-3:]:
                top = sorted(w["top"] + w["height"] / 2 for w in row)[len(row) // 2]
                size = sorted(w["height"] for w in row)[len(row) // 2]
                # a comma or stop printed apart ("Ebanista , che") is short and sits low: measured
                # against the line's height, not its own, or it makes a line of its own
                mark = not re.search(r"[^\W_]", word["text"])
                if abs(middle - top) < (0.75 * size if mark else 0.5 * min(size, word["height"])) + 1:
                    row.append(word)
                    break
            else:
                rows.append([word])
        for row in rows:
            row.sort(key=lambda w: w["left"])
            for word in row:
                word["column"] = column
            found.append(row)
    found.sort(key=lambda row: (row[0]["column"], min(w["top"] for w in row)))
    return found


def span(row: list[dict]) -> tuple[float, float]:
    tops = sorted(w["top"] for w in row)
    bottoms = sorted(w["top"] + w["height"] for w in row)
    return tops[len(tops) // 2], bottoms[len(bottoms) // 2]


def text(row: list[dict]) -> str:
    return nfc(" ".join(w["text"] for w in row))


def tesseract_words(path: Path) -> tuple[list[dict], list[int] | None]:
    """Tesseract's words for a page and the cuts between columns ocr_columns.py made ([] for one
    column); None for a page it has not read."""
    if not path.is_file():
        return [], None
    with path.open(encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE) if (row.get("text") or "").strip()]
    cuts = next(([int(x) for x in row["gutter"].split(",")] for row in rows if row.get("gutter")), [])
    for row in rows:
        for key in ("left", "top", "width", "height"):
            row[key] = int(row[key])
    return rows, cuts


def witnesses(lect: str, book: str, texts: list[Path]) -> set[str]:
    """Words a third witness reads: the archive.org OCR of the book, and the lect's other sources."""
    found: set[str] = set()
    for path in texts:
        found |= {nfc(word).casefold() for word in HEAD.findall(path.read_text(encoding="utf-8", errors="replace"))}
    folder = GLOSSARIES / lect
    for path in folder.glob("*.tsv"):
        if path.name.startswith(book) or ".doubtful" in path.name:
            continue
        with path.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                found.add(nfc(row.get("headword") or "").casefold())
    words = ROOT / "data" / "words" / f"{lect}_words.json"
    if words.is_file():
        found |= {nfc(key).casefold() for key in json.loads(words.read_text(encoding="utf-8"))["entries"]}
    panlex = ROOT / "data" / "sources" / "panlex" / "words" / f"{lect}.tsv"
    if panlex.is_file():
        with panlex.open(encoding="utf-8") as stream:
            found |= {nfc(row["headword"]).casefold() for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)}
    for path in (ROOT / "data" / "words" / f"kaikki-{lect}.jsonl", ROOT / "data" / "sources" / "native_wikt" / f"{lect}.jsonl"):
        if path.is_file():
            with path.open(encoding="utf-8") as stream:
                found |= {nfc(json.loads(line).get("word", "")).casefold() for line in stream}
    found.discard("")
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("lect")
    parser.add_argument("scan")
    parser.add_argument("--book", default="", help="the table's stem, left out of the witnesses (its own doubtful rows)")
    parser.add_argument("--witness", action="append", default=[], help="archive.org OCR text of the same book")
    parser.add_argument("--letters", default="", help="a key of LETTERS: letters Vision reads in place of the book's own")
    arguments = parser.parse_args()
    raw = GLOSSARIES / arguments.lect / "raw"
    vision_dir, tesseract_dir = raw / f"{arguments.scan}_vision", raw / f"{arguments.scan}_tesseract"
    seen = witnesses(arguments.lect, arguments.book or "\0", [raw / name if "/" not in name else Path(name) for name in arguments.witness])
    letters = LETTERS.get(arguments.letters, {})
    out, sure, unsure = [], set(), set()
    where = ["line\tleaf\tcolumn\thead_box\tline_box\tkind\tvision\ttesseract"]
    count = None  # columns of the book, found when a page has no Tesseract reading
    counts = {"agreed": 0, "vision": 0, "tesseract": 0, "unsure": 0, "vision only": 0, "tesseract only": 0}
    for vision_path in sorted(vision_dir.glob("[0-9][0-9][0-9][0-9].tsv")):
        vwords = vision_words(vision_path)
        twords, cuts = tesseract_words(tesseract_dir / vision_path.name)
        if cuts is None:
            if count is None:
                count = book_columns(vision_dir)
            cuts = column_cuts(vwords, max((w["left"] + w["width"] for w in vwords), default=0), count)
        for word in vwords:
            word["text"] = "".join(letters.get(ch, CYRILLIC.get(ch, ch)) for ch in nfc(word["text"]))
        vlines, tlines = lines_of(vwords, cuts), lines_of(twords, cuts)
        used: set[int] = set()
        page = []
        for vline in vlines:
            a, b = span(vline)
            best, overlap = None, 0.0
            for index, tline in enumerate(tlines):
                if index in used or tline[0]["column"] != vline[0]["column"]:
                    continue
                c, d = span(tline)
                shared = min(b, d) - max(a, c)
                if shared > overlap:
                    best, overlap = index, shared
            if best is not None and overlap >= 0.5 * min(b - a, span(tlines[best])[1] - span(tlines[best])[0]):
                used.add(best)
                page.append((vline, tlines[best]))
            else:
                page.append((vline, None))
        page += [(None, tline) for index, tline in enumerate(tlines) if index not in used]
        page.sort(key=lambda pair: ((pair[0] or pair[1])[0]["column"], span(pair[0] or pair[1])[0]))
        for vline, tline in page:
            # a speck at the start of a line read as a comma or a stop ("Increspamen- , to.") is no word
            vline = [w for k, w in enumerate(vline) if k >= len(vline) - 1 or not all(SPECK.fullmatch(x["text"]) for x in vline[:k + 1])] if vline else vline
            tline = [w for k, w in enumerate(tline) if k >= len(tline) - 1 or not all(SPECK.fullmatch(x["text"]) for x in tline[:k + 1])] if tline else tline
            vhead = head_of(text(vline)) if vline else ""
            thead = head_of(text(tline)) if tline else ""
            missed = ""
            if vline and tline:            # one reading may have missed the first word(s) of the line
                size = sorted(w["height"] for w in vline)[len(vline) // 2]
                vleft, tleft = vline[0]["left"], tline[0]["left"]
                if tleft < vleft - 0.6 * size:
                    vline = [w for w in tline if w["left"] + w["width"] <= vleft + 0.3 * size] + vline
                    missed = "vision"
                elif vleft < tleft - 0.6 * size:
                    tline = [w for w in vline if w["left"] + w["width"] <= tleft + 0.3 * size] + tline
                    missed = "tesseract"
            if missed:                     # the first word rests on one reading: it needs a witness
                chosen = tline if missed == "vision" else vline
                kind = ("tesseract only" if missed == "vision" else "vision only") if head_of(text(chosen)) in seen else "unsure"
            elif vline and tline and vhead == thead:
                chosen, kind = vline, "agreed"
            elif vline and tline:
                vok, tok = vhead in seen, thead in seen
                chosen, kind = (vline, "vision") if vok and not tok else (tline, "tesseract") if tok and not vok else (vline, "unsure")
            else:
                chosen = vline or tline
                kind = ("vision only" if vline else "tesseract only") if (vhead or thead) in seen else "unsure"
            counts[kind] += 1
            row = vline or tline
            first = row[0]
            heads = [first]
            while len(heads) < len(row) and not re.search(r"[^\W\d_]", "".join(w["text"] for w in heads)):
                heads.append(row[len(heads)])  # "* Carpir": the asterisk alone is no headword's box
            box = lambda r: ",".join(str(v) for v in (min(w["left"] for w in r), min(w["top"] for w in r),
                                                       max(w["left"] + w["width"] for w in r), max(w["top"] + w["height"] for w in r)))
            where.append(f"{len(out) + 1}\t{vision_path.stem}\t{first['column']}\t{box(heads)}\t{box(row)}\t{kind}\t{vhead}\t{thead}")
            head = head_of(text(chosen))
            (unsure if kind == "unsure" else sure).add(head)
            out.append(text(chosen))
        out.append("")
        where.append(f"{len(out)}\t{vision_path.stem}\t\t\t\tpage end\t\t")
    (raw / f"{arguments.scan}_lines.tsv").write_text("\n".join(where) + "\n", encoding="utf-8")
    (raw / f"{arguments.scan}_voted.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    (raw / f"{arguments.scan}_unsure.txt").write_text("\n".join(sorted(unsure - sure)) + "\n", encoding="utf-8")
    print(arguments.scan, " ".join(f"{key} {value}" for key, value in counts.items()), f"unsure heads {len(unsure - sure)}")


if __name__ == "__main__":
    main()
