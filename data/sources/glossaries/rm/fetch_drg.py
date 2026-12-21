#!/usr/bin/env python3
"""Fetch the lemma list of the Dicziunari Rumantsch Grischun (DRG) online, letter by letter.

DRG-online (https://online.drg.ch, Institut dal Dicziunari Rumantsch Grischun, Chur) lists the
lemmas of each letter through its own JSON call `json.aspx?action=lettersearch&letter=x`:
per lemma an id, the lemma in capitals, an alternative lemma, a grammar or area label and a
short German definition. Each letter's answer is stored untouched as
raw/scrape-drg/lettersearch_{letter}.json. No login is involved.

    python3 fetch_drg.py
"""
from __future__ import annotations

import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-drg"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for letter in LETTERS:
        path = OUT / f"lettersearch_{letter}.json"
        if path.exists():
            continue
        request = urllib.request.Request(f"https://online.drg.ch/json.aspx?action=lettersearch&letter={letter}",
                                         headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=120) as response:
            path.write_bytes(response.read())
        print(letter, path.stat().st_size, flush=True)
        time.sleep(1.5)


if __name__ == "__main__":
    main()
