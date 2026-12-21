#!/usr/bin/env python3
"""J. Condò, *Vocabulari aranés* (1915), in the Institut d'Estudis Aranesi's 2016 extract in normative
spelling → headword–gloss table (Aranese, Catalan glosses).

Input: `raw/iea_vocabulari-interior.pdf`, *Vocabulari aranés. Extrèt deth Vocabulari aranés de Jusèp
Condò, adaptat ara grafia normativa*, Institut d'Estudis Aranesi–Acadèmia aranesa dera lengua
occitana, 2016 (born-digital, InDesign). Condò published the vocabulary in the *Butlletí de
Dialectologia Catalana* 3 (1915), mainly the speech of Salardú, with Catalan glosses; the IEA
rewrote the headwords in today's spelling and kept the glosses.

Pages 7-62 are two columns of entries with a hanging indent:

    amortar, v.: apagar el foc, el
       llum, etc.

Words are read with `pdftotext -bbox` and put into a column by the page's gutter (the widest x
band in the middle of the page that no word covers), then into lines by y; a line that starts at
the column's left edge starts an entry, an indented one continues it. Footnotes (smaller type at
the foot) and running heads are left out; footnote numbers on headwords (`annada5`) are dropped.
An entry is `head[, head2], pos: gloss; gloss.` The gloss text is split at `;` (and at `,` between short synonyms), examples
(`ex.: ...`) and parentheses are dropped, and `vid.: X` cross-references take X's glosses.

    python3 data/sources/glossaries/gsc/parse_condo-1915-vocabulari.py
"""

from __future__ import annotations

import csv
import html
import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "iea_vocabulari-interior.pdf"
FIRST, LAST = 7, 62
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)
POS = r"(?:m|f|v|adj|adv|interj|pron|prep|conj|loc|m\. i f|m\. pl|f\. pl|pl|vid|art|num|v\. pron|v\. r)"
ENTRY = re.compile(r"^(?P<head>[^,:]+?(?:, [^,:.]+?)?)\s*,\s*(?P<pos>[a-zà-ú. ]{1,14}?)\s*:\s*(?P<gloss>.*)$")


def words_by_page():
    out = subprocess.run(["pdftotext", "-f", str(FIRST), "-l", str(LAST), "-bbox", str(PDF), "-"],
                         capture_output=True, check=True).stdout.decode("utf-8")
    for w, h, body in PAGE.findall(out):
        words = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in WORD.findall(body)]
        yield float(w), float(h), words


def gutter(width, words):
    lo, hi = int(width * 0.3), int(width * 0.7)
    covered = [False] * (hi - lo)
    for x0, _, x1, _, _ in words:
        for x in range(max(lo, int(x0)), min(hi, int(x1) + 1)):
            covered[x - lo] = True
    best, run, start = (0, width / 2), 0, None
    for i, c in enumerate(covered + [True]):
        if not c:
            if start is None:
                start = i
            run += 1
        else:
            if start is not None and run > best[0]:
                best = (run, lo + start + run / 2)
            start, run = None, 0
    return best[1]


def lines(words):
    rows = {}
    for x0, y0, x1, y1, t in words:
        key = round((y0 + y1) / 2 / 3)
        rows.setdefault(key, []).append((x0, y1 - y0, t))
    for key in sorted(rows):
        ws = sorted(rows[key])
        yield ws[0][0], max(h for _, h, _ in ws), " ".join(t for _, _, t in ws)


def entries():
    out = []
    for width, height, words in words_by_page():
        body = [w for w in words if w[1] > 70]  # drop the running head
        if not body:
            continue
        g = gutter(width, body)
        for col in ([w for w in body if w[2] <= g], [w for w in body if w[0] >= g]):
            ls = list(lines(col))
            if not ls:
                continue
            size = sorted(h for _, h, _ in ls)[len(ls) // 2]
            ls = [l for l in ls if l[1] >= size * 0.85 and not re.fullmatch(r"\d+", l[2])]  # footnotes, page numbers
            if not ls:
                continue
            left = min(x for x, _, _ in ls)
            for x, _, text in ls:
                if x < left + 3 or not out:
                    out.append(text)
                else:
                    out[-1] = out[-1][:-1] + text if out[-1].endswith("-") and not out[-1].endswith(" -") else out[-1] + " " + text
    return out


def split_glosses(text: str) -> list[str]:
    """Split at `;`. A part ending in `etc.` is a list of objects: one gloss without the `etc.`.
    Otherwise split it at `,` if every piece is a word or three (synonyms), else keep its first
    piece (the core of a description: `barana de fusta o ferro, de balcó, escala`)."""
    text = re.split(r"\bex\.\s*:|\bExpr\.|\bLoc\.", text)[0]
    text = re.sub(r"\([^)]*\)", " ", text)
    out = []
    for part in text.split(";"):
        part = re.sub(r"\s+", " ", part).strip(" .,")
        if not part or ":" in part:
            continue
        if re.search(r",?\s*etc$", part):
            pieces = [re.sub(r",?\s*etc$", "", part).strip(" ,")]
        else:
            pieces = [x.strip(" .") for x in part.split(",") if x.strip(" .")]
            if any(len(x.split()) > 3 for x in pieces):
                pieces = pieces[:1]
        for g in pieces:
            if g and g != "etc" and re.search(r"[^\W\d_]", g) and len(g.split()) <= 10:
                out.append(g)
    return out


def main() -> None:
    parsed, by_head = [], {}
    for e in entries():
        e = unicodedata.normalize("NFC", re.sub(r"\s+", " ", e).replace(" ,", ",")).strip()
        e = re.sub(r"(?<=[^\W\d_])\d+(?=[, ])", "", e, count=2)  # footnote numbers on the head
        m = ENTRY.match(e)
        if not m:
            continue
        heads = [h.strip() for h in m.group("head").split(",") if h.strip()]
        pos = m.group("pos").strip()
        gloss = m.group("gloss").strip()
        if pos.startswith("vid"):
            parsed.append((heads, "", [], gloss.strip(" .").split(",")[0].strip()))
            continue
        gl = split_glosses(gloss)
        parsed.append((heads, pos, gl, None))
        for h in heads:
            by_head.setdefault(h, (pos, gl))
    rows, seen = [], set()
    for heads, pos, gl, xref in parsed:
        if xref:
            pos, gl = by_head.get(xref, ("", []))
        for h in heads:
            if not re.fullmatch(r"[a-zà-úïüç·'’ -]+!?", h):
                continue
            for g in gl:
                if (h, g) not in seen:
                    seen.add((h, g))
                    rows.append((h, g, "ca", pos))
    with (HERE / "condo-1915-vocabulari.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(len(parsed), "entries;", len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
