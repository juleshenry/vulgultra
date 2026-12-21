#!/usr/bin/env python3
"""Fetch every entry of the DTW, "Li Diccionaire di Tot l' Walon" (Motî walon-francès),
https://dtw.walon.org/ (formerly lorint.walon.org/lh/wa/dic/), into raw/scrape-dtw.walon.org/.

The site has no bulk download. Its search takes a pattern (`ab*` = words starting
with "ab"; regex classes such as `[^a-z]` pass through) and shows at most 150
entries. This walks a prefix tree: a prefix whose result says "plus de 150" is
halved as a letter range (prefix+[a-m], prefix+[n-z], ... down to one letter,
which then becomes a new prefix and the exact word), and prefix+[^a-z] (accents,
apostrophe, hyphen, space) is split by the accented letters when it overflows. A query
that matches nothing makes the site retry with spelling replacements and show near
matches ("Come rén n' a stî trové"): such a page counts as empty and is not kept. Every page that is not an overflow is kept gzipped,
with index.tsv (query, file, entries shown, overflow flag). One request at a
time, 1.2 s apart, User-Agent as below. Rerunning skips queries already in the
index.

    python3 fetch_dtw-2026.py
"""
import gzip
import hashlib
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "raw" / "scrape-dtw.walon.org"
INDEX = OUT / "index.tsv"
UA = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
BASE = "https://dtw.walon.org/index.php"
LETTERS = "abcdefghijklmnopqrstuvwxyz"
# The site drops a bare "-" or space from a query ("b-a*" returns the "ba*" words), so a
# branch for them would repeat the whole tree above it; written as a class ("[-]") they
# match the character itself ("ba[-]*" returns the one "ba-..." word).
ACCENTED = ["å", "â", "ä", "à", "ç", "è", "é", "ê", "ë", "î", "ï", "ô", "ö", "û", "ü", "ù", "œ", "[']", "[’]", "[-]", "[ ]"]
REST = "[^a-zåâäàçèéêëîïôöûüùœ'’ -]"


def get(query: str) -> str:
    url = BASE + "?" + urllib.parse.urlencode({"query": query, "type": "mot"})
    for wait in (10, 30, 60, 120, None):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read().decode("utf-8", "replace")
            time.sleep(1.2)
            return body
        except Exception as exc:  # 429/503/network: back off
            if wait is None:
                raise
            print(f"  {exc!r}; waiting {wait}s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError


def run(query: str, done: dict) -> bool:
    """Fetch one query (unless done); keep the page unless it overflows; return overflow."""
    if query in done:
        return done[query]
    html = get(query)
    if "Come rén n' a stî trové" in html:
        # nothing matched: the site then retries with spelling replacements and returns
        # near matches, which the plain tree reaches anyway; count as empty, keep nothing
        with INDEX.open("a", encoding="utf-8") as idx:
            idx.write(f"{query}\tfuzzy\t0\t0\n")
        done[query] = False
        print(f"{query}\t0\tfuzzy", flush=True)
        return False
    over = "plus de 150 résultats" in html
    n = len(re.findall(r"\(ID: \d+\)", html))
    name = "-"
    if not over:
        name = hashlib.sha1(query.encode()).hexdigest()[:16] + ".html.gz"
        with gzip.open(OUT / name, "wt", encoding="utf-8") as fh:
            fh.write(html)
    with INDEX.open("a", encoding="utf-8") as idx:
        idx.write(f"{query}\t{name}\t{n}\t{int(over)}\n")
    done[query] = over
    print(f"{query}\t{n}\t{'OVER' if over else ''}", flush=True)
    return over


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    done = {}
    if INDEX.exists():
        for line in INDEX.read_text(encoding="utf-8").splitlines():
            q, f, n, over = line.split("\t")
            done[q] = over == "1"
    # Nodes: ("range", P, lo, hi) = words P + one letter lo..hi + anything;
    # ("rest", P) = P + a character outside a-z; ("word", P) = P + anything.
    # A range that overflows is halved; a one-letter range that overflows becomes
    # the exact word P+c plus P+c's own range and rest. 150 entries at most a page.
    stack = [("rest", ""), ("range", "", "a", "z")]
    while stack:
        node = stack.pop()
        kind, prefix = node[0], node[1]
        if kind == "range":
            lo, hi = node[2], node[3]
            query = prefix + (lo if lo == hi else f"[{lo}-{hi}]") + "*"
            if not run(query, done):
                continue
            if lo == hi:
                word = prefix + lo
                run(word, done)
                stack += [("rest", word), ("range", word, "a", "z")]
            else:
                mid = chr((ord(lo) + ord(hi)) // 2)
                stack += [("range", prefix, chr(ord(mid) + 1), hi), ("range", prefix, lo, mid)]
        elif kind == "rest":
            if not run(prefix + "[^a-z]*", done):
                continue
            stack += [("word", prefix + c) for c in ACCENTED] + [("leaf", prefix + REST)]
        elif kind == "word":
            if not run(prefix + "*", done):
                continue
            run(prefix, done)
            stack += [("rest", prefix), ("range", prefix, "a", "z")]
        else:
            if run(prefix + "*", done):
                print(f"WARNING: catch-all {prefix}* overflows; entries beyond 150 lost", file=sys.stderr)


if __name__ == "__main__":
    main()
