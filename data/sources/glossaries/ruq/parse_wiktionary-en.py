#!/usr/bin/env python3
"""The English Wiktionary's own entries for Megleno-Romanian (ruq) and Istro-Romanian (ruo), which Kaikki
publishes no extract for: every page in "Category:Megleno-Romanian lemmas" and "Category:Istro-Romanian
lemmas", read from the MediaWiki API as wikitext.

    .venv/bin/python3 -I parse_wiktionary-en.py ruq|ruo [--fetch]

--fetch (or a missing raw file) downloads the pages to {lect}/raw/enwiktionary-lemmas.json (title →
wikitext); then the lect's section of each page is read:
    POS headings (Noun, Verb, Adjective ...)  → pos
    "# definition" lines                       → one row per definition, English; templates reduced to
                                                 their words ({{l|en|white}} → white), labels and
                                                 usage notes dropped
    {{inh|LECT|la|X}} / {{der|LECT|la|X}} / {{bor|LECT|la|X}} in the Etymology section → latin_etymon
                                                 (inh first: the word the lect inherited)
A definition that only points to another entry ("alternative form of ...", "plural of ...") gives no
gloss; its headword still carries the Latin source if the entry names one.
Writes {lect}/wiktionary-en.tsv: headword, gloss, gloss_lang (en), pos, latin_etymon.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent   # data/sources/glossaries
NAMES = {"ruq": "Megleno-Romanian", "ruo": "Istro-Romanian"}
API = "https://en.wiktionary.org/w/api.php"
POS = {"Noun": "noun", "Proper noun": "name", "Verb": "verb", "Adjective": "adj", "Adverb": "adv",
       "Pronoun": "pron", "Preposition": "prep", "Conjunction": "conj", "Interjection": "intj",
       "Numeral": "num", "Determiner": "det", "Article": "article", "Particle": "particle", "Contraction": "contraction"}
POINTERS = re.compile(r"^(?:alternative|obsolete|archaic|dated|nonstandard|misspelling|plural|feminine|masculine|"
                      r"neuter|singular|inflection|definite|indefinite|form|diminutive of)\b", re.I)


def fetch(lect: str) -> dict[str, str]:
    pages: dict[str, str] = {}
    params = {"action": "query", "format": "json", "formatversion": "2", "generator": "categorymembers",
              "gcmtitle": f"Category:{NAMES[lect]} lemmas", "gcmlimit": "50", "gcmnamespace": "0",
              "prop": "revisions", "rvprop": "content", "rvslots": "main"}
    while True:
        request = urllib.request.Request(API + "?" + urllib.parse.urlencode(params),
                                         headers={"User-Agent": "vulgultra-glossaries/1.0 (research script)"})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.load(response)
        for page in data.get("query", {}).get("pages", []):
            revisions = page.get("revisions") or []
            if revisions:
                pages[page["title"]] = revisions[0]["slots"]["main"]["content"]
        if "continue" not in data:
            return pages
        params.update(data["continue"])
        time.sleep(1)


def plain(text: str) -> str:
    """Wikitext of a definition reduced to its words."""
    text = re.sub(r"<!--.*?-->|<ref[^>]*/>|<ref.*?</ref>", "", text, flags=re.S)
    text = re.sub(r"\{\{(?:lb|lbl|label|q|qual|qualifier|i|gloss|sense|tlb|defdate|ux|uxi)\|[^{}]*\}\}", "", text)
    for _ in range(3):
        text = re.sub(r"\{\{(?:l|m|w|vern|taxlink|ll)\|(?:[^|{}]*\|)?([^|{}]+)(?:\|[^{}]*)?\}\}",
                      lambda m: m.group(1), text)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"'''?|<[^>]+>", "", text)
    return re.sub(r"\s+", " ", text).strip(" .;:,")


def section(wikitext: str, language: str) -> str:
    match = re.search(rf"^=={re.escape(language)}==\s*$(.*?)(?=^==[^=]|\Z)", wikitext, re.M | re.S)
    return match.group(1) if match else ""


def rows_of(title: str, body: str, lect: str) -> list[tuple[str, str, str, str]]:
    latin = ""
    for kind in ("inh", "inh+", "der", "der+", "bor", "bor+"):
        found = re.search(rf"\{{\{{{re.escape(kind)}\|{lect}\|la\|([^|{{}}]+)", body)
        if found:
            latin = found.group(1).strip()
            break
    rows, pos = [], ""
    for line in body.splitlines():
        heading = re.match(r"^=+\s*([^=]+?)\s*=+\s*$", line)
        if heading:
            pos = POS.get(re.sub(r"\s+\d+$", "", heading.group(1)), pos if heading.group(1).startswith(("Usage", "Inflection", "Declension", "Conjugation", "Synonyms", "Derived", "Related", "References", "See", "Antonyms", "Descendants")) else "")
            continue
        if not pos or not re.match(r"^#(?![:*])", line):
            continue
        for gloss in re.split(r";\s*", plain(line[1:])):
            gloss = gloss.strip()
            if gloss and not POINTERS.match(gloss) and len(gloss.split()) <= 6:
                rows.append((title, gloss, pos, latin))
    if not rows and latin:
        rows.append((title, "", pos, latin))
    return rows


def main() -> None:
    lect = sys.argv[1]
    raw = HERE / lect / "raw" / "enwiktionary-lemmas.json"
    if "--fetch" in sys.argv or not raw.is_file():
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(json.dumps(fetch(lect), ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
    pages = json.loads(raw.read_text(encoding="utf-8"))
    out = HERE / lect / "wiktionary-en.tsv"
    seen, written = set(), []
    for title, wikitext in sorted(pages.items()):
        for row in rows_of(title, section(wikitext, NAMES[lect]), lect):
            if row not in seen:
                seen.add(row)
                written.append(row)
    with out.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["headword", "gloss", "gloss_lang", "pos", "latin_etymon"])
        for head, gloss, pos, latin in written:
            writer.writerow([head, gloss, "en" if gloss else "", pos, latin])
    print(f"{lect}/{out.name}: {len(written)} rows, {len({r[0] for r in written})} headwords from {len(pages)} pages, "
          f"{len({r[0] for r in written if r[3]})} with a Latin source")


if __name__ == "__main__":
    main()
