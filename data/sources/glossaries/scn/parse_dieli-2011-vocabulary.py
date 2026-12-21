#!/usr/bin/env python3
"""Arthur V. Dieli, *Sicilian Vocabulary* (dieli.net, last revised May 2011) → headword–gloss table.

`raw/scrape-dieli/` holds the eight pages of the list as served by
http://www.dieli.net/SicilyPage/SicilianLanguage/ (fetched 2026-12-20): `SicVo*.html` (Sicilian →
Italian, English, about 19,000 rows) and `Vocab*.html` (English → Italian, Sicilian, the same pairs
sorted the other way). Each row is a table row of six cells: word, {pos}, word, {pos}, word, {pos}.
Both directions are read and the pairs united; a Sicilian cell gives one headword, with a trailing
parenthesis (`sfirruzza (dim di sferra)`) moved out of the headword. Every row gives an English
gloss and, where the Italian cell is not empty, an Italian one. The pos is the Sicilian cell's.

    python3 data/sources/glossaries/scn/parse_dieli-2011-vocabulary.py
"""

from __future__ import annotations

import csv
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-dieli"
ROW = re.compile(r"(?is)<tr[^>]*>(.*?)</tr>")
CELL = re.compile(r"(?is)<td[^>]*>(.*?)</td>")


def text(cell: str) -> str:
    cell = re.sub(r"(?is)<br\s*/?>", " ", cell)
    cell = re.sub(r"<[^>]+>", " ", cell)
    cell = html.unescape(cell).replace("\xa0", " ")
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", cell).strip())


def rows():
    for path in sorted(RAW.glob("*.html")):
        page = path.read_bytes().decode("latin-1")
        sicilian_first = path.name.startswith("SicVo")
        for row in ROW.findall(page):
            cells = [text(c) for c in CELL.findall(row)]
            if len(cells) != 6 or "- - - -" in cells[0] or "- - - -" in cells[2]:
                continue
            if sicilian_first:
                scn, scn_pos, it, _, en, _ = cells
            else:
                en, _, it, _, scn, scn_pos = cells
            yield scn, scn_pos.strip("{}"), it, en


def main() -> None:
    seen, out = set(), []
    for scn, pos, it, en in rows():
        scn = re.sub(r"\s*\([^)]*\)\s*$", "", scn).strip()
        if not scn or not re.search(r"[a-zà-ÿ]", scn, re.I) or scn.startswith("("):
            continue
        for gloss, lang in ((en, "en"), (it, "it")):
            gloss = gloss.strip()
            if not gloss or gloss in ("-", "?"):
                continue
            key = (scn, gloss, lang)
            if key in seen:
                continue
            seen.add(key)
            out.append((scn, gloss, lang, pos))
    with (HERE / "dieli-2011-vocabulary.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(out)
    print(len(out), "rows,", len({r[0] for r in out}), "headwords")


if __name__ == "__main__":
    main()
