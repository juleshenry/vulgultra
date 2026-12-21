#!/usr/bin/env python3
"""Fetch the whole of Aragonario (Gobierno de Aragón, Proyecto LINGUATEC),
https://aragonario.aragon.es/, through its public read-only REST API
(`/api/words/?limit=100&offset=N`, Django REST framework, code at
github.com/lenguasdearagon/aragonario) into raw/scrape-aragonario.aragon.es/.

Every word of the six lexicons comes back with its entries: Spanish→Aragonese
(general, with the diatopic variety of each entry where there is one; plus the
botanical, faunal and legal glossaries), Aragonese→Spanish, and Aragonese
monolingual definitions. Pages are saved untouched as words-OFFSET.json;
saved pages are skipped, so the script resumes. One request at a time, 1 s apart.

    .venv/bin/python3 data/sources/glossaries/an/fetch_aragonario.py
"""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-aragonario.aragon.es"
API = "https://aragonario.aragon.es/api/"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
LIMIT = 100


def get(url: str) -> bytes:
    delay = 30
    while True:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
            time.sleep(1.0)
            return body
        except Exception as error:
            print("retry", url, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ("lexicons", "gramcats"):
        path = OUT / f"{name}.json"
        if not path.exists():
            path.write_bytes(get(f"{API}{name}/?limit=100"))
    offset, count = 0, None
    while count is None or offset < count:
        path = OUT / f"words-{offset:06d}.json"
        if path.exists():
            body = path.read_bytes()
        else:
            body = get(f"{API}words/?limit={LIMIT}&offset={offset}")
            path.write_bytes(body)
        count = json.loads(body)["count"]
        offset += LIMIT
        if offset % 5000 == 0:
            print(offset, "of", count, flush=True)


if __name__ == "__main__":
    main()
