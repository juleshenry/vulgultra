#!/usr/bin/env python3
"""Re-OCR a scanned PDF from raw/ with Tesseract (French model), page by page.

Same output as ocr_tesseract.py (a form feed and a `### page N` line before each
page, N 0-based) but renders pages with poppler's `pdftoppm` instead of PyMuPDF,
and takes the French model from data/sources/glossaries/north-italy-tools/tessdata/
when the system Tesseract has none.

    python3 ocr_poppler.py PDF OUT.txt [PSM=6] [DPI=300] [FIRST LAST]
    python3 ocr_poppler.py raw/petitdictionnai00vasngoog.pdf raw/vasnier-1862_tesseract-fra.txt 6 300
    python3 ocr_poppler.py raw/dictionnairedup00leugoog.pdf raw/robin-1882_tesseract-fra.txt 3 300
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESSDATA = HERE.parent / "north-italy-tools" / "tessdata"
WORKERS = 6


def page_count(pdf: str) -> int:
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


def ocr_page(args: tuple[str, int, str, str, int]) -> tuple[int, str]:
    pdf, index, workdir, psm, dpi = args
    stem = Path(workdir) / f"p{index:04d}"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", str(index + 1), "-l", str(index + 1),
                    "-singlefile", pdf, str(stem)], check=True)
    image = stem.with_suffix(".png")
    command = ["tesseract", str(image), "stdout", "-l", "fra", "--psm", psm]
    if (TESSDATA / "fra.traineddata").is_file():
        command[1:1] = ["--tessdata-dir", str(TESSDATA)]
    done = subprocess.run(command, capture_output=True, text=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
    image.unlink(missing_ok=True)
    return index, done.stdout


def main() -> None:
    pdf, out = sys.argv[1], Path(sys.argv[2])
    psm = sys.argv[3] if len(sys.argv) > 3 else "6"
    dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 300
    count = page_count(pdf)
    first, last = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, count - 1)
    with tempfile.TemporaryDirectory() as workdir, ThreadPoolExecutor(WORKERS) as pool:
        pages = dict(pool.map(ocr_page, [(pdf, i, workdir, psm, dpi) for i in range(first, last + 1)]))
    with out.open("w", encoding="utf-8") as handle:
        for index in range(first, last + 1):
            handle.write(f"\f### page {index}\n{pages[index]}\n")
    print(f"{out}: {last - first + 1} pages")


if __name__ == "__main__":
    main()
