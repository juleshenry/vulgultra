#!/usr/bin/env python3
"""The printed headwords of a table, cut from the page images and set 75 to a sheet, to be read by eye.

    python3 headword_tiles.py TABLE.tsv LECT SCAN [SCAN ...] --out DIR [--only unsure]

Each headword of TABLE (as the book's parser read it from SCAN_voted.txt) is found as the first
word of a line of the voted text, and its box (SCAN_lines.tsv) cut from the page image with a
margin. The cuts go 3 across and 25 down on `DIR/sheet-NNN.png`, each numbered; DIR/tiles.tsv lists
sheet, number, headword as read, leaf and box. A reader writes what each number shows, letter for
letter with every mark, and apply_readings.py puts the readings in the table.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vote_ocr import head_of  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
ACROSS, DOWN, CELL_W, CELL_H, LABEL = 3, 25, 520, 62, 64


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("table")
    parser.add_argument("lect")
    parser.add_argument("scans", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--only", default="", help="'unsure': only headwords on the unsure lists")
    arguments = parser.parse_args()
    raw = HERE.parent / arguments.lect / "raw"
    places: dict[str, tuple[str, str, tuple[int, int, int, int]]] = {}
    unsure: set[str] = set()
    for scan in arguments.scans:
        voted = (raw / f"{scan}_voted.txt").read_text(encoding="utf-8").split("\n")
        unsure |= set((raw / f"{scan}_unsure.txt").read_text(encoding="utf-8").split())
        with (raw / f"{scan}_lines.tsv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row["head_box"]:
                    head = head_of(voted[int(row["line"]) - 1])
                    x0, y0, x1, y1 = (int(v) for v in row["head_box"].split(","))
                    places.setdefault(head, (scan, row["leaf"], (x0, y0, x1, y1)))
    with open(arguments.table, encoding="utf-8") as stream:
        heads = list(dict.fromkeys(row["headword"] for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)))
    if arguments.only == "unsure":
        heads = [head for head in heads if head.casefold() in unsure]
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=26)
    listing = ["sheet\tn\theadword\tscan\tleaf\tbox"]
    found = [(head, places[head_of(head)]) for head in heads if head_of(head) in places]
    found.sort(key=lambda item: (item[1][0], item[1][1], item[1][2][1]))
    pages: dict[tuple[str, str], Image.Image] = {}
    per_sheet = ACROSS * DOWN
    for start in range(0, len(found), per_sheet):
        sheet = Image.new("L", (ACROSS * (CELL_W + LABEL), DOWN * CELL_H), 255)
        draw = ImageDraw.Draw(sheet)
        number_of_sheet = start // per_sheet + 1
        for slot, (head, (scan, leaf, (x0, y0, x1, y1))) in enumerate(found[start:start + per_sheet]):
            key = (scan, leaf)
            if key not in pages:
                if len(pages) > 4:
                    pages.clear()
                pages[key] = Image.open(next((raw / f"{scan}_pages").glob(f"{leaf}.*"))).convert("L")
            page = pages[key]
            pad = max((y1 - y0) // 5, 4)
            cut = page.crop((max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, page.width), min(y1 + pad, page.height)))
            if cut.height > CELL_H - 4:
                cut = cut.resize((max(int(cut.width * (CELL_H - 4) / cut.height), 1), CELL_H - 4))
            cut = cut.crop((0, 0, min(cut.width, CELL_W - 8), cut.height))
            column, row = slot // DOWN, slot % DOWN
            x, y = column * (CELL_W + LABEL), row * CELL_H
            draw.text((x + 4, y + 14), str(slot + 1), fill=0, font=font)
            sheet.paste(cut, (x + LABEL, y + 2))
            draw.line((x, y + CELL_H - 1, x + CELL_W + LABEL - 10, y + CELL_H - 1), fill=200)
            listing.append(f"{number_of_sheet}\t{slot + 1}\t{head}\t{scan}\t{leaf}\t{x0},{y0},{x1},{y1}")
        sheet.save(out / f"sheet-{number_of_sheet:03d}.png")
    (out / "tiles.tsv").write_text("\n".join(listing) + "\n", encoding="utf-8")
    print(out, len(found), "headwords on", (len(found) + per_sheet - 1) // per_sheet, "sheets;", len(heads) - len(found), "not placed")


if __name__ == "__main__":
    main()
