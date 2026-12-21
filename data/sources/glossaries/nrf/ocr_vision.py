#!/usr/bin/env python3
"""OCR a scanned PDF from raw/ with Apple's Vision framework (macOS only).

Vision reads the small capitals of nineteenth-century glossaries (ABÂMIR,
ACCAMAILLER) far better than Tesseract does. Each page is rendered with
poppler's `pdftoppm` (grey, DPI given) and read by `ocr_vision.swift`, compiled
on the fly with `swiftc`. Output: for each page a line `\\f### page N<TAB>W<TAB>H`
(N 0-based), then one line per text line found, `x<TAB>y<TAB>w<TAB>h<TAB>text`
(pixels, origin top left), in the order Vision returns them; the parsers sort
them into columns and lines themselves.

    python3 ocr_vision.py PDF OUT.txt [DPI=300] [FIRST LAST]
    python3 ocr_vision.py raw/petitdictionnai00vasngoog.pdf raw/vasnier-1862_vision.txt 300 30 93
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
BATCH = 16
WORKERS = 3


def page_count(pdf: str) -> int:
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


def read_batch(args: tuple[str, str, int, int, int, str]) -> dict[int, str]:
    binary, pdf, first, last, dpi, workdir = args
    stem = Path(workdir) / f"b{first:05d}"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", str(first + 1), "-l", str(last + 1),
                    pdf, str(stem)], check=True)
    images = sorted(Path(workdir).glob(f"{stem.name}-*.png"))
    done = subprocess.run([binary, *map(str, images)], capture_output=True, text=True, check=True).stdout
    pages: dict[int, str] = {}
    current = None
    for line in done.split("\n"):
        if line.startswith("### "):
            name, *size = line[4:].split("\t")
            current = int(re.search(r"-(\d+)\.png$", name).group(1)) - 1
            pages[current] = "\t".join(size) + "\n"
        elif current is not None and line:
            pages[current] += line + "\n"
    for image in images:
        image.unlink(missing_ok=True)
    return pages


def main() -> None:
    pdf, out = sys.argv[1], Path(sys.argv[2])
    dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    count = page_count(pdf)
    first, last = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (0, count - 1)
    with tempfile.TemporaryDirectory() as workdir:
        binary = str(Path(workdir) / "ocr_vision")
        subprocess.run(["swiftc", "-O", str(HERE / "ocr_vision.swift"), "-o", binary], check=True)
        batches = [(binary, pdf, start, min(start + BATCH - 1, last), dpi, workdir)
                   for start in range(first, last + 1, BATCH)]
        pages: dict[int, str] = {}
        with ThreadPoolExecutor(WORKERS) as pool:
            for result in pool.map(read_batch, batches):
                pages.update(result)
    with out.open("w", encoding="utf-8") as handle:
        for index in range(first, last + 1):
            handle.write(f"\f### page {index}\t{pages.get(index, '')}")
    print(f"{out}: {last - first + 1} pages")


if __name__ == "__main__":
    main()
