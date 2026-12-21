#!/usr/bin/env python3
"""Fetch the Friulian-to-Italian list of ARLeF's SuperDizionari, every page.

SuperDizionari (https://superdizionari.arlef.it, ARLeF, Agjenzie Regjonâl pe Lenghe
Furlane) serves the Grant Dizionari Bilengâl Talian-Furlan (GDBtf). Its search, run from
Friulian (`language=fr`) with the wildcard term `*`, lists every Friulian word or phrase of
the dictionary in alphabetical order, each followed by links to the Italian lemmas it
translates. The list is paged (`page=1..N`). Each page is stored untouched, gzipped, as
raw/scrape-superdizionari/lista_fr_{page:04d}.html.gz. No login is involved.

    python3 fetch_superdizionari.py
"""
from __future__ import annotations

import gzip
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-superdizionari"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
URL = "https://superdizionari.arlef.it/lista?term=%2A&language=fr&gui=fur&page={page}"
last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(8):
        wait = 1.2 - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code in (429, 500, 502, 503, 504):
                time.sleep(30 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gave up on {url}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    page, last_page = 1, None
    while last_page is None or page <= last_page:
        path = OUT / f"lista_fr_{page:04d}.html.gz"
        if path.exists():
            body = gzip.decompress(path.read_bytes())
        else:
            body = get(URL.format(page=page))
            path.write_bytes(gzip.compress(body))
        pages = [int(n) for n in re.findall(rb"language=fr&amp;gui=fur&amp;page=(\d+)", body)]
        last_page = max(pages + [page, last_page or 0])
        if page % 50 == 0:
            print(page, "of", last_page, flush=True)
        page += 1


if __name__ == "__main__":
    main()
