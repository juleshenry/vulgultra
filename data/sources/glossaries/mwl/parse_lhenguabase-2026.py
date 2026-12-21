#!/usr/bin/env python3
"""Lhenguabase (Wikibase of the Mirandese lexicon, Faculdade de Letras da Universidade do
Porto; https://lhenguabase.wikibase.cloud) -> lhenguabase-2026.tsv.

Source: raw/scrape-lhenguabase.wikibase.cloud/entities-*.json (wbgetentities answers, fetched
2026-12-20 by fetch_lhenguabase.py). Each lexeme has a Mirandese lemma, a lexical category
(an item: Q6 substantivo, Q7 verb, Q8 adjective, Q9 adverb, Q10 numeral) and senses with
glosses, nearly all in Portuguese. The lexemes' references say they were taken from the
Portuguese Wiktionary (Wikcionário), CC BY-SA 4.0.

One row per lemma and sense gloss, in the gloss's language (pt-pt is written pt). The
placeholder gloss "XXX" (21 lexemes) is skipped; a trailing colon is dropped.

    python3 parse_lhenguabase-2026.py
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-lhenguabase.wikibase.cloud"
POS = {"Q6": "noun", "Q7": "verb", "Q8": "adj", "Q9": "adv", "Q10": "num"}


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def main() -> None:
    rows, seen = [], set()
    for path in sorted(RAW.glob("entities-*.json")):
        for entity in json.loads(path.read_text(encoding="utf-8"))["entities"].values():
            if entity.get("type") != "lexeme":
                continue
            lemma = clean((entity.get("lemmas", {}).get("mwl") or {}).get("value", ""))
            pos = POS.get(entity.get("lexicalCategory"), "")
            for sense in entity.get("senses", []):
                for lang, gloss in sense.get("glosses", {}).items():
                    lang = {"pt-pt": "pt"}.get(lang, lang)
                    if lang == "mwl":
                        continue
                    text = clean(gloss["value"]).rstrip(":").strip()
                    if set(text) <= set("X?-. "):  # "XXX": a placeholder, no gloss yet
                        continue
                    if lemma and text and (lemma, text, lang) not in seen:
                        seen.add((lemma, text, lang))
                        rows.append((lemma, text, lang, pos))
    with (HERE / "lhenguabase-2026.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
