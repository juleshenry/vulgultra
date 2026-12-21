#!/usr/bin/env python3
"""Fetch the German-Ladin dictionaries of the Istitut Ladin Micurà de Rü (micura.it), every page.

https://www.micura.it/la/dizionars/{valley}/dlplus answers a search with 20 entries a page
(German headword, its gender and part of speech, a German note, the Ladin equivalent in
`<span class='rstich'>`, its inflected forms and gender). A search with op=st ("starts
with") and one letter lists every German headword beginning with it; `skip` pages through
it. Each page is stored untouched, gzipped, as
raw/scrape-micura/{valley}/{hex of the letter}_{skip:06d}.html.gz; raw/scrape-micura/_counts.json
keeps the number of entries the site reports per letter. No login is involved.

valley: vb = Val Badia (83,582 entries reported for an empty search on 2026-12-20),
        gh = Gherdëina (67,058).

    python3 fetch_micura.py vb gh
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-micura"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
LETTERS = list("abcdefghijklmnopqrstuvwxyzäöü0123456789")
last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(8):
        wait = 1.0 - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
            last[0] = time.time()
            return body
        except urllib.error.HTTPError as error:
            last[0] = time.time()
            if error.code in (429, 500, 502, 503, 504):
                time.sleep(30 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            last[0] = time.time()
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gave up on {url}")


def main() -> None:
    counts_path = OUT / "_counts.json"
    OUT.mkdir(parents=True, exist_ok=True)
    counts = json.loads(counts_path.read_text()) if counts_path.exists() else {}
    for valley in sys.argv[1:] or ["vb", "gh"]:
        folder = OUT / valley
        folder.mkdir(parents=True, exist_ok=True)
        for letter in LETTERS:
            skip, total = 0, None
            while total is None or skip < total:
                path = folder / f"{letter.encode().hex()}_{skip:06d}.html.gz"
                if path.exists():
                    body = gzip.decompress(path.read_bytes())
                else:
                    query = urllib.parse.urlencode({"q": letter, "op": "st", "f": "", "b": "", "k": "", "g": "", "skip": skip})
                    body = get(f"https://www.micura.it/la/dizionars/{valley}/dlplus?{query}")
                    path.write_bytes(gzip.compress(body))
                found = re.search(rb"Parores ciafades: (\d+)", body)
                if not found and skip > 0:      # a broken page in the middle of a letter
                    path.unlink()
                    raise RuntimeError(f"no result count on {valley} {letter} skip={skip}")
                total = int(found.group(1)) if found else 0
                skip += 20
            counts.setdefault(valley, {})[letter] = total
            counts[valley]["fetched_on"] = time.strftime("%Y-%m-%d")
            counts_path.write_text(json.dumps(counts, ensure_ascii=False, indent=1))
            print(valley, letter, total, flush=True)


if __name__ == "__main__":
    main()
