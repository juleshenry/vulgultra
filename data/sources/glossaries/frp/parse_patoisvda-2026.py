#!/usr/bin/env python3
"""patoisvda.org per-commune dictionaries (Valdôtain Francoprovençal) -> headword-gloss table.

Source: Guichet linguistique / Bureau régional pour l'ethnologie et la linguistique (BREL),
Région autonome Vallée d'Aoste, "Dictionnaires par communes",
https://www.patoisvda.org/dictionnaires-par-communes/ : a simplified dictionary of about
1,800 frequent lemmas recorded in each of the 71 Francoprovençal communes of the Aosta
Valley (more for some), in the Guichet spelling, with French and Italian equivalents and a
part of speech. Scraped 2026-12-20 by scratch crawl_patoisvda.py: every listing page
`/dictionnaires-par-communes/{commune}_{letter}[_{n}]/` saved gzipped, untouched, in
raw/scrape-patoisvda/ (robots.txt disallows only the single-entry pages, not fetched).

Each card: headword (h4 link), part of speech (badge), `Français: ...`, `Italien: ...`.
Rows: headword with its French gloss (gloss_lang fr) and with its Italian gloss (it); the
same word recorded in several communes gives one row per gloss. Headwords and glosses are
kept as the site gives them (HTML entities decoded).

    python3 parse_patoisvda-2026.py
"""
from __future__ import annotations

import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-patoisvda"
OUT = HERE / "patoisvda-2026.tsv"

HEAD = re.compile(r'<h4 class="card-title[^"]*">\s*<a href="/moteur-de-recherche/[^"]*">(?P<head>[^<]*)</a>')
BADGE = re.compile(r'<span class="badge[^"]*">(?P<pos>[^<]*)</span>')
META = re.compile(r'<div class="nb-sr-meta[^"]*">(?P<lang>[^:<]+):\s*<span[^>]*>(?P<text>[^<]*)</span>')
LANGS = {"Français": "fr", "Italien": "it"}


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(html.unescape(text).split()))


def main() -> None:
    rows, seen, communes = [], set(), set()
    for page in sorted(RAW.glob("*.html.gz")):
        if page.name.startswith("_"):
            continue
        with gzip.open(page, "rt", encoding="utf-8") as fh:
            text = fh.read()
        found = False
        for card in text.split("nb-card-search-results")[1:]:
            hm = HEAD.search(card)
            if not hm:
                continue
            head = clean(hm.group("head"))
            bm = BADGE.search(card)
            pos = clean(bm.group("pos")) if bm else ""
            for meta in META.finditer(card):
                lang = LANGS.get(meta.group("lang").strip())
                gloss = clean(meta.group("text"))
                if not lang or not head or not gloss or (head, gloss, lang) in seen:
                    continue
                seen.add((head, gloss, lang))
                rows.append((head, gloss, lang, pos))
                found = True
        if found:
            communes.add(page.name.rsplit("_", 2)[0] if re.search(r"_\d+\.html\.gz$", page.name) else page.name.rsplit("_", 1)[0])
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            out.write("\t".join(row) + "\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords, {len(communes)} communes")


if __name__ == "__main__":
    main()
