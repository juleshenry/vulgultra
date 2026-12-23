#!/usr/bin/env python3
"""Random rows of a table made from a voted text, each beside the printed line it came from.

    python3 sample_lines.py TABLE.tsv LECT SCAN [SCAN ...] --out DIR [--n 50] [--seed 1]

For each sampled row the line of SCAN_voted.txt that opens its entry (the first line whose first
word is the row's headword) is found in SCAN_lines.tsv, cropped from the page image with the line
under it, and the crops are put ten to an image, `DIR/sample-N.png`, numbered; DIR/sample.tsv lists
the rows by number. Reading the images against the list gives the share of right rows.
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from vote_ocr import head_of  # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("table")
    parser.add_argument("lect")
    parser.add_argument("scans", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--alias", help="TSV: headword as in the table, headword as in the voted text (readings by eye)")
    arguments = parser.parse_args()
    raw = HERE.parent / arguments.lect / "raw"
    with open(arguments.table, encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    places: dict[str, tuple[str, str, list[int]]] = {}
    for scan in arguments.scans:
        voted = (raw / f"{scan}_voted.txt").read_text(encoding="utf-8").split("\n")
        with (raw / f"{scan}_lines.tsv").open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                if row["line_box"]:
                    head = head_of(voted[int(row["line"]) - 1])
                    places.setdefault(head, (scan, row["leaf"], [int(v) for v in row["line_box"].split(",")]))
    alias = {}
    if arguments.alias:
        for line in Path(arguments.alias).read_text(encoding="utf-8").splitlines():
            shown, original = (line.split("\t") + [""])[:2]
            alias.setdefault(shown, original)
    random.seed(arguments.seed)
    picked = random.sample(rows, min(arguments.n, len(rows)))
    out = Path(arguments.out)
    out.mkdir(parents=True, exist_ok=True)
    font = ImageFont.load_default(size=28)
    crops, listing = [], ["n\theadword\tgloss\tpos"]
    for number, row in enumerate(picked, 1):
        listing.append(f"{number}\t{row['headword']}\t{row['gloss']}\t{row.get('pos', '')}")
        place = places.get(head_of(alias.get(row["headword"], row["headword"])))
        if not place:
            crops.append((number, None))
            continue
        scan, leaf, (x0, y0, x1, y1) = place
        image = next((raw / f"{scan}_pages").glob(f"{leaf}.*"))
        page = Image.open(image).convert("L")
        height = y1 - y0
        crops.append((number, page.crop((max(x0 - 20, 0), max(y0 - height // 3, 0), min(x1 + 40, page.width), min(y1 + height * 1.4, page.height)))))
    for start in range(0, len(crops), 10):
        group = crops[start:start + 10]
        width = max((c.width for _, c in group if c), default=400) + 90
        heights = [(c.height if c else 40) + 12 for _, c in group]
        sheet = Image.new("L", (min(width, 1500), sum(heights)), 255)
        draw = ImageDraw.Draw(sheet)
        y = 0
        for (number, crop), h in zip(group, heights):
            draw.text((4, y + 4), str(number), fill=0, font=font)
            if crop:
                sheet.paste(crop.crop((0, 0, min(crop.width, 1410), crop.height)), (90, y))
            else:
                draw.text((90, y + 4), "(line not found)", fill=0, font=font)
            draw.line((0, y + h - 4, sheet.width, y + h - 4), fill=160)
            y += h
        sheet.save(out / f"sample-{start // 10 + 1}.png")
    (out / "sample.tsv").write_text("\n".join(listing) + "\n", encoding="utf-8")
    print(out, len(picked), "rows,", sum(1 for _, c in crops if c is None), "lines not found")


if __name__ == "__main__":
    main()
