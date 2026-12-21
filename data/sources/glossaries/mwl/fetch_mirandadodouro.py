#!/usr/bin/env python3
"""Fetch the online Mirandese-Portuguese dictionary of mirandadodouro.com (its data "taken
from the Dicionário de Mirandês-Português of Amadeu Ferreira and José Pedro Cardona
Ferreira") into raw/scrape-mirandadodouro.com/.

The site lists 6,920 forms on 23 letter pages (letter-X.html, fetched first) and
answers a word at /dicionario/traducao-mirandes-portugues/{word}/ with the word's entry and
up to 30 "similar" entries, each `<b>head</b> - definition<br>`. Words are taken in
alphabetical order; a word already seen in an earlier answer is not asked again. The site
cannot look up a word with a non-ASCII letter (abaluaçon comes back empty), so such a word
is asked by its ASCII beginning ("abalua"), whose answer lists the words that begin so; a
listed pair "abultar, abultiar" is asked by its first form (the site answers 403 to a comma).
Answers are saved gzipped and untouched as q-{sha1}.html.gz, listed in manifest.tsv (query,
file). Saved answers are reused, so the script resumes. One request at a time, 1 s apart.

    .venv/bin/python3 data/sources/glossaries/mwl/fetch_mirandadodouro.py
"""
from __future__ import annotations

import gzip
import hashlib
import html
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-mirandadodouro.com"
BASE = "http://www.mirandadodouro.com/dicionario/"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
LETTERS = "abcdefghijlmnopqrstuxyz"


def get(url: str) -> bytes | None:
    delay = 30
    while True:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            time.sleep(1.0)
            return body
        except urllib.error.HTTPError as error:
            if error.code in (400, 403, 404):                # the site refuses this query: skip it
                print("refused", url, error.code, flush=True)
                time.sleep(1.0)
                return None
            print("retry", url, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)
        except Exception as error:
            print("retry", url, error, flush=True)
            time.sleep(delay)
            delay = min(delay * 2, 600)


def heads(page: bytes) -> set[str]:
    text = page.decode("latin-1")
    found = set()
    for bold in re.findall(r"<b>((?:(?!</b>).)*)</b>\s*-\s", text):
        head = html.unescape(re.sub(r"<[^>]+>", "", bold)).strip().lower()
        if head:
            found.add(head)
    return found


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    words: list[str] = []
    for letter in LETTERS:
        path = OUT / f"letter-{letter}.html"
        if not path.exists():
            path.write_bytes(get(f"{BASE}palavras-comecadas-pela-letra-{letter}/") or b"")
        for raw in re.findall(rb"traducao-mirandes-portugues/([^/\"]+)/", path.read_bytes()):
            word = urllib.parse.unquote_to_bytes(raw).decode("latin-1").strip()
            if word and word not in words:
                words.append(word)
    print(len(words), "headwords listed", flush=True)
    manifest = (OUT / "manifest.tsv").open("a", encoding="utf-8")
    seen: set[str] = set()
    asked: set[str] = set()
    for count, word in enumerate(words, 1):
        if word.lower() in seen:
            continue
        query = word.split(",")[0].strip()          # "abultar, abultiar": the site refuses a comma
        query = query if query.isascii() else re.match(r"[ -~]*", query)[0]
        if len(query.strip()) < 2 or query in asked:
            continue
        asked.add(query)
        key = hashlib.sha1(query.encode()).hexdigest()[:16]
        path = OUT / f"q-{key}.html.gz"
        if path.exists():
            page = gzip.decompress(path.read_bytes())
        else:
            page = get(BASE + "traducao-mirandes-portugues/" + urllib.parse.quote(query) + "/")
            if page is None:
                continue
            path.write_bytes(gzip.compress(page))
            manifest.write(f"{query}\t{path.name}\n")
            manifest.flush()
        seen |= heads(page)
        if count % 200 == 0:
            print(count, "of", len(words), "words;", len(asked), "asked;", len(seen), "entries seen", flush=True)
    manifest.close()
    missing = [word for word in words if word.lower() not in seen]
    print("done:", len(asked), "asked,", len(seen), "entries seen,", len(missing), "listed words never seen", flush=True)


if __name__ == "__main__":
    main()
