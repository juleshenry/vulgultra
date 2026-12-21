#!/usr/bin/env python3
"""M. Puddu, *Ditzionàriu in línia de sa limba e de sa cultura sarda* → headword–gloss tables.

`raw/scrape-ditzionariu/leghe/{L}/{n:04d}.html.gz` are the site's own browse pages
(https://ditzionariu.nor-web.eu/leghe/{L}/{n}, 20 entries a page, fetched 2026-12-20 with the POST
the site's JavaScript makes). Each entry is a `wordbox`:

    <strong style="font-size: large;" >acarrigiài</strong> <em>, vrb</em> ... definition in Sardinian ...
    <span>Tradutziones</span> ... <a href="/tradutzione/frantzesu/charrier" ...>charrier</a> ...
                                  <a href="/tradutzione/italianu/carreggiare" ...>carreggiare</a> ...

The head may list several spellings (`agatàe, agatài, agatàre`: the variety forms Puddu gives
together); each is a headword. A homonym number (`adóru 1`) is dropped. Every link under
/tradutzione/{language}/ is one translation: frantzesu fr, ingresu en, ispagnolu es, italianu it,
tedescu de. About a third of the entries have translations; the others only a Sardinian
definition, which goes to a second table with gloss_lang `sc` (the definition up to its first `;`
or `:`, at most 12 words), so that the main table holds translations only.

    puddu-2026-ditzionariu.tsv              translations
    puddu-2026-ditzionariu-crossref.tsv     entries with no translation of their own that name, on
                                            their head line, another spelling of the same word or a
                                            bare cross-reference (`acalinturàdu → acaenturàu`): the
                                            translations of the entry named
    puddu-2026-ditzionariu-definitions.tsv  Sardinian definitions of entries with no translation

    python3 data/sources/glossaries/sc/parse_puddu-2026-ditzionariu.py
"""

from __future__ import annotations

import csv
import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-ditzionariu" / "leghe"
LANG = {"frantzesu": "fr", "ingresu": "en", "ispagnolu": "es", "italianu": "it", "tedescu": "de"}
BOX = re.compile(r'<div class="shadow-z-1 wordbox">(.*?)(?=<div class="shadow-z-1 wordbox">|\Z)', re.S)
HEAD = re.compile(r'<strong style="font-size: large;" >(.*?)</strong>\s*(?:<em>(.*?)</em>)?', re.S)
TRAD = re.compile(r'<a href="/tradutzione/([a-z]+)/[^"]*"[^>]*>(.*?)</a>', re.S)


def clean(s: str) -> str:
    s = html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def definition(box: str, head_end: int) -> str:
    """The Sardinian definition: the text after the `Definitzione` icon, up to the next icon."""
    k = box.find("<span>Definitzione</span></span>", head_end)
    if k < 0:
        return ""
    body = box[k + len("<span>Definitzione</span></span>"):]
    body = re.split(r'<span class="icon-preview">|</p>|<!--', body, maxsplit=1)[0]
    text = clean(re.sub(r"<em>.*?</em>", " ", body, flags=re.S))
    text = re.sub(r"^1\.\s*", "", text)
    text = re.split(r"\s*[;:]\s*|\s+2\.\s+|\s+◊\s+", text, maxsplit=1)[0].strip(" ,.")
    if not text or len(text.split()) > 12:
        return ""
    return text


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower().strip()


def head_links(box: str, head_end: int) -> list[str]:
    """Forms the head line links to (/faeddu/X before the first section icon): the other spellings
    Puddu gives for the same word, or the target of a bare cross-reference (`→ acaenturàu`)."""
    line = re.split(r'<span class="icon-preview">|</p>', box[head_end:], maxsplit=1)[0]
    links = [re.sub(r"\s+\d+$", "", clean(t)) for t in re.findall(r'<a href="/faeddu/[^"]*"[^>]*>(.*?)</a>', line, re.S)]
    return [x for x in links if x]


def main() -> None:
    parsed = []
    for path in sorted(RAW.glob("*/*.html.gz")):
        page = gzip.open(path).read().decode("utf-8", "replace")
        for box in BOX.findall(page):
            m = HEAD.search(box)
            if not m:
                continue
            heads = []
            for h in clean(m.group(1)).split(","):
                h = re.sub(r"\s+\d+$", "", h.strip())
                if h and not h[0].isupper() and re.fullmatch(r"[^\W\d_][^\W\d_'’ -]*(?:[ '’-][^\W\d_]+)*", h):
                    heads.append(h)
            pos = clean(m.group(2) or "").strip(" ,:")
            pairs = []
            for lang, text in TRAD.findall(box):
                if lang not in LANG:
                    continue
                g = clean(text).strip(" .,;")
                if g and re.search(r"[^\W\d_]", g):
                    pairs.append((g, LANG[lang]))
            parsed.append((heads, pos, pairs, head_links(box, m.end()), definition(box, m.end())))
    index: dict[str, list] = {}
    for heads, pos, pairs, links, d in parsed:
        if pairs:
            for h in heads:
                index.setdefault(fold(h), pairs)
    out = {"": [], "-crossref": [], "-definitions": []}
    seen = set()

    def add(table, h, g, lang, pos):
        if (table, h, g, lang) not in seen:
            seen.add((table, h, g, lang))
            out[table].append((h, g, lang, pos))

    for heads, pos, pairs, links, d in parsed:
        if pairs:
            for h in heads:
                for g, lang in pairs:
                    add("", h, g, lang, pos)
            continue
        borrowed = next((index[fold(x)] for x in links if fold(x) in index), None)
        if borrowed:
            for h in heads:
                for g, lang in borrowed:
                    add("-crossref", h, g, lang, pos)
        if d:
            for h in heads:
                add("-definitions", h, d, "sc", pos)
    for suffix, rows in out.items():
        name = f"puddu-2026-ditzionariu{suffix}.tsv"
        with (HERE / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            w.writerow(["headword", "gloss", "gloss_lang", "pos"])
            w.writerows(rows)
        print(name, len(rows), "rows,", len({r[0] for r in rows}), "headwords")
    print(len(parsed), "entries")


if __name__ == "__main__":
    main()
