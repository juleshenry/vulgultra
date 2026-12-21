#!/usr/bin/env python3
"""Our own OCR of A. Byhan, "Istrorumänisches Glossar" (6. Jahresbericht des Instituts für rumänische
Sprache zu Leipzig, 1899, pp. 174–396), whose only copy online is a Google Books scan without a
text layer.

    in:  raw/byhan_1899_glossar/byhan_1899_istrorumaenisches_glossar.pdf
         (https://www.istro-romanian.com/literature/documents/1897_byhan_glossar.pdf)
    out: raw/byhan_1899_glossar/byhan_1899_tesseract.txt   one "=== page N" line, then that page's text

Each page is rendered at 400 dpi (grey) and read by Tesseract 5 with the tessdata_best models
deu+hrv (German glosses; č š ž ć of the Istro-Romanian and Croatian forms), page layout --psm 6.
Needs PyMuPDF, tesseract on the PATH, and TESSDATA pointing at a folder with deu and hrv.

    TESSDATA=/path/to/tessdata .venv/bin/python3 ocr_byhan-1899.py
"""
import os
import subprocess
import sys
import tempfile

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "raw", "byhan_1899_glossar")
PDF = os.path.join(DIR, "byhan_1899_istrorumaenisches_glossar.pdf")
OUT = os.path.join(DIR, "byhan_1899_tesseract.txt")


def main():
    tessdata = os.environ["TESSDATA"]
    doc = pymupdf.open(PDF)
    with open(OUT, "w", encoding="utf-8") as out, tempfile.TemporaryDirectory() as tmp:
        for pno in range(len(doc)):
            png = os.path.join(tmp, "p.png")
            doc[pno].get_pixmap(dpi=400, colorspace=pymupdf.csGRAY).save(png)
            txt = subprocess.run(["tesseract", png, "-", "--tessdata-dir", tessdata, "-l", "deu+hrv", "--psm", "6"],
                                 capture_output=True, text=True, check=True).stdout
            out.write(f"=== page {pno + 1}\n{txt}\n")
            out.flush()
            print(pno + 1, file=sys.stderr)


if __name__ == "__main__":
    main()
