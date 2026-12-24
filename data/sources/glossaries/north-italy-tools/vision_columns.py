#!/usr/bin/env python3
"""Read again with Apple Vision, one column at a time, the pages where Vision read the whole page short.

On some scans Vision, given the whole page, leaves out blocks of a column (Coronedi Berti's
Bolognese dictionary: the lines between two of its entries, a sixth of the book's lines), and the
vote (vote_ocr.py) then has Tesseract alone for them. A page is read again when, in some column,
Vision's words are fewer than SHORT of Tesseract's (ocr_columns.py has read the page by columns and
written the gutter). Each column is cropped at the gutter, read by Vision (vision_ocr.swift), and its
words put back in page coordinates, the columns' lines one after the other; the page's old Vision
table is kept beside it as `NNNN.page.tsv`.

    python3 vision_columns.py pages_dir vision_dir tesseract_dir vision_ocr_binary [--short 0.85] [--jobs 4]
"""
from __future__ import annotations

import argparse
import csv
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def words(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return [row for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE) if row.get("text", "").strip()]


def gutters(tesseract: list[dict]) -> list[int]:
    for row in tesseract:
        if row.get("gutter"):
            return [int(x) for x in row["gutter"].split(",") if x]
    return []


def column_of(x: float, cuts: list[int]) -> int:
    return sum(x >= cut for cut in cuts)


def short_page(vision: list[dict], tesseract: list[dict], cuts: list[int], short: float) -> bool:
    if not cuts:
        return False
    for column in range(len(cuts) + 1):
        seen = sum(column_of(float(w["left"]) + float(w["width"]) / 2, cuts) == column for w in vision)
        read = sum(int(w["column"]) == column and float(w["conf"]) > 30 for w in tesseract)
        if read > 40 and seen < short * read:
            return True
    return False


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("pages")
    parser.add_argument("vision")
    parser.add_argument("tesseract")
    parser.add_argument("binary")
    parser.add_argument("--short", type=float, default=0.85)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    pages, vision_dir, tesseract_dir = Path(args.pages), Path(args.vision), Path(args.tesseract)
    todo = []
    for table in sorted(tesseract_dir.glob("*.tsv")):
        leaf = table.stem
        if (vision_dir / f"{leaf}.page.tsv").exists() or not (vision_dir / f"{leaf}.tsv").exists():
            continue
        tesseract = words(table)
        cuts = gutters(tesseract)
        if short_page(words(vision_dir / f"{leaf}.tsv"), tesseract, cuts, args.short):
            image = next((p for p in (pages / f"{leaf}.jp2", pages / f"{leaf}.jpg") if p.exists()), None)
            if image:
                todo.append((leaf, image, cuts))
    print(len(todo), "pages to read again by columns", flush=True)
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp)
        crops = []
        for leaf, image, cuts in todo:
            with Image.open(image) as page:
                edges = [0] + cuts + [page.width]
                for column in range(len(edges) - 1):
                    name = temp / f"{leaf}c{column}.png"
                    page.crop((edges[column], 0, edges[column + 1], page.height)).save(name)
                    crops.append(name)
        out = temp / "out"
        out.mkdir()
        runs = [subprocess.Popen([args.binary, str(out)] + [str(c) for c in crops[k::args.jobs]])
                for k in range(args.jobs) if crops[k::args.jobs]]
        for run in runs:
            run.wait()
        for leaf, image, cuts in todo:
            rows, line = [], 0
            edges = [0] + cuts
            for column, x0 in enumerate(edges):
                table = out / f"{leaf}c{column}.tsv"
                if not table.exists():
                    break
                with table.open(encoding="utf-8") as stream:
                    column_rows = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
                ids = {}
                for row in column_rows:
                    if row["line"] not in ids:
                        ids[row["line"]] = line
                        line += 1
                    rows.append([ids[row["line"]], int(float(row["left"])) + x0, row["top"], row["width"], row["height"],
                                 row["conf"], row["text"]])
            else:
                target = vision_dir / f"{leaf}.tsv"
                target.rename(vision_dir / f"{leaf}.page.tsv")
                with target.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None,
                                        escapechar="\\")
                    writer.writerow(["line", "left", "top", "width", "height", "conf", "text"])
                    writer.writerows(rows)
                continue
            print(leaf, "a column was not read; left as it was", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
