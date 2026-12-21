#!/usr/bin/env python3
"""Pledari Grond and dicziunaris-ladins search pages  ->  one table per Romansh idiom

Sources (both run on the Lia Rumantscha's Pledari Grond software, fetched by
fetch_pledarigrond.py, one JSON page of 200 entries per file):

- raw/scrape-pledarigrond/{idiom}/: Pledari Grond, https://www.pledarigrond.ch
  (Lia Rumantscha, Chur), public search API https://api.pledarigrond.ch/{idiom}/user/search.
  Idioms served: rumantschgrischun, sursilvan, sutsilvan, surmiran. Written to
  pledarigrond-2026.{idiom}.tsv. (Puter and Vallader hold 10 and 1 test entries there and are
  skipped.)
- raw/scrape-dicziunaris-ladins/{idiom}/: the Uniun dals Grischs' Dicziunari
  puter-tudais-ch and Dicziunari vallader-tudais-ch, https://www.udg.ch/dicziunari, public
  search API https://admin-api.dicziunaris-ladins.ch/{idiom}/user/search. Written to
  dicziunaris-ladins-2026.{idiom}.tsv.

Every entry pairs a Romansh headword (rmStichwort) with one German equivalent
(deStichwort); the same Romansh word comes back once per German equivalent. Rows: the
Romansh headword, the German equivalent as printed, gloss_lang de, a coarse part of speech
from the entry's inflection class or grammar label (noun, verb, adj, adv, pron, num, prep,
conj, interj; empty when the entry has none, which is the case for most phrases).

Headword clean-up, all mechanical:
- the dictionaries' pronunciation aids are dropped: a dot below a vowel marks the stressed
  syllable and a dot below s marks a voiced s (dicziunaris-ladins: "categorịa", "seṣẹvel");
  the entries' own inflection data spell the same words without them ("categoria"). Soft
  hyphens are dropped too;
- a bracketed note in the headword is dropped ("abiltà (abiltats, pl)" -> "abiltà"); square
  brackets around a whole headword are dropped ("[bacleni]" -> "bacleni"), and a local variant
  in square brackets after a headword is dropped ("tavla nera [tabla]" -> "tavla nera");
- a headword of two or three single words separated by commas is the masculine and feminine
  (or a variant) of one word ("coerẹnt, coerẹnta" -> "coerent" and "coerenta"), and each
  gives a row, except a bare ending ("terribel, -bla" -> "terribel"); a comma inside a phrase ("frestg vinavon, mes mats!") is kept as printed.
Multi-word headwords (phrases and idioms, a large part of both dictionaries) are kept as
printed. Entries whose German side is a cross-reference ("cf. ...") or that carry a redirect
are left out. Exact duplicate rows are dropped.

    python3 parse_pledarigrond.py
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = [
    ("scrape-pledarigrond", "pledarigrond-2026", ["rumantschgrischun", "sursilvan", "sutsilvan", "surmiran"]),
    ("scrape-dicziunaris-ladins", "dicziunaris-ladins-2026", ["puter", "vallader"]),
]
POS_FROM_INFLECTION = {"NOUN": "noun", "VERB": "verb", "ADJECTIVE": "adj", "PRONOUN": "pron"}
POS_FROM_LABEL = [
    (re.compile(r"^(v|tr|intr|refl|impers|tr/intr|intr/refl|tr/refl)\b"), "verb"),
    (re.compile(r"^(adj|pp)\b"), "adj"),
    (re.compile(r"^adv\b"), "adv"),
    (re.compile(r"^pron\b"), "pron"),
    (re.compile(r"^num\b"), "num"),
    (re.compile(r"^prep\b"), "prep"),
    (re.compile(r"^(conj|cj)\b"), "conj"),
    (re.compile(r"^(interj|onomat)\b"), "interj"),
]
GENDERS = re.compile(r"^(m|f|n|m,f|m/f|f/m)([./ ]?(pl|coll))?$")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def clean(text: str | None) -> str:
    text = unicodedata.normalize("NFD", text or "")
    text = text.replace("\u0323", "").replace("\u00ad", "").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", nfc(text)).strip()


def headwords(raw: str | None) -> list[str]:
    word = clean(raw).replace("►", "").strip()
    word = re.sub(r"\s*\([^()]*\)", "", word).strip()
    word = re.sub(r"^\[([^\[\]]*)\]$", r"\1", word).strip()
    word = re.sub(r"\s*\[[^\[\]]*\]", "", word).strip()
    if not word or any(mark in word for mark in "()[]"):
        return []
    pieces = [piece.strip() for piece in word.split(",")]
    if 2 <= len(pieces) <= 3 and all(piece and " " not in piece for piece in pieces):
        return [piece for piece in pieces if not piece.startswith("-")]
    return [word]


def part_of_speech(entry: dict) -> str:
    inflection = entry.get("inflection") or {}
    pos = POS_FROM_INFLECTION.get(inflection.get("inflectionType") or "")
    if pos:
        return pos
    label = (entry.get("rmGrammatik") or "").strip().lower()
    for pattern, name in POS_FROM_LABEL:
        if pattern.match(label):
            return name
    if GENDERS.match((entry.get("rmGenus") or "").strip()):
        return "noun"
    return ""


def rows_of(folder: Path) -> list[tuple[str, str, str, str]]:
    rows, seen = [], set()
    for path in sorted(folder.glob("*.json.gz")):
        for entry in json.loads(gzip.decompress(path.read_bytes()))["content"]:
            gloss = clean(entry.get("deStichwort"))
            if not gloss or entry.get("rmRedirect") or entry.get("deRedirect") or gloss.lower().startswith("cf."):
                continue
            pos = part_of_speech(entry)
            for word in headwords(entry.get("rmStichwort")):
                row = (word, gloss, "de", pos)
                if row not in seen:
                    seen.add(row)
                    rows.append(row)
    return rows


def main() -> None:
    for scrape, stem, idioms in SOURCES:
        for idiom in idioms:
            folder = HERE / "raw" / scrape / idiom
            if not folder.is_dir():
                continue
            rows = rows_of(folder)
            out = HERE / f"{stem}.{idiom}.tsv"
            with out.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
                writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
                writer.writerows(rows)
            print(out.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
