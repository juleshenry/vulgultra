#!/usr/bin/env python3
"""Second OCR of Lecomte, Le parler dolois (1910), glossary pages, with Tesseract.

archive.org's text layer (raw/leparlerdolois00lecouoft_djvu.txt) misreads many
glosses ("enlunnoir", "poinuics tombées avant iiinliirité"). This script makes
a fresh reading of PDF pages 47-220 (the glossary, "Abaisse" to "Zigzag") of
raw/leparlerdolois00lecouoft.pdf (archive.org, 300 ppi scans): rasterised at
300 dpi, Tesseract 5 with the French model (tessdata_best fra.traineddata in
../north-italy-tools/tessdata/), --psm 6 (single column). One text file, a form
feed and "=== page N ===" line per PDF page.

    python3 ocr_lecomte-1910-dol.py      # writes ocr/lecomte-1910_tesseract-fra.txt
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "leparlerdolois00lecouoft.pdf"
OUT = HERE / "ocr" / "lecomte-1910_tesseract-fra.txt"
TESSDATA = HERE.parent / "north-italy-tools" / "tessdata"
FIRST, LAST, DPI, WORKERS = 47, 220, 300, 6


def ocr_page(page: int, tmp: str) -> str:
    stem = Path(tmp) / f"p{page:04d}"
    subprocess.run(["pdftoppm", "-r", str(DPI), "-gray", "-png", "-f", str(page), "-l", str(page),
                    "-singlefile", str(PDF), str(stem)], check=True)
    text = subprocess.run(["tesseract", f"{stem}.png", "stdout", "--tessdata-dir", str(TESSDATA),
                           "-l", "fra", "--psm", "6"],
                          capture_output=True, text=True, env=dict(os.environ, OMP_THREAD_LIMIT="1")).stdout
    Path(f"{stem}.png").unlink(missing_ok=True)
    return text


def main() -> None:
    OUT.parent.mkdir(exist_ok=True)
    pages = list(range(FIRST, LAST + 1))
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(WORKERS) as pool:
        texts = list(pool.map(lambda page: ocr_page(page, tmp), pages))
    with OUT.open("w", encoding="utf-8") as out:
        for page, text in zip(pages, texts):
            out.write(f"\f=== page {page} ===\n{text}\n")
    print(f"{OUT.relative_to(HERE)}: {len(pages)} pages")


if __name__ == "__main__":
    main()
