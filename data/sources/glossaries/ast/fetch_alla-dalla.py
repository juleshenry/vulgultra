#!/usr/bin/env python3
"""Fetch the Academia de la Llingua Asturiana's Diccionariu de la Llingua Asturiana (DALLA)
from https://diccionariu.alladixital.org/ into raw/scrape-diccionariu.alladixital.org/.

The site's advanced word search ("Buscar pallabres que entamen per", POST tipu=pallabres,
comandu=0) returns every entry starting with a string, full text, unless there are more
than 500 ("Esti términu ye perfrecuente"). Prefixes are split one character further until
each answer fits. The search ignores accents and treats ñ as n, so the children of a
prefix are a-z plus space, comma, hyphen and apostrophes; the plain search for the prefix
itself is fetched too; it answers with links (index.php?cod=N) to the entries spelled so,
and each of those is fetched as cod-N.html.gz. Each answer is saved gzipped and untouched;
manifest.tsv lists query, file and outcome. Saved answers are reused, so the script resumes.

    .venv/bin/python3 data/sources/glossaries/ast/fetch_alla-dalla.py
"""
from __future__ import annotations

import gzip
import hashlib
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-diccionariu.alladixital.org"
URL = "https://diccionariu.alladixital.org/"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
CHILDREN = list("abcdefghijklmnopqrstuvwxyz") + [" ", ",", "-", "'", "’", "("]
FIRST = list("abcdefghijklmnopqrstuvwxyz") + ["-", "'", "’", "("]


def post(fields: dict[str, str]) -> bytes:
    data = urllib.parse.urlencode(fields).encode()
    delay = 30
    while True:
        try:
            request = urllib.request.Request(URL, data=data, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            time.sleep(1.0)
            return body
        except Exception as error:
            print("retry", fields, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)


def fetch(kind: str, text: str) -> bytes:
    key = hashlib.sha1(f"{kind}\t{text}".encode()).hexdigest()[:16]
    path = OUT / f"{kind}-{key}.html.gz"
    if path.exists():
        return gzip.decompress(path.read_bytes())
    fields = {"tipu": "pallabres", "comandu": "0", "pallabra": text} if kind == "prefix" else {"pallabra": text}
    body = post(fields)
    path.write_bytes(gzip.compress(body))
    return body


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = (OUT / "manifest.tsv").open("a", encoding="utf-8")
    queue = list(FIRST)
    done = 0
    while queue:
        prefix = queue.pop(0)
        body = fetch("prefix", prefix).decode("utf-8", "replace")
        count = len(re.findall(r"<p><b>", body))
        if "perfrecuente" in body:
            fetch("exact", prefix.strip())
            manifest.write(f"prefix\t{prefix!r}\tsplit\n")
            queue.extend(prefix + c for c in CHILDREN if not (c in " ,-'’(" and prefix[-1:] in " ,-'’("))
        else:
            manifest.write(f"prefix\t{prefix!r}\t{count}\n")
        done += 1
        if done % 50 == 0:
            manifest.flush()
            print(done, "queries,", len(queue), "queued, at", repr(prefix), flush=True)
    manifest.close()
    # A word that is itself a split prefix ("al", "de", "pa") is answered by its exact search
    # only as a list of links (index.php?cod=N): fetch each listed entry.
    for path in sorted(OUT.glob("exact-*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        for cod in re.findall(r"index\.php\?cod=(\d+)", page):
            target = OUT / f"cod-{cod}.html.gz"
            if not target.exists():
                target.write_bytes(gzip.compress(get(URL + f"index.php?cod={cod}")))


def get(url: str) -> bytes:
    delay = 30
    while True:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            time.sleep(1.0)
            return body
        except Exception as error:
            print("retry", url, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)


if __name__ == "__main__":
    main()
