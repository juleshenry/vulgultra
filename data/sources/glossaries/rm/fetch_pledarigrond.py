#!/usr/bin/env python3
"""Fetch every entry the Pledari Grond public search API serves, idiom by idiom.

Pledari Grond (https://www.pledarigrond.ch, Lia Rumantscha) answers its web app's
searches from https://api.pledarigrond.ch/{idiom}/user/search, without a login.
A search with searchMethod=PREFIX and searchDirection=ROMANSH matches the start of the
whole Romansh headword (case ignored), so one search per first letter splits an idiom
into disjoint pieces; each is paged 200 entries at a time (the API's maximum) in
Romansh order. Every page is stored untouched, gzipped, as
raw/scrape-pledarigrond/{idiom}/{hex of the prefix}_{page}.json.gz, so the run can be
resumed and the table rebuilt from raw/ alone. raw/scrape-pledarigrond/_counts.json
keeps the entry count the site reports per idiom (/{idiom}/user/info/entries) and the
total each prefix search reported.

The login-gated Export (/{idiom}/user/export/json) is the complete route; this script
does not use it. Puter and Vallader are not served by Pledari Grond (the site sends
users to udg.ch); the API holds 10 and 1 entries for them. The Uniun dals Grischs'
dictionaries of Puter and Vallader (https://www.udg.ch/dicziunari) run on the same
software at https://admin-api.dicziunaris-ladins.ch; `--udg` fetches from there into
raw/scrape-dicziunaris-ladins/ instead.

    python3 fetch_pledarigrond.py [idiom ...]
    python3 fetch_pledarigrond.py --udg puter vallader
"""
from __future__ import annotations

import gzip
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-pledarigrond"
API = "https://api.pledarigrond.ch"
if "--udg" in sys.argv:
    sys.argv.remove("--udg")
    OUT = HERE / "raw" / "scrape-dicziunaris-ladins"
    API = "https://admin-api.dicziunaris-ladins.ch"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
IDIOMS = ["rumantschgrischun", "sursilvan", "sutsilvan", "surmiran", "puter", "vallader"]
# first characters of Romansh headwords; anything left over is looked for afterwards
PREFIXES = list("abcdefghijklmnopqrstuvwxyz") + list("àâäçèéêëìîïòôöùûüœæ") + list("0123456789")
PAUSE = 1.1
last = [0.0]


def get(url: str) -> bytes:
    for attempt in range(8):
        wait = PAUSE - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code in (429, 502, 503, 504):
                time.sleep(30 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"gave up on {url}")


def fetch_prefix(idiom: str, prefix: str, counts: dict) -> None:
    folder = OUT / idiom
    folder.mkdir(parents=True, exist_ok=True)
    tag = prefix.encode("utf-8").hex()
    page = 0
    while True:
        path = folder / f"{tag}_{page:04d}.json.gz"
        if path.exists():
            data = json.loads(gzip.decompress(path.read_bytes()))
        else:
            query = urllib.parse.urlencode({"searchPhrase": prefix, "searchDirection": "ROMANSH",
                                            "searchMethod": "PREFIX", "sortBy": "ROMANSH", "page": page})
            body = get(f"{API}/{idiom}/user/search?{query}")
            data = json.loads(body)
            path.write_bytes(gzip.compress(body))
        counts.setdefault(idiom, {}).setdefault("prefix_totals", {})[prefix] = data["totalElements"]
        if data.get("last", True) or not data["content"]:
            break
        page += 1


def main() -> None:
    idioms = sys.argv[1:] or IDIOMS
    OUT.mkdir(parents=True, exist_ok=True)
    counts_path = OUT / "_counts.json"
    counts = json.loads(counts_path.read_text()) if counts_path.exists() else {}
    for idiom in idioms:
        total = int(get(f"{API}/{idiom}/user/info/entries"))
        counts.setdefault(idiom, {})["entries_reported"] = total
        counts[idiom]["fetched_on"] = time.strftime("%Y-%m-%d")
        for prefix in PREFIXES:
            fetch_prefix(idiom, prefix, counts)
            counts_path.write_text(json.dumps(counts, ensure_ascii=False, indent=1))
            print(idiom, prefix, counts[idiom]["prefix_totals"][prefix], flush=True)
    counts_path.write_text(json.dumps(counts, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
