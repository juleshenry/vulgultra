#!/usr/bin/env python3
"""Fetch every entry page of DEIZE, the Conseggio's Italian-Genoese dictionary.

DEIZE (Diçionäio elettrònico italian-zeneise, Conseggio pe-o patrimònio linguistico ligure,
https://conseggio-ligure.org/dicionaio/deize/, also served at conseggio.pages.dev) is a static
site: one page per Italian lemma, listing its senses, the Genoese equivalents with IPA, examples
and the Genoese inflection. The site's sitemap lists every page. raw/scrape-deize/sitemap.xml
keeps the sitemap as fetched; each entry page is stored untouched, gzipped, as
raw/scrape-deize/pages/{percent-encoded name}_{hash}.html.gz (the hash keeps names that differ
only in case apart on a case-blind disk). The run resumes where it stopped. No login.

    python3 fetch_deize.py
"""
from __future__ import annotations

import gzip
import hashlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-deize"
SITEMAP = "https://conseggio-ligure.org/sitemap.xml"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(8):
        wait = 1.0 - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        try:
            request = urllib.request.Request(urllib.parse.quote(url, safe=":/%?=&#"), headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code in (429, 500, 502, 503, 504):
                time.sleep(30 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gave up on {url}")


def page_path(url: str) -> Path:
    name = url.rstrip("/").rsplit("/", 1)[1]
    digest = hashlib.sha1(name.encode("utf-8")).hexdigest()[:8]
    return OUT / "pages" / f"{urllib.parse.quote(urllib.parse.unquote(name), safe='')[:150]}_{digest}.html.gz"


def main() -> None:
    (OUT / "pages").mkdir(parents=True, exist_ok=True)
    sitemap = OUT / "sitemap.xml"
    if not sitemap.exists():
        sitemap.write_bytes(get(SITEMAP))
    urls = [url for url in re.findall(r"<loc>([^<]+)</loc>", sitemap.read_text(encoding="utf-8"))
            if "/dicionaio/deize/" in url]
    done = 0
    for url in urls:
        path = page_path(url)
        if not path.exists():
            try:
                path.write_bytes(gzip.compress(get(url)))
            except urllib.error.HTTPError as error:
                print("skip", error.code, url, flush=True)
                continue
        done += 1
        if done % 500 == 0:
            print(done, "of", len(urls), flush=True)
    print(done, "of", len(urls), "done", flush=True)


if __name__ == "__main__":
    main()
