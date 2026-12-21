#!/usr/bin/env python3
"""Second OCR witness for A. Traina, *Nuovo vocabolario siciliano-italiano* (Palermo 1868).

archive.org's own OCR of the scan (`raw/traina-1868_bub_gb_g3hRYCA1qyYC_djvu.txt`) misreads about
one headword in five (`Eeciìdlu`, `Sbnscinmentu`). This script reads every page again with
Tesseract 5 (`ita` model from tessdata_best, in `../north-italy-tools/tessdata/`), from the
archive.org PDF rendered at 300 dpi, page segmentation 3 (columns found automatically), and writes
`ocr/traina-1868_tesseract-ita/p{page:04d}.txt`. The parser keeps a headword only where the two
readings agree. Pages already read are skipped.

    python3 data/sources/glossaries/scn/ocr_traina-1868.py [workers]
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "traina-1868_bub_gb_g3hRYCA1qyYC.pdf"
OUT = HERE / "ocr" / "traina-1868_tesseract-ita"
TESSDATA = HERE.parent / "north-italy-tools" / "tessdata"


def pages() -> int:
    info = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True, check=True).stdout
    return int(next(l.split()[-1] for l in info.splitlines() if l.startswith("Pages:")))


def read(page: int) -> str:
    target = OUT / f"p{page:04d}.txt"
    if target.exists():
        return "skip"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "pg"
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-gray", "-png",
                        "-singlefile", str(PDF), str(base)], check=True)
        subprocess.run(["tesseract", str(base) + ".png", str(base), "-l", "ita", "--psm", "3",
                        "--tessdata-dir", str(TESSDATA)], check=True, capture_output=True,
                       env={**os.environ, "OMP_THREAD_LIMIT": "1"})  # one thread each: the workers run side by side
        text = (Path(str(base) + ".txt")).read_text(encoding="utf-8")
    tmp_target = target.with_suffix(".part")
    tmp_target.write_text(text, encoding="utf-8")
    tmp_target.replace(target)
    return "done"


def main() -> None:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    OUT.mkdir(parents=True, exist_ok=True)
    n = pages()
    done = 0
    with ThreadPoolExecutor(workers) as ex:
        for i, r in enumerate(ex.map(read, range(1, n + 1)), 1):
            done += r == "done"
            if i % 50 == 0:
                print(i, "/", n, "read now", done, flush=True)
    print("FINISHED", n, flush=True)


if __name__ == "__main__":
    main()
