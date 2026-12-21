#!/usr/bin/env python3
"""Fetch every Piedmontese-Italian entry page of piemonteis.com (Grande Dizionario Piemontese).

piemonteis.com (Olivetti Media Communication, "Grande Dizionario Piemontese a cura di Enrico
Olivetti") shows one Piedmontese lemma a page, dizionario-piemontese-italiano.php?lemma={ID}:
the lemma, its pronunciation in IPA, its part of speech and its Italian equivalents. The
site's sitemap index lists one sitemap per initial (sitemaps/sitemap-PIE-{A..Z}.xml) with every
lemma page. raw/scrape-piemonteis/sitemaps/ keeps the sitemaps as fetched; each entry page is
stored untouched, gzipped, as raw/scrape-piemonteis/pages/{ID}.html.gz. robots.txt allows
everything; no login. The run resumes where it stopped.

    python3 fetch_piemonteis.py
"""
from __future__ import annotations

import gzip
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-piemonteis"
INDEX = "https://www.piemonteis.com/sitemap.xml"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(8):
        wait = 1.0 - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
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


def cached(path: Path, url: str) -> bytes:
    if not path.exists():
        path.write_bytes(get(url))
    return path.read_bytes()


def main() -> None:
    (OUT / "sitemaps").mkdir(parents=True, exist_ok=True)
    (OUT / "pages").mkdir(parents=True, exist_ok=True)
    index = cached(OUT / "sitemaps" / "sitemap.xml", INDEX).decode("utf-8")
    urls = []
    for sitemap in re.findall(r"<loc>([^<]*sitemap-PIE-[A-Z]\.xml)</loc>", index):
        body = cached(OUT / "sitemaps" / sitemap.rsplit("/", 1)[1], sitemap).decode("utf-8")
        urls += re.findall(r"<loc>([^<]*dizionario-piemontese-italiano\.php\?lemma=[^<]+)</loc>", body)
    print(len(urls), "lemma pages", flush=True)
    for number, url in enumerate(urls, 1):
        lemma = url.rsplit("=", 1)[1]
        path = OUT / "pages" / f"{lemma}.html.gz"
        if not path.exists():
            try:
                path.write_bytes(gzip.compress(get(url)))
            except urllib.error.HTTPError as error:
                print("skip", error.code, url, flush=True)
        if number % 500 == 0:
            print(number, "of", len(urls), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
