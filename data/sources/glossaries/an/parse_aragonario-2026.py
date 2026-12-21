#!/usr/bin/env python3
"""Aragonario (Gobierno de Aragón, Dirección General de Política Lingüística; Proyecto
LINGUATEC; https://aragonario.aragon.es/) -> aragonario-2026.tsv and one
aragonario-2026-{variety}.tsv per local variety.

Source: raw/scrape-aragonario.aragon.es/words-*.json, the site's own REST API
(/api/words/?limit=100&offset=N), fetched 2026-12-20 by fetch_aragonario.py. Every word
belongs to one of six lexicons:

- ar-es   Aragonese -> Spanish: headword = the Aragonese term, gloss = the Spanish
          translation as given (gloss_lang es).
- es-ar   Spanish -> Aragonese, general and local: each Aragonese form in the
          translation becomes a headword, glossed with the Spanish term. An entry with a
          `variation` (Ansotano, Cheso, Belsetán, Benasqués, Somontanos, Tensino, ...) goes
          to that variety's table; one without goes to the general table.
- es-ar@flora, es-ar@fauna, es-ar@law  the botanical, faunal and legal glossaries
          (Spanish -> Aragonese): as es-ar, general table.
- an-an   Aragonese monolingual definitions: headword = term, gloss = each definition
          (gloss_lang an).

Aragonese forms: bracketed notes are dropped ("enta (a, hacia)", "viola (f.)"), the
translation is split at commas and semicolons, and a feminine ending after a slash is
dropped ("baixo/a" -> baixo; "aventallato/a" -> aventallato; "aqueferau/ada" -> aqueferau);
two full forms joined by a slash give a row each; a cross-reference ("vid. albérchigo") is
not a form; "¡ ! ¿ ?" are dropped ("(¡espera!) aguar-te!" -> aguar-te). The Spanish side keeps its
slash. Part of speech: the first grammatical category of the entry, mapped to
noun/verb/adj/adv/prep/pron/conj/phrase.

    python3 parse_aragonario-2026.py
"""
from __future__ import annotations

import collections
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-aragonario.aragon.es"
POS = (("s.", "noun"), ("v.", "verb"), ("adj", "adj"), ("part", "adj"), ("adv", "adv"), ("prep", "prep"),
       ("pron", "pron"), ("conj", "conj"), ("interj", "intj"), ("art", "det"), ("loc", "phrase"),
       ("expr", "phrase"), ("num", "num"))


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join((text or "").split()))


def pos_of(cats: list) -> str:
    for cat in cats:
        abbr = (cat.get("abbreviation") if isinstance(cat, dict) else cat) or ""
        for prefix, name in POS:
            if abbr.startswith(prefix):
                return name
    return ""


def bare(form: str) -> str:
    """Masculine of an "x/a" pair, without a bracketed note."""
    form = clean(re.sub(r"\([^)]*\)", " ", form))
    form = re.sub(r"(\w)\s*/\s*(?:a|as|ra|ta|da|na|la|ña|eta|era|ora|ina|ada|ida|ona|ana|esa|ota|ena|una|iva|ava|"
                  r"asa|anta|triz)\b", r"\1", form)
    return form.strip(" .")


def split_slash(form: str) -> list[str]:
    """Two full forms joined by a slash ("chove/choven", "catella / letazín") give one each."""
    parts = [part.strip() for part in form.split("/")]
    if len(parts) > 1 and all(len(re.sub(r"\W", "", part)) >= 3 for part in parts):
        return parts
    return [form]


def forms(translation: str) -> list[str]:
    text = re.sub(r"\([^)]*\)", " ", translation or "")
    return [form.strip("¡!¿? ") for part in re.split(r"[,;]", text) for form in split_slash(bare(part))
            if form and not re.search(r"\d", form) and not re.match(r"(?:vid|v|véase)\.\s", form)]


def slug(name: str) -> str:
    name = unicodedata.normalize("NFD", name.lower())
    name = "".join(ch for ch in name if not unicodedata.combining(ch))
    return re.sub(r"[^a-z]+", "-", name).strip("-")


def main() -> None:
    tables: dict[str, list[tuple[str, str, str, str]]] = collections.defaultdict(list)
    seen: set[tuple] = set()

    def add(table: str, head: str, gloss: str, lang: str, pos: str) -> None:
        head, gloss = clean(head), clean(gloss)
        if head and gloss and (table, head, gloss, lang) not in seen:
            seen.add((table, head, gloss, lang))
            tables[table].append((head, gloss, lang, pos))

    for path in sorted(RAW.glob("words-*.json")):
        for word in json.loads(path.read_text(encoding="utf-8"))["results"]:
            lexicon, term = word["lexicon"], clean(word["term"])
            for entry in word["entries"]:
                pos = pos_of(entry.get("gramcats") or []) or pos_of(word.get("gramcats") or [])
                if lexicon in ("ar-es", "an-an"):
                    for head in split_slash(bare(term)):
                        add("", head, entry["translation"], "es" if lexicon == "ar-es" else "an", pos)
                elif lexicon.startswith("es-ar"):
                    variety = (entry.get("variation") or {}).get("name") or ""
                    for form in forms(entry["translation"]):
                        add(slug(variety), form, term, "es", pos)
    for table, rows in sorted(tables.items()):
        name = "aragonario-2026" + (f"-{table}" if table else "") + ".tsv"
        with (HERE / name).open("w", encoding="utf-8", newline="") as stream:
            stream.write("headword\tgloss\tgloss_lang\tpos\n")
            for row in rows:
                stream.write("\t".join(row) + "\n")
        print(name, len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
