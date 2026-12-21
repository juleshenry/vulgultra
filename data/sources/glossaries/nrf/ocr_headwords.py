#!/usr/bin/env python3
"""Second reading of the headwords of a dictionary set in small capitals.

Tesseract reads small capitals as a jumble of upper and lower case
(`ABÂMIR` -> `Asauin`). This script finds, on each page, the lines that start
an entry (first word at the left edge of its column, starting with a capital),
crops the words up to the first comma (at most three words), and reads that
crop again as a single line with the character set limited to capitals,
accented capitals and the signs a headword uses. Output, one row per entry:
`page<TAB>entry text (its first line and the lines that follow it, up to the
next entry, in Tesseract's reading order)<TAB>capitals reading of the headword`.

Needs pdftoppm, pdfinfo and tesseract with the French model (taken from
data/sources/glossaries/north-italy-tools/tessdata/ when present).

    python3 ocr_headwords.py PDF OUT.tsv [FIRST LAST] [DPI=400]
    python3 ocr_headwords.py raw/petitdictionnai00vasngoog.pdf raw/vasnier-1862_headwords.tsv 30 93
"""
from __future__ import annotations

import csv
import io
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
CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒÆ'’-(), "


def tess(args: list[str]) -> list[str]:
    command = ["tesseract", *args]
    if (TESSDATA / "fra.traineddata").is_file():
        command[1:1] = ["--tessdata-dir", str(TESSDATA)]
    return command


def page_count(pdf: str) -> int:
    info = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


def read_page(args: tuple[str, int, str, int]) -> list[tuple[int, str, str]]:
    pdf, index, workdir, dpi = args
    stem = Path(workdir) / f"p{index:04d}"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", str(index + 1), "-l", str(index + 1),
                    "-singlefile", pdf, str(stem)], check=True)
    image = stem.with_suffix(".png")
    env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
    tsv = subprocess.run(tess([str(image), "stdout", "-l", "fra", "--psm", "3", "-c", "tessedit_create_tsv=1"]),
                         capture_output=True, text=True, env=env).stdout
    lines: dict[tuple, list[dict]] = {}
    for row in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["level"] != "5" or not row["text"].strip():
            continue
        key = (int(row["block_num"]), int(row["par_num"]), int(row["line_num"]))
        lines.setdefault(key, []).append({k: (int(row[k]) if k in ("left", "top", "width", "height") else row[k])
                                          for k in ("left", "top", "width", "height", "text")})
    # left edge of each block = the smallest x of its lines (entries start there; continuation lines too,
    # so an entry line is one whose first word is capitalised and followed by a comma within five words)
    block_left: dict[int, int] = {}
    for (block, _, _), words in lines.items():
        block_left[block] = min(block_left.get(block, 10**9), words[0]["left"])
    out = []
    from PIL import Image  # noqa: E402  (Pillow is in the venv)
    picture = Image.open(image)
    ordered = sorted(lines.items())  # Tesseract's reading order: block, paragraph, line (columns stay apart)
    starts = {}
    for n, ((block, _, _), words) in enumerate(ordered):
        first = words[0]
        if first["left"] - block_left[block] > dpi // 4 or not re.match(r"[A-ZÀ-Þ]", first["text"]):
            continue
        upto = next((i for i, w in enumerate(words[:3]) if "," in w["text"] or "." in w["text"]), None)
        if upto is not None:
            starts[n] = upto
    for n, ((block, _, _), words) in enumerate(ordered):
        if n not in starts:
            continue
        text = " ".join(w["text"] for w in words)
        for m in range(n + 1, len(ordered)):  # the entry's following lines, up to the next entry
            if m in starts:
                break
            more = " ".join(w["text"] for w in ordered[m][1])
            text = text[:-1] + more if text.endswith("-") else text + " " + more
        chosen = words[:starts[n] + 1]
        x0 = min(w["left"] for w in chosen) - 6
        y0 = min(w["top"] for w in chosen) - 8
        x1 = max(w["left"] + w["width"] for w in chosen) + 6
        y1 = max(w["top"] + w["height"] for w in chosen) + 8
        crop = stem.parent / f"{stem.name}_{n}.png"
        picture.crop((max(x0, 0), max(y0, 0), x1, y1)).save(crop)
        caps = subprocess.run(tess([str(crop), "stdout", "-l", "fra", "--psm", "7",
                                    "-c", f"tessedit_char_whitelist={CAPS}"]),
                              capture_output=True, text=True, env=env).stdout.strip()
        crop.unlink(missing_ok=True)
        out.append((index, text, caps))
    image.unlink(missing_ok=True)
    return out


def main() -> None:
    pdf, out = sys.argv[1], Path(sys.argv[2])
    count = page_count(pdf)
    first, last = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, count - 1)
    dpi = int(sys.argv[5]) if len(sys.argv) > 5 else 400
    with tempfile.TemporaryDirectory() as workdir, ThreadPoolExecutor(WORKERS) as pool:
        pages = list(pool.map(read_page, [(pdf, i, workdir, dpi) for i in range(first, last + 1)]))
    with out.open("w", encoding="utf-8") as handle:
        handle.write("page\tline\tcaps\n")
        for rows in pages:
            for index, line, caps in rows:
                handle.write(f"{index}\t{line.replace(chr(9), ' ')}\t{caps.replace(chr(9), ' ')}\n")
    print(f"{out}: {sum(len(p) for p in pages)} entry lines from {last - first + 1} pages")


if __name__ == "__main__":
    main()
