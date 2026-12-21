#!/usr/bin/env python3
""""Dictsiunar Armãn-Romãn", Aromanian -> Romanian word list "andreadziri textu Oani Nicolae, dupu
T. Papahagi" (Oani Nicolae's text after T. Papahagi, *Dicționarul dialectului aromân*, 1974), as
published on DIXI, http://www.dixionline.net/ (database dates 2014).

    raw/scrape-dixionline/nicolae-armanroman-XX.html   the site's search restricted to this list
        ("Dict_Sursa=Armãn-Romãn", "Dit ahurhitã"), one page per initial letter a–z (XX = hex code),
        all hits on one page; fetched 2026-12-20.

Each hit:  <h2>lemma[, other forms]</h2> RO: meaning[, v][, a se][ - label]
Rows: the first form (the lemma; the others are mostly the verb's infinitive and participle) with
the Romanian meaning. ", v" marks a verb (pos = verb; the marker is dropped, ", v, a se" becomes
"a se ..."); trailing labels " - fig" are dropped.

    python3 parse_nicolae-2014-dixi.py
"""
import csv
import glob
import html
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "scrape-dixionline")
OUT = os.path.join(HERE, "nicolae-2014-dixi.tsv")
ITEM = re.compile(r'<h2><a [^>]*>(?P<hw>.*?)</a></h2>.*?RO:\s*<span class="highlight_ro">(?P<ro>.*?)</span>', re.S)


def text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s)).strip()


def main():
    rows, n = [], 0
    for path in sorted(glob.glob(os.path.join(RAW, "nicolae-armanroman-*.html"))):
        for m in ITEM.finditer(open(path, encoding="utf-8").read()):
            hw = text(m.group("hw")).split(",")[0].strip()
            ro = text(m.group("ro"))
            if not hw or hw.isupper() or not ro:
                continue
            n += 1
            pos = ""
            g = re.sub(r"\s+-\s+(?:fig|pop|rar|arh|ref)\.?$", "", ro)
            mv = re.match(r"(.*?),\s*v(?:\s+ref)?(?:\s*-\s*fig)?(?:,\s*(a se|a-și|a-şi))?\s*$", g)
            if mv:
                pos = "verb"
                g = (mv.group(2) + " " if mv.group(2) else "") + mv.group(1)
            g = g.strip(" ,.;")
            if re.search(r"[^\W\d_]", g):
                rows.append((hw, g, "ro", pos))
    rows = sorted(set(rows), key=lambda r: (r[0].lower(), r[0], r[1]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(f"{n} entries; {len(rows)} rows, {len({r[0] for r in rows})} headwords -> {os.path.basename(OUT)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
