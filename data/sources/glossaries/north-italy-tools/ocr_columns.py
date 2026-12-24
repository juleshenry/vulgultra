#!/usr/bin/env python3
"""Read a scanned book again with Tesseract, one column at a time, guided by Apple Vision's word boxes.

Tesseract's own page layout (--psm 3) runs the two columns of the bitonal Google scans together
("Contànt - sm - Contante, e meglio|Contravèdar"). Here the gutter is found first from the word
boxes Apple Vision gives for the page (vision_ocr.swift): the x between columns that the fewest
words cross, as many cuts as the book has columns (found from all its pages, or --columns). Each column is cropped and read with `--psm 4` (one column of text), with the words
Vision puts in the other columns painted white (columns set close together touch), and the word
boxes are put back in page coordinates.

    python3 ocr_columns.py pages_dir vision_dir out_dir [--jobs 6] [--langs ita+fra] [--no-umlauts] [--columns N]

--no-umlauts forbids ä ë ï ö ü to Tesseract, for a book that prints none: on the bitonal Google
scans the French model reads à as ä and ù as ü.

pages_dir holds `{leaf:04d}.jp2` or `.jpg`, vision_dir the matching `{leaf:04d}.tsv`. Writes
`out_dir/{leaf:04d}.tsv`: Tesseract's word table with `column` and `gutter` added (gutter: the x of
each cut between columns, joined by commas; empty on a page of one column). Pages already done are skipped. About 5 CPU-seconds a page.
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

from PIL import Image, ImageDraw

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


def profile(words: list[dict], width: int, step: int) -> tuple[list[int], list[int]]:
    """How many word boxes cross each strip `step` px wide, and how many word centres lie in it."""
    bins = width // step + 1
    crossing, centres = [0] * bins, [0] * bins
    for word in words:
        a, b = max(word["left"] // step, 0), min((word["left"] + word["width"]) // step, bins - 1)
        for i in range(a, b + 1):
            crossing[i] += 1
        centres[min(max((word["left"] + word["width"] // 2) // step, 0), bins - 1)] += 1
    return crossing, centres


def column_cuts(words: list[dict], width: int, columns: int) -> list[int]:
    """The x of each gutter of a page printed in `columns` columns: cut i is looked for in a band
    around i/columns of the width the text spans, at the strip the fewest word boxes cross. It is
    kept when at most 4% of the words cross it (a tilted photograph leaves a dozen boxes across even
    a true gutter), or 8% with many Vision lines starting just right of it (columns set so close
    that their words touch), and each side holds 0.4/columns of the words; fewer cuts on a page laid out
    otherwise (a preface, a title), [] for one column."""
    if columns < 2 or len(words) < 20 or width <= 0:
        return []
    step = max(width // 400, 1)
    crossing, centres = profile(words, width, step)
    lefts = sorted(word["left"] for word in words)
    rights = sorted(word["left"] + word["width"] for word in words)
    low, high = lefts[len(lefts) // 50] // step, rights[-1 - len(rights) // 50] // step
    span = high - low
    if span <= columns * 4:
        return []
    before = [0]
    for count in centres:
        before.append(before[-1] + count)
    first: dict[int, int] = {}
    for word in words:
        if "line" in word:
            first[word["line"]] = min(first.get(word["line"], word["left"]), word["left"])
    starts = list(first.values())
    cuts = []
    for i in range(1, columns):
        middle = low + span * i // columns
        reach = int(span * 0.4 / columns)
        a, b = max(middle - reach, 0), min(middle + reach, len(crossing) - 1)
        best = min(range(a, b + 1), key=lambda j: (crossing[j], abs(j - middle)))
        if crossing[best] > 0.08 * len(words):
            continue
        if crossing[best] > 0.04 * len(words):
            # columns set close together: a margin, many lines starting just right of the cut
            x = best * step
            near = sum(x - 0.005 * width <= start <= x + 0.03 * width for start in starts)
            if near < max(8, 0.1 * len(starts)):
                continue
        x, y = best, best
        while x > a and crossing[x - 1] <= crossing[best]:
            x -= 1
        while y < b and crossing[y + 1] <= crossing[best]:
            y += 1
        cuts.append((x + y) // 2)
    edges = [0] + cuts + [len(crossing)]
    if any(before[min(edges[k + 1], len(crossing))] - before[edges[k]] < 0.4 / columns * len(words) for k in range(len(edges) - 1)):
        # a side too thin: keep only the cuts that leave every piece its share
        kept = []
        for cut in cuts:
            trial = sorted(kept + [cut])
            edges = [0] + trial + [len(crossing)]
            if all(before[edges[k + 1]] - before[edges[k]] >= 0.4 / columns * len(words) for k in range(len(edges) - 1)):
                kept = trial
        cuts = kept
    return [cut * step for cut in cuts]


def tesseract_cuts(image_path: str, columns: int, langs: str, environment: dict) -> list[int]:
    """The gutters of a page found from Tesseract's word boxes rather than Vision's (for a page where
    Vision lost most of a column): one pass of Tesseract over the whole page (automatic layout),
    its words given to column_cuts; [] when that finds no cut either."""
    if columns < 2:
        return []
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch) / "page"
        result = subprocess.run(["tesseract", image_path, str(base), "--tessdata-dir", str(TESSDATA), "-l", langs,
                                 "--psm", "3", "-c", "tessedit_create_tsv=1", "-c", "tessedit_create_txt=0"],
                                check=False, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        produced = base.with_suffix(".tsv")
        if result.returncode != 0 or not produced.is_file():
            return []
        words = []
        with produced.open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
                if (row.get("text") or "").strip() and len(row["text"].strip()) > 1:
                    words.append({"left": int(row["left"]), "top": int(row["top"]), "width": int(row["width"]),
                                  "height": int(row["height"]), "text": row["text"],
                                  "line": int(row["block_num"]) * 100000 + int(row["par_num"]) * 1000 + int(row["line_num"])})
    width = Image.open(image_path).width
    return column_cuts(words, width, columns)


def book_columns(vision_dir: Path, most: int = 4) -> int:
    """How many columns the book is printed in: the most columns whose every gutter column_cuts
    finds on at least 60% of the pages with 150 words or more."""
    pages = []
    for path in sorted(Path(vision_dir).glob("[0-9][0-9][0-9][0-9].tsv")):
        words = vision_words(path)
        if len(words) >= 150:
            pages.append((words, max(word["left"] + word["width"] for word in words)))
    best = 1
    for columns in range(2, most + 1):
        found = sum(len(column_cuts(words, width, columns)) == columns - 1 for words, width in pages)
        if pages and found >= 0.6 * len(pages):
            best = columns
    return best


def page_columns(cuts: list[int], width: int) -> list[tuple[int, int]]:
    edges = [0] + cuts + [width]
    return [(edges[k], edges[k + 1]) for k in range(len(edges) - 1)]


def column_of(x: float, cuts: list[int]) -> int:
    return sum(x >= cut for cut in cuts)


def ocr_page(job: tuple[str, str, str, str, bool, int]) -> int:
    image_path, vision_path, out, langs, no_umlauts, count = job
    leaf = int(Path(image_path).stem)
    target = Path(out) / f"{leaf:04d}.tsv"
    if target.is_file() and target.stat().st_size > 50:
        return leaf
    image = Image.open(image_path).convert("L")
    width, height = image.size
    vwords = vision_words(Path(vision_path))
    cuts = column_cuts(vwords, width, count)
    environment = dict(os.environ, OMP_THREAD_LIMIT="1")
    if len(cuts) < count - 1:
        cuts = tesseract_cuts(image_path, count, langs, environment) or cuts   # Vision lost a column
    columns = page_columns(cuts, width)
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\tcolumn\tgutter\n"
    lines = [header]
    with tempfile.TemporaryDirectory() as scratch:
        for number, (a, b) in enumerate(columns):
            crop = Path(scratch) / f"c{number}.png"
            a, b = max(a - 60, 0) if number else 0, min(b + 60, width) if number < len(columns) - 1 else width
            piece = image.crop((a, 0, b, height))
            if cuts:
                paint = ImageDraw.Draw(piece)
                for word in vwords:
                    if column_of(word["left"] + word["width"] / 2, cuts) != number and word["left"] < b and word["left"] + word["width"] > a:
                        paint.rectangle((word["left"] - a, word["top"], word["left"] + word["width"] - a, word["top"] + word["height"]), fill=255)
            piece.save(crop)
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
                    row["left"] = str(int(row["left"]) + a)
                    values = [row[key] for key in header.split("\t")[:12]]
                    lines.append("\t".join(values) + f"\t{number}\t{','.join(map(str, cuts))}\n")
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
    parser.add_argument("--columns", type=int, default=0, help="columns the book is printed in (default: found by book_columns)")
    parser.add_argument("--redo-uncut", action="store_true",
                        help="read again the pages done before where Vision's words gave too few gutters")
    arguments = parser.parse_args()
    count = arguments.columns or book_columns(Path(arguments.vision))
    print(f"{arguments.pages}: {count} columns", file=sys.stderr, flush=True)
    Path(arguments.out).mkdir(parents=True, exist_ok=True)
    if arguments.redo_uncut and count > 1:
        redo = 0
        for target in sorted(Path(arguments.out).glob("[0-9][0-9][0-9][0-9].tsv")):
            words = vision_words(Path(arguments.vision) / target.name)
            image = next((path for path in Path(arguments.pages).glob(f"{target.stem}.*") if path.suffix in (".jpg", ".jp2")), None)
            if image is None:
                continue
            if len(column_cuts(words, Image.open(image).width, count)) < count - 1:
                target.unlink()
                redo += 1
        print(f"{redo} pages to read again", file=sys.stderr, flush=True)
    images = sorted(path for path in Path(arguments.pages).iterdir()
                    if path.suffix in (".jp2", ".jpg") and path.stem.isdigit())
    jobs = [(str(path), str(Path(arguments.vision) / f"{path.stem}.tsv"), arguments.out, arguments.langs, arguments.no_umlauts, count) for path in images]
    done = 0
    with ProcessPoolExecutor(max_workers=arguments.jobs) as pool:
        for leaf in pool.map(ocr_page, jobs, chunksize=1):
            done += leaf >= 0
            if done % 100 == 0:
                print(f"{done}/{len(jobs)} pages", file=sys.stderr, flush=True)
    print(f"done: {done}/{len(jobs)} pages -> {arguments.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
