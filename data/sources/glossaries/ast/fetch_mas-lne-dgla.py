#!/usr/bin/env python3
"""Fetch the Diccionario General de la Lengua Asturiana (X. Ll. García Arias) as it is
served at https://mas.lne.es/diccionario/ into raw/scrape-mas.lne.es-dgla/.

The site's string search ("Buscar por cadena de caracteres") with a single space as the
query lists every entry, 20 database rows to a page, each with its variants and its
numbered Spanish senses (and the place or source abbreviation of each). Pages are saved
gzipped and untouched as page-NNNNN.html.gz. Already saved pages are skipped, so the
script can be stopped and run again. One request at a time, at least 1 s apart. The list
ends at page 2255 (45,089 entries); past it the site serves pages of 11 entries already
listed, so the script stops after five pages in a row that bring no new entry.

    .venv/bin/python3 data/sources/glossaries/ast/fetch_mas-lne-dgla.py [first] [last]
"""
from __future__ import annotations

import gzip
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-mas.lne.es-dgla"
URL = "https://mas.lne.es/diccionario/buscador/{page}?q=%20&buscador=cadena"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"


def get(url: str) -> bytes:
    delay = 30
    while True:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except Exception as error:  # 429, 503, timeouts: back off and retry
            print("retry", url, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)


def main() -> None:
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    last = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
    OUT.mkdir(parents=True, exist_ok=True)
    empty, seen = 0, set()
    for page in range(first, last + 1):
        path = OUT / f"page-{page:05d}.html.gz"
        fetched = not path.exists()
        if fetched:
            body = get(URL.format(page=page))
            path.write_bytes(gzip.compress(body))
        else:
            body = gzip.decompress(path.read_bytes())
        ids = set(re.findall(rb'<li id="palabra_(\d+)"', body))
        if not ids - seen:   # past the last page the site repeats old entries, 11 to a page
            empty += 1
            if empty >= 5:
                print("five pages in a row with no new entry: stop at", page, flush=True)
                break
        else:
            empty = 0
        seen |= ids
        if not fetched:
            continue
        if page % 100 == 0:
            print(page, flush=True)
        time.sleep(1.0)


if __name__ == "__main__":
    main()
