#!/usr/bin/env python3
"""Mariana Bara, *Dictsiunarlu ti cathi dzuuâ* (2024), Aromanian with Romanian, English and French
meanings, as published on DIXI, "Dictsiunar xiyisitu online a limbãljei armãneascã",
http://www.dixionline.net/ .

    raw/scrape-dixionline/bara-2024-XX.html   the site's search, restricted to this dictionary
        ("Dict_Sursa=DictTiCathiDzuua", "Dit ahurhitã" = headwords beginning with ...), one page per
        initial letter a–z (XX = the letter's hex code), all hits on one page; fetched 2026-12-20.

Each hit:  <h2>headword[, variant]</h2> RO: ... EN: ... FR: ... Et: ... Context: ...
Rows: every headword (variants after a comma are headwords too; syllable breaks "[du-ri]" dropped,
optional letters written out: ci(u)lduescu -> ciulduescu) with each meaning in each
language; meanings are split at ";" (a comma list stays one meaning). gloss_lang ro / en / fr.
The site's test entry "aaaa1" (rom / e1 / f1) is left out.

    python3 parse_bara-2024-dixi.py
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
OUT = os.path.join(HERE, "bara-2024-dixi.tsv")

ITEM = re.compile(r'<h2><a [^>]*>(?P<hw>.*?)</a></h2>.*?RO:\s*<span class="highlight_ro">(?P<ro>.*?)</span>'
                  r'.*?EN:\s*<span class="highlight_eng">(?P<en>.*?)</span>'
                  r'.*?FR:\s*<span class="highlight_fran">(?P<fr>.*?)</span>', re.S)


def text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s)).strip()


def main():
    rows, n_ent, seen = [], 0, set()
    for path in sorted(glob.glob(os.path.join(RAW, "bara-2024-*.html"))):
        page = open(path, encoding="utf-8").read()
        for m in ITEM.finditer(page):
            key = (m.group("hw"), m.group("ro"), m.group("en"), m.group("fr"))
            if key in seen:
                continue
            seen.add(key)
            hw = text(m.group("hw"))
            if not hw or re.fullmatch(r"a+\d*", hw) and hw != "a":
                continue
            n_ent += 1
            hw = re.sub(r"\[[^\]]*\]", "", hw)                  # syllable breaks: duri [du-ri]
            if hw.isupper():
                continue                                         # the site's own title
            pos = ""
            pm = re.search(r"\s((?:(?:adj|adv|pron|prep|conj|interj|vb|s\.\s?[fmn]|num)\.[;,]?\s*)+)$", hw)
            if pm:
                pos = {"adj": "adj", "adv": "adv", "pron": "pron", "prep": "prep", "conj": "conj",
                       "interj": "other", "vb": "verb", "s": "noun", "num": "num"}.get(pm.group(1).split(".")[0], "")
                hw = hw[:pm.start()]
            hw = re.sub(r"\s+\d+$|\s+etc\.$", "", hw)                # homonym numbers: dorŭ 1
            heads = []
            for h in re.split(r"[,;]", hw):
                h = re.sub(r"\s+(?:adj|adv|pron|prep|conj|interj|vb|pl|sg|s\.\s?[fmn]|num)\.?$", "", h.strip())
                h = re.sub(r"\s+\S*-\S*$", "", h)                  # syllabified repeat: halcã́ hal-că
                h = re.sub(r"\s+(?=ŭ$)", "", h.replace("(", "").replace(")", "").strip())
                if h and not re.fullmatch(r"(?:adj|adv|pron|prep|conj|interj|vb|pl|num)\.?", h):
                    heads.append(h)
            for lang in ("ro", "en", "fr"):
                for g in re.split(r";", text(m.group(lang))):
                    g = g.strip(" .,")
                    if not re.search(r"[^\W\d_]", g):
                        continue
                    for h in heads:
                        rows.append((h, g, lang, pos))
    rows = sorted(set(rows), key=lambda r: (r[0].lower(), r[0], r[2], r[1]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    by = {l: sum(r[2] == l for r in rows) for l in ("ro", "en", "fr")}
    print(f"{n_ent} entries; {len(rows)} rows ({by}), {len({r[0] for r in rows})} headwords -> "
          f"{os.path.basename(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
