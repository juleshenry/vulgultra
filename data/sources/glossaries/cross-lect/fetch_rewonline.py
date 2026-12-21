#!/usr/bin/env python3
"""Fetch every entry of REWOnline (Zacherl 2021-, LMU Munich) the way its own pages load them.

The site's start page (`raw/scrape-rewonline/home.html`, saved as served) links all
10,702 entries as `?id_entry=N`. Each entry is fetched through the call the entry
page itself makes, without a login:

    POST https://www.rew-online.gwi.uni-muenchen.de/wp-admin/admin-ajax.php
         action=rew&query=load_page&id_entry=N

and the JSON answer is saved untouched as `raw/scrape-rewonline/entries/N.json`.
One request at a time, at least a second apart; entries already on disk are
skipped, so the script can be stopped and run again.

    python3 data/sources/glossaries/cross-lect/fetch_rewonline.py [--home]
"""

from __future__ import annotations

import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-rewonline"
SITE = "https://www.rew-online.gwi.uni-muenchen.de/"
AJAX = SITE + "wp-admin/admin-ajax.php"
AGENT = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
PAUSE = 1.0


def get(url: str, data: dict | None = None) -> bytes:
    body = urllib.parse.urlencode(data).encode() if data else None
    request = urllib.request.Request(url, data=body, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main() -> None:
    (RAW / "entries").mkdir(parents=True, exist_ok=True)
    home = RAW / "home.html"
    if "--home" in sys.argv or not home.exists():
        home.write_bytes(get(SITE))
        time.sleep(PAUSE)
    ids = sorted(set(re.findall(r'href="\?id_entry=(\d+)"', home.read_text(encoding="utf-8"))), key=int)
    todo = [n for n in ids if not (RAW / "entries" / f"{n}.json").exists()]
    print(len(ids), "entries,", len(todo), "to fetch", flush=True)
    wait = PAUSE
    for i, n in enumerate(todo, 1):
        while True:
            try:
                answer = get(AJAX, {"action": "rew", "query": "load_page", "id_entry": n})
                wait = PAUSE
                break
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError) as error:
                code = getattr(error, "code", None)
                wait = min(max(wait * 2, 10), 600)
                print(f"{n}: {error} (code {code}); waiting {wait:.0f}s", flush=True)
                if code == 404:
                    answer = b""
                    break
                time.sleep(wait)
        if answer:
            (RAW / "entries" / f"{n}.json").write_bytes(answer)
        if i % 200 == 0:
            print(i, "fetched", flush=True)
        time.sleep(PAUSE)
    print("done", flush=True)


if __name__ == "__main__":
    main()
