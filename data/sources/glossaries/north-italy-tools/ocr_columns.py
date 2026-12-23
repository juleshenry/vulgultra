#!/usr/bin/env python3
"""Read a scanned book again with Tesseract, one column at a time, guided by Apple Vision's word boxes.

Tesseract's own page layout (--psm 3) runs the two columns of the bitonal Google scans together
("Contànt - sm - Contante, e meglio|Contravèdar"). Here the gutter is found first from the word
boxes Apple Vision gives for the page (vision_ocr.swift): the x in the middle of the page that the
fewest words cross. Each column is cropped and read with `--psm 4` (one column of text), and the
word boxes are put back in page coordinates.

    python3 ocr_columns.py pages_dir vision_dir out_dir [--jobs 6] [--langs ita+fra] [--no-umlauts]

--no-umlauts forbids ä ë ï ö ü to Tesseract, for a book that prints none: on the bitonal Google
scans the French model reads à as ä and ù as ü.

pages_dir holds `{leaf:04d}.jp2` or `.jpg`, vision_dir the matching `{leaf:04d}.tsv`. Writes
`out_dir/{leaf:04d}.tsv`: Tesseract's word table with `column` and `gutter` added (gutter empty on
a page of one column). Pages already done are skipped. About 5 CPU-seconds a page.
"""

from __future__ import annotations

import argparse
import csv
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
TESSDATA = HERE / "tessdata"
Image.MAX_IMAGE_PIXELS = None


def vision_words(path: Path) -> list[dict]:
    """Apple Vision's words for a page: line, left, top, width, height, conf, text."""
    if not path.is_file():
        return []
    with path.open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    for row in rows:
        for key in ("line", "left", "top", "width", "height"):
            row[key] = int(row[key])
    return rows


def gutter(words: list[dict], width: int) -> int | None:
    """The x between two columns: the place in the middle 30-70% of the page that the fewest word
    boxes cross, when it lies between two bodies of text; None for a page of one column."""
    if len(words) < 20:
        return None
    step = max(width // 200, 1)
    crossing = [0] * (width // step + 1)
    left_of = [0] * (width // step + 1)
    for word in words:
        a, b = word["left"] // step, (word["left"] + word["width"]) // step
        for i in range(max(a, 0), min(b + 1, len(crossing))):
            crossing[i] += 1
    for word in words:
        centre = (word["left"] + word["width"] // 2) // step
        if 0 <= centre < len(left_of):
            left_of[centre] += 1
    low, high = int(len(crossing) * 0.3), int(len(crossing) * 0.7)
    best = min(range(low, high), key=lambda i: (crossing[i], abs(i - len(crossing) // 2)))
    on_left, on_right = sum(left_of[:best]), sum(left_of[best:])
    if crossing[best] > 0.04 * len(words) or min(on_left, on_right) < 0.2 * len(words):
        return None
    # the middle of the empty run around the best point
    a = b = best
    while a > low and crossing[a - 1] <= crossing[best]:
        a -= 1
    while b < high and crossing[b + 1] <= crossing[best]:
        b += 1
    return (a + b) // 2 * step


def ocr_page(job: tuple[str, str, str, str, bool]) -> int:
    image_path, vision_path, out, langs, no_umlauts = job
    leaf = int(Path(image_path).stem)
    target = Path(out) / f"{leaf:04d}.tsv"
    if target.is_file() and target.stat().st_size > 50:
        return leaf
    image = Image.open(image_path).convert("L")
    width, height = image.size
    cut = gutter(vision_words(Path(vision_path)), width)
    columns = [(0, width)] if cut is None else [(0, cut), (cut, width)]
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\tcolumn\tgutter\n"
    lines = [header]
    environment = dict(os.environ, OMP_THREAD_LIMIT="1")
    with tempfile.TemporaryDirectory() as scratch:
        for number, (a, b) in enumerate(columns):
            crop = Path(scratch) / f"c{number}.png"
            image.crop((max(a - 8, 0), 0, min(b + 8, width), height)).save(crop)
            result = subprocess.run(
                ["tesseract", str(crop), str(Path(scratch) / f"c{number}"), "--tessdata-dir", str(TESSDATA),
                 "-l", langs, "--psm", "4", "-c", "tessedit_create_tsv=1", "-c", "tessedit_create_txt=0"]
                + (["-c", "tessedit_char_blacklist=äëïöüÄËÏÖÜ"] if no_umlauts else []),
                check=False, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            produced = Path(scratch) / f"c{number}.tsv"
            if result.returncode != 0 or not produced.is_file():
                print(f"{image_path}: tesseract failed: {result.stderr.strip()[:200]}", file=sys.stderr, flush=True)
                return -1
            with produced.open(encoding="utf-8") as stream:
                for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                    if not (row.get("text") or "").strip():
                        continue
                    row["left"] = str(int(row["left"]) + max(a - 8, 0))
                    values = [row[key] for key in header.split("\t")[:12]]
                    lines.append("\t".join(values) + f"\t{number}\t{'' if cut is None else cut}\n")
    partial = target.with_suffix(".part")
    partial.write_text("".join(lines), encoding="utf-8")
    partial.replace(target)
    return leaf


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("pages")
    parser.add_argument("vision")
    parser.add_argument("out")
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--langs", default="ita+fra")
    parser.add_argument("--no-umlauts", action="store_true")
    arguments = parser.parse_args()
    Path(arguments.out).mkdir(parents=True, exist_ok=True)
    images = sorted(path for path in Path(arguments.pages).iterdir()
                    if path.suffix in (".jp2", ".jpg") and path.stem.isdigit())
    jobs = [(str(path), str(Path(arguments.vision) / f"{path.stem}.tsv"), arguments.out, arguments.langs, arguments.no_umlauts) for path in images]
    done = 0
    with ProcessPoolExecutor(max_workers=arguments.jobs) as pool:
        for leaf in pool.map(ocr_page, jobs, chunksize=1):
            done += leaf >= 0
            if done % 100 == 0:
                print(f"{done}/{len(jobs)} pages", file=sys.stderr, flush=True)
    print(f"done: {done}/{len(jobs)} pages -> {arguments.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
