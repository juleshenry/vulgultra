#!/usr/bin/env python3
"""Fetch every lexeme and item of Lhenguabase (https://lhenguabase.wikibase.cloud), the
Wikibase of Mirandese lexicon of the Faculdade de Letras da Universidade do Porto
(A. C. Salgado, L. Trigo), through its MediaWiki API, into raw/scrape-lhenguabase.wikibase.cloud/:
allpages lists of the Lexeme (146) and Item (120) namespaces, then wbgetentities 50 at a time,
saved untouched as entities-NNN.json. One request at a time, 1 s apart.

    .venv/bin/python3 data/sources/glossaries/mwl/fetch_lhenguabase.py
"""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-lhenguabase.wikibase.cloud"
API = "https://lhenguabase.wikibase.cloud/w/api.php"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"


def get(params: dict) -> bytes:
    url = API + "?" + urllib.parse.urlencode({**params, "format": "json"})
    request = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(request, timeout=120) as response:
        body = response.read()
    time.sleep(1.0)
    return body


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    ids = []
    for namespace, prefix in ((146, "Lexeme:"), (120, "Item:")):
        params = {"action": "query", "list": "allpages", "apnamespace": namespace, "aplimit": 500}
        while True:
            data = json.loads(get(params))
            ids += [page["title"].removeprefix(prefix) for page in data["query"]["allpages"]]
            if "continue" not in data:
                break
            params.update(data["continue"])
    (OUT / "ids.json").write_text(json.dumps(ids), encoding="utf-8")
    for start in range(0, len(ids), 50):
        body = get({"action": "wbgetentities", "ids": "|".join(ids[start:start + 50])})
        (OUT / f"entities-{start // 50:03d}.json").write_bytes(body)
    print(len(ids), "entities")


if __name__ == "__main__":
    main()
