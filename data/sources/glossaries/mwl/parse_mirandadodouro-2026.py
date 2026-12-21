#!/usr/bin/env python3
"""The online Mirandese-Portuguese dictionary of mirandadodouro.com (its data "taken from the
Dicionário de Mirandês-Português of Amadeu Ferreira and José Pedro Cardona Ferreira";
https://www.mirandadodouro.com/dicionario/) -> mirandadodouro-2026.tsv.

Source: raw/scrape-mirandadodouro.com/q-*.html.gz, the site's answers, fetched 2026-12-20 by
fetch_mirandadodouro.py. Every answer lists entries as

    <b>abafar</b> - v. Abafar, sentir falta de ar; tapar; esconder; impedir ...<br>
    <b>aburmelhar, abermelhar</b> - v. Avermelhar, tornar vermelho.<br>
    <b>a la rastra</b> - De rastos.<br>

Only the answer block is read (it ends before the site's note and its list of
abbreviations). The answers overlap; each entry is read once. Headword: the bold text as printed (place and
personal names, tagged "top." and "ant." or capitalised, are left out); "aburmelhar,
abermelhar" gives a row for each form; "abissedo - vd. abexedo" (see) takes the
definition of abexedo. Gloss: the
Portuguese definition without its part-of-speech tag and without the "SIN." (synonyms),
"ANT." and "m.q." (same as) notes, split at semicolons into its senses; gloss_lang pt.
Part of speech: the tag (s.m./s.f. noun, adj., v., adv., ...); a multiword head without
a tag is a phrase.

    python3 parse_mirandadodouro-2026.py
"""
from __future__ import annotations

import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-mirandadodouro.com"
TAGS = {"s": "noun", "adj": "adj", "v": "verb", "adv": "adv", "interj": "intj", "pron": "pron", "prep": "prep",
        "conj": "conj", "num": "num", "art": "det", "loc": "phrase", "top": None, "ant": None}
TAG = re.compile(r"^(s|adj|v|adv|interj|pron|prep|conj|num|art|loc|top|ant)\b\.?"
                 r"(?:\s*(?:m|f|e|s|pl|def|indef|pess|poss|dem|ind|adv|refl)\b\.?)*\s*")
NOTES = re.compile(r"\s(?:SIN|ANT|m\.q|Obs|m\.us)\..*$")


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split()))


def main() -> None:
    entries: dict[str, str] = {}
    for path in sorted(RAW.glob("q-*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("latin-1")
        start = page.find("Resultados da Tradu")
        if start < 0:
            continue
        end = min((index for index in (page.find("Nota: Os dados", start), page.find("Abrebiaturas", start),
                                       page.find("Em Português", start)) if index > 0), default=len(page))
        for bold, definition in re.findall(r"<b>((?:(?!</b>).)*)</b>\s+-\s+(.*?)(?=<br>|<p>|$)", page[start:end], re.S):
            head = clean(bold)
            if head and head not in ('"', "Português", "Mirandês") and head not in entries:
                entries[head] = clean(definition)
    def senses(definition: str) -> tuple[str | None, list[str]]:
        tag = TAG.match(definition) if not definition.startswith("vd.") else None
        pos = TAGS[tag[1]] if tag else ""
        body = definition[tag.end():].strip() if tag else definition
        body = NOTES.sub("", " " + body).strip()
        return pos, [gloss.strip(" .,") for gloss in body.split(";")]

    rows, seen = [], set()
    for head, definition in entries.items():
        target = re.match(r"vd\.\s*([^.;]+)", definition)            # "vd. abexedo": see abexedo
        if target:
            definition = entries.get(target[1].strip(), "")
        pos, glosses = senses(definition)
        if pos is None:
            continue                                      # top. (place name), ant. (personal name)
        if not pos and " " in head:
            pos = "phrase"
        for form in head.split(","):
            form = form.strip()
            if not form or form[0].isupper():
                continue
            for gloss in glosses:
                if gloss and (form, gloss) not in seen:
                    seen.add((form, gloss))
                    rows.append((form, gloss, "pt", pos))
    with (HERE / "mirandadodouro-2026.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(entries), "entries,", len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
