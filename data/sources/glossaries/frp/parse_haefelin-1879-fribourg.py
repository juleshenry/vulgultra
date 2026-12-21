#!/usr/bin/env python3
"""Haefelin 1879, Les patois romans du canton de Fribourg: its Glossaire -> table.

Source: F. Haefelin, *Les patois romans du canton de Fribourg. Grammaire, choix de poésies
populaires, glossaire*, Leipzig, 1879, sixth part "Glossaire". archive.org item
`lespatoisromansd00haefuoft`, OCR text raw/lespatoisromansd00haefuoft_djvu.txt
(https://archive.org/download/lespatoisromansd00haefuoft/lespatoisromansd00haefuoft_djvu.txt).

Glossary lines read `pûretâ 2, pauvreté` or `pûre-o, -a 3, pauvre`: Fribourg patois word,
endings, the dialect group (1 Broye, 2 Gruyère/Sarine, 3 Veveyse/Glâne as the book numbers
them), a comma, the French. Rows: the headword (endings after `-` cut), gloss = the French up
to `;`. Lines without a comma, with the braces the OCR makes of the book's grouping brackets,
or whose headword holds OCR debris (`Q`, `]`, `^`, `{`, digits) are skipped; cross-references
(`v. prandre`) too. archive.org's OCR misreads the book's special letters (`Q` for its open o,
`])` for `p`) and merges the columns, so on it alone the sample read was under 85 %.

Second reading: Tesseract 5 (fra, psm 3) of the scan raw/lespatoisromansd00haefuoft.pdf,
raw/haefelin-1879_tesseract-fra.txt (`ocr_tesseract.py raw/lespatoisromansd00haefuoft.pdf
raw/haefelin-1879_tesseract-fra.txt 3`), which keeps one article per line (`mond-u 1, 2, -o 3,
monde`). haefelin-1879-fribourg.tsv holds the articles of that reading whose headword the
archive.org reading also has and whose gloss is all French word forms (fr_50k + Wiktionary's
French forms); haefelin-1879-fribourg.doubtful.tsv holds every other row of either reading.

    python3 parse_haefelin-1879-fribourg.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "lespatoisromansd00haefuoft_djvu.txt"
TESS = HERE / "raw" / "haefelin-1879_tesseract-fra.txt"   # Tesseract 5 fra psm 3 of raw/lespatoisromansd00haefuoft.pdf
OUT = HERE / "haefelin-1879-fribourg.tsv"
OUT_DOUBT = HERE / "haefelin-1879-fribourg.doubtful.tsv"
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)
LINE = re.compile(r"^(?P<head>[a-zà-ÿ'’][a-zà-ÿ'’ \-]{0,30}?)(?:\s*,?\s*-[a-zà-ÿ]{1,5})*(?:\s+\(\w+\))?\s*(?:\d(?:\s*\(\d+\))?(?:\s*,\s*\d\b)*)?\s*,\s*(?:s\.\s*[mf]\.\s*,\s*)?(?P<gloss>[^;]+)")


def rows_of(text: str, start_mark: str) -> list[tuple[str, str]]:
    start = text.find("Glossaire.", text.find(start_mark))
    stop = text.find("\nIndex.", start)
    rows, seen = [], set()
    for raw in text[start:stop].split("\n"):
        line = " ".join(raw.split())
        if not line or "," not in line or re.search(r"[{}\]\[)(]\s*$|^\W", line):
            continue
        # the OCR merges two columns on some lines: keep the first article only
        m = LINE.match(line)
        if not m:
            continue
        head = re.sub(r"-[a-zà-ÿ]{1,5}$", "", m.group("head").strip())
        gloss = " ".join(m.group("gloss").split()).strip(" .,")
        if re.search(r"[A-Z\]\^{}0-9|]", head) or len(head) < 2:
            continue
        if not gloss or gloss.startswith(("v. ", "voir")) or re.search(r"[\]\^{}|]", gloss) or len(gloss) > 80:
            continue
        gloss = re.split(r"\s{2,}|\s\d\s", gloss)[0]
        head, gloss = unicodedata.normalize("NFC", head), unicodedata.normalize("NFC", gloss)
        if (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((head, gloss))
    return rows


# a line of the Tesseract reading: `mond-u 1, 2, -o 3, monde` or `abordä 3, aborder`: headword,
# then endings and dialect-group numbers, then the French
TESS_LINE = re.compile(r"^(?P<head>[a-zà-ÿ'’][a-zà-ÿ'’ -]{0,30}?)(?P<meta>(?:\s*,?\s*(?:\d(?:\s*\(\d+\))?|-[a-zà-ÿ.]{1,6}|\([a-zà-ÿ]{1,6}\)))+)"
                       r"\s*,\s*(?P<gloss>[^;]+)")


def tess_rows(text: str) -> list[tuple[str, str]]:
    start = text.find("Glossaire.", text.find("Sixième Partie"))
    stop = text.find("\nIndex.", start)
    rows, seen = [], set()
    for raw in text[start:stop].split("\n"):
        line = " ".join(raw.split())
        m = TESS_LINE.match(line)
        if not m or not re.search(r"\d", m.group("meta")):
            continue
        head = re.sub(r"-[a-zà-ÿ]{1,5}$", "", m.group("head").strip())
        gloss = re.split(r"\s\d\b|\(", m.group("gloss"))[0].strip(" .,")
        gloss = re.sub(r"^(?:(?:pl|s\.\s*[mf]|adj|adv|v|f|m)\.?\s*,\s*)+", "", gloss).strip(" .,")   # `pl, reins`
        gloss = re.sub(r"(?:,\s*\S+\s+[mf]|\s+-)$", "", gloss).strip(" .,")      # `garnir, garni m.`, `cabaret -`
        if len(head.split()) > 2 or re.search(r"\b(?:de|une|un|à|vant|le|la)\b", head):
            continue                                       # running text, not a headword
        if len(head) < 2 or re.search(r"[A-Z0-9]", head) or not gloss or re.match(r"(?:v\.|voir|id\b|-)", gloss) \
                or len(gloss) > 80:
            continue
        head, gloss = unicodedata.normalize("NFC", head), unicodedata.normalize("NFC", gloss)
        if (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((head, gloss))
    return rows


def main():
    djvu = TXT.read_text(encoding="utf-8")
    djvu_rows = rows_of(djvu, "Sixième  Partie")
    if TESS.exists():
        tess = TESS.read_text(encoding="utf-8")
        primary = tess_rows(tess)
        witness = {h for h, _ in djvu_rows} | set(re.findall(r"[a-zà-ÿ'’-]+", unicodedata.normalize("NFC", djvu)))
    else:
        primary, witness = [], set()
    good, doubt, seen = [], [], set()
    for head, gloss in primary + djvu_rows:
        if (head, gloss) in seen:
            continue
        seen.add((head, gloss))
        words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " "))
        ok = (head, gloss) in set(primary) and head in witness and words \
            and all(w in FRENCH or len(w) <= 2 for w in words)
        (good if ok else doubt).append((head, gloss))
    for path, rows in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as out:
            out.write("headword\tgloss\tgloss_lang\tpos\n")
            for head, gloss in rows:
                out.write(f"{head}\t{gloss}\tfr\t\n")
        print(f"{path.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
