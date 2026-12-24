#!/usr/bin/env python3
"""The headword of every entry line a parser takes, cut from the page images and set on numbered
sheets to be read by eye; then the readings put where the parser finds them.

    python3 line_tiles.py cut LECT/parse_X.py --out DIR [--per 30] [--all]
    python3 line_tiles.py apply DIR READ.tsv [READ.tsv ...]

`cut` runs the parser (one converted by convert_parser.py: it asks voted_tables.LineHeads for the
headword of each line that opens an entry) with every line kept as the OCR read it, and notes the
lines whose entry gives at least one row. Lines the readings already cover are skipped unless
--all. Each line's headword box (SCAN_lines.tsv) is cut from its page image with room above for
accents, enlarged by one factor for the whole book (so that small capitals look smaller than
capitals), and set in two columns of `per // 2` on DIR/sheet-N.png; DIR/cells.tsv lists
sheet, cell, scan, line, OCR headword, leaf and box.

A reader writes READ.tsv: sheet, cell, headword as printed (? for none), tab-separated, no header.
`apply` adds the readings to the parser's READINGS file (ocr, leaf, box, read), cells already there
left as they are.
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import voted_tables  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
CELL_W, CELL_H, NUMBER_W = 1150, 150, 100
FONT = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
REPAIRS = str.maketrans({"ό": "ó", "ά": "á", "έ": "é", "ί": "í", "ș": "s", "ş": "s", "ž": "ż", "Ž": "Ż",
                         "\u200b": None, "\u200c": None, "\u200d": None, "\ufeff": None})   # zero-width marks a reader let in


def load(parser: Path):
    spec = importlib.util.spec_from_file_location(parser.stem.replace("-", "_"), parser)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def taken_lines(parser: Path) -> tuple[object, list[tuple[str, int, str]]]:
    """(module, [(scan, line, OCR headword)]) for each entry line whose entry gives a row."""
    calls: list[tuple[str, int, str]] = []

    class Recorder(voted_tables.LineHeads):
        def __init__(self, raw, scans, readings_path, capitalized=False):
            super().__init__(raw, scans, None, capitalized)

        def __call__(self, number, ocr, scan=None):
            calls.append((scan or self.scans[0], number, ocr))
            return ocr

    original = voted_tables.LineHeads
    voted_tables.LineHeads = Recorder
    try:
        module = load(parser)
        kept: list[tuple[str, int, str]] = []
        for head, text in module.entries():
            words, _ = module.glosses(text)
            if words and calls:
                kept.append(calls[-1])
    finally:
        voted_tables.LineHeads = original
    return module, kept


def cut(arguments: argparse.Namespace) -> None:
    parser = Path(arguments.parser).resolve()
    module, kept = taken_lines(parser)
    raw = parser.parent / "raw"
    boxes: dict[tuple[str, int], tuple[str, str]] = {}
    for scan in module.SCANS:
        with (raw / f"{scan}_lines.tsv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row["head_box"]:
                    boxes[(scan, int(row["line"]))] = (row["leaf"], row["head_box"])
    done: set[tuple[str, str]] = set()
    if not arguments.all and module.READINGS.is_file():
        with module.READINGS.open(encoding="utf-8") as stream:
            done = {(row["leaf"], row["box"]) for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)}
    cells = []
    for scan, number, ocr in kept:
        place = boxes.get((scan, number))
        if place and place not in done:
            cells.append((scan, number, ocr, *place))
            done.add(place)
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(FONT, 30)
    down = arguments.per // 2
    heights = sorted(int(box.split(",")[3]) - int(box.split(",")[1]) for *_, box in cells) or [40]
    book_scale = min(3.0, 0.5 * CELL_H / heights[len(heights) // 2])   # one scale: small capitals stay small
    pages: dict[tuple[str, str], Image.Image] = {}
    with (out / "cells.tsv").open("w", encoding="utf-8") as listing:
        listing.write("sheet\tcell\tscan\tline\tocr\tleaf\tbox\n")
        for start in range(0, len(cells), arguments.per):
            sheet_number = start // arguments.per + 1
            sheet = Image.new("L", (CELL_W * 2, CELL_H * down), 255)
            draw = ImageDraw.Draw(sheet)
            for index, (scan, number, ocr, leaf, box) in enumerate(cells[start:start + arguments.per]):
                if (scan, leaf) not in pages:
                    if len(pages) > 8:
                        pages.clear()
                    pages[(scan, leaf)] = Image.open(raw / f"{scan}_pages" / f"{leaf}.jpg").convert("L")
                x0, y0, x1, y1 = map(int, box.split(","))
                height = y1 - y0
                crop = pages[(scan, leaf)].crop((x0 - 10, y0 - max(12, height // 3), x1 + 12, y1 + 4))
                scale = min(book_scale, (CELL_W - NUMBER_W - 10) / crop.width, (CELL_H - 6) / crop.height)
                crop = crop.resize((max(1, int(crop.width * scale)), max(1, int(crop.height * scale))), Image.LANCZOS)
                column, row = divmod(index, down)
                sheet.paste(crop, (column * CELL_W + NUMBER_W, row * CELL_H + 3))
                draw.text((column * CELL_W + 8, row * CELL_H + 55), str(index + 1), fill=0, font=font)
                draw.line((column * CELL_W, row * CELL_H, column * CELL_W + CELL_W, row * CELL_H), fill=170)
                listing.write(f"{sheet_number}\t{index + 1}\t{scan}\t{number}\t{ocr}\t{leaf}\t{box}\n")
            draw.line((CELL_W, 0, CELL_W, CELL_H * down), fill=120, width=3)
            sheet.save(out / f"sheet-{sheet_number}.png")
    print(f"{len(kept)} entry lines give rows, {len(cells)} to read, {(len(cells) + arguments.per - 1) // arguments.per} sheets in {out}")


def apply(arguments: argparse.Namespace) -> None:
    out = Path(arguments.dir)
    with (out / "cells.tsv").open(encoding="utf-8") as stream:
        cells = {(row["sheet"], row["cell"]): row for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)}
    reads: dict[tuple[str, str], str] = {}
    for path in arguments.reads:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) >= 3 and parts[0].strip().isdigit():
                word = unicodedata.normalize("NFC", parts[2].strip().rstrip(".,;:")).translate(REPAIRS)
                reads[(parts[0].strip(), parts[1].strip())] = word or "?"
    parser = Path(arguments.parser).resolve() if arguments.parser else None
    readings = Path(arguments.readings) if arguments.readings else load(parser).READINGS
    readings.parent.mkdir(parents=True, exist_ok=True)
    have: set[tuple[str, str]] = set()
    if readings.is_file():
        with readings.open(encoding="utf-8") as stream:
            have = {(row["leaf"], row["box"]) for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)}
    new = not readings.is_file()
    added = 0
    with readings.open("a", encoding="utf-8") as stream:
        if new:
            stream.write("ocr\tleaf\tbox\tread\n")
        for key, cell in cells.items():
            if key in reads and (cell["leaf"], cell["box"]) not in have:
                stream.write(f"{cell['ocr']}\t{cell['leaf']}\t{cell['box']}\t{reads[key]}\n")
                have.add((cell["leaf"], cell["box"]))
                added += 1
    missing = len(set(cells) - set(reads))
    print(f"{readings}: {added} readings added; {missing} cells unread")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("cut")
    one.add_argument("parser")
    one.add_argument("--out", required=True)
    one.add_argument("--per", type=int, default=30)
    one.add_argument("--all", action="store_true")
    two = commands.add_parser("apply")
    two.add_argument("dir")
    two.add_argument("reads", nargs="+")
    two.add_argument("--parser", help="the parser whose READINGS file to add to")
    two.add_argument("--readings", help="or the READINGS file itself")
    arguments = parser.parse_args()
    if arguments.command == "apply" and not (arguments.parser or arguments.readings):
        parser.error("apply needs --parser or --readings")
    (cut if arguments.command == "cut" else apply)(arguments)


if __name__ == "__main__":
    main()
