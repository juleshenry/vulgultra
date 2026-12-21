#!/usr/bin/env python3
"""Our own OCR of A. Glavina's "Vocabular" (Istro-Romanian -> Romanian) in *Calindaru lu Rumeri din
Istrie* (1905), pp. 68–78, a scan without a text layer.

    in:  raw/glavina_1905_vocabular/glavina_1905_vocabular.pdf
         (https://www.istrianet.org/istria/illustri/glavina/works/1905_calindaru/068-vocabular.pdf)
    out: raw/glavina_1905_vocabular/glavina_1905_tesseract.tsv   Tesseract's word table for every
         page (column "page" added), so the parser can see each line's indent

Pages rendered at 400 dpi (grey), Tesseract 5, tessdata_best `ron`, --psm 3 (automatic layout, so the two columns stay apart), TSV output.
    TESSDATA=/path/to/tessdata .venv/bin/python3 ocr_glavina-1905.py
"""
import os
import subprocess
import tempfile

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "raw", "glavina_1905_vocabular")
PDF = os.path.join(DIR, "glavina_1905_vocabular.pdf")
OUT = os.path.join(DIR, "glavina_1905_tesseract.tsv")


def main():
    doc = pymupdf.open(PDF)
    with open(OUT, "w", encoding="utf-8") as out, tempfile.TemporaryDirectory() as tmp:
        for pno in range(len(doc)):
            png = os.path.join(tmp, "p.png")
            doc[pno].get_pixmap(dpi=400, colorspace=pymupdf.csGRAY).save(png)
            tsv = subprocess.run(["tesseract", png, "-", "--tessdata-dir", os.environ["TESSDATA"], "-l", "ron",
                                  "--psm", "3", "tsv"], capture_output=True, text=True, check=True).stdout
            lines = tsv.rstrip("\n").split("\n")
            if pno == 0:
                out.write("page\t" + lines[0] + "\n")
            for ln in lines[1:]:
                out.write(f"{pno + 1}\t{ln}\n")


if __name__ == "__main__":
    main()
