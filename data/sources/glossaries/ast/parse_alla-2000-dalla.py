#!/usr/bin/env python3
"""Diccionariu de la Llingua Asturiana (DALLA), Academia de la Llingua Asturiana, 2000; the
online edition at https://diccionariu.alladixital.org/ -> alla-2000-dalla.tsv.

Source: raw/scrape-diccionariu.alladixital.org/prefix-*.html.gz, the answers of the site's
"pallabres qu'entamen per" search, and cod-*.html.gz, single entries for words that are
themselves split prefixes ("al", "de", "pa"), fetched 2026-12-20 by fetch_alla-dalla.py (see
its manifest.tsv). The DALLA is monolingual: its definitions are in Asturian (gloss_lang ast;
Asturian has no ISO 639-1 code). An entry is printed

    <p><b>macarigüela, la:</b> <I>sust. </I>Sacavera, anfibiu del xéneru <I>Salamandra</I>
    [xeneralmente mariellu y negru y con rabu llargu]. <B>2 </B>... || <B>Phrase,</B> def.</p>

Headword: the bold head without its article (", la", ", el", ", l'", ", el/la") and
without the feminine and neuter endings (", -a, -o", ", -ora, -or (-oro)"): the masculine
form, as printed. Gloss: each numbered sense, tags removed, the Academy's square brackets
(the part of a definition that is context, not equivalent) kept as printed, a leading
usage label in italics ("pl.", "fig.") dropped, and the examples (italic sentences after
the definition's full stop) dropped, as is a closing "t. prnl." / "t. pl." note (also
pronominal, also plural) and the example that may follow it. "||" introduces a set phrase: its bold
phrase becomes a headword (pos phrase) with its own senses. Part of speech: the italic
label after the head (sust. noun, ax. adj, v. verb, alv. adv, ...). Some entries have their
italics inverted ("</I>v. <I>Afoscar. 2 ..."): read as if they were not. A head that only
points to another ("armoniosu: harmoniosu") gives that word as its gloss. The search
answers overlap; duplicate rows are dropped.

    python3 parse_alla-2000-dalla.py
"""
from __future__ import annotations

import gzip
import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-diccionariu.alladixital.org"
POS = {"sust": "noun", "ax": "adj", "v": "verb", "alv": "adv", "interx": "intj", "pron": "pron",
       "conx": "conj", "prep": "prep", "art": "det", "contr": "contr", "num": "num", "det": "det"}
ENTRY = re.compile(r"<p><b>(?P<head>.*?)</b>(?P<body>.*?)</p>", re.S | re.I)
ARTICLE = re.compile(r",\s*(?:el|la|lo|los|les|l’|l'|el/la|la/el|l’\(a\)|l’ \(a\))\s*(?:\(.*?\))?\s*:?\s*$", re.I)
ENDINGS = re.compile(r",\s*-.*$")


def text(fragment: str) -> str:
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return unicodedata.normalize("NFC", " ".join(html.unescape(fragment).split()))


def headwords(head: str) -> list[str]:
    head = text(head).rstrip(":").strip()
    head = ARTICLE.sub("", head)
    head = ENDINGS.sub("", head).strip(" ,:")
    head = re.sub(r"\s*\((?:-?\w{1,4})\)$", "", head)
    return [part.strip() for part in head.split(",") if part.strip()] if head else []


def senses(body: str) -> list[str]:
    found = []
    body = re.sub(r"(?<=[.\]])\s+(\d{1,2})\s+(?=[A-ZÁÉÍÓÚ\[*¡¿(])", r" <B>\1 </B>", body)  # "]. 2 Equivocar"
    for part in re.split(r"<B>\s*\d+\s*</B>", body):
        part = re.sub(r"^\s*<I>[^<]{1,25}</I>", "", part.strip())       # usage label: pl., fig.
        while True:                                                     # examples: italics after a full stop
            shorter = re.sub(r"([.!?»])\s*<I>(?:(?!</I>).)*</I>[.!?]?\s*$|([.!?»])\s*<I>(?:(?!</I>).)*</I>[.!?]?(?=\s*<I>)",
                             r"\1\2", part, flags=re.S)
            if shorter == part:
                break
            part = shorter
        gloss = re.sub(r"\s+t\.\s*(?:prnl|pl|sust|ax|v|intr|tr)\..*$", "", text(part))  # "t. prnl." + example
        gloss = gloss.strip(" ;,")
        if gloss and re.search(r"\w", gloss):
            found.append(gloss)
    return found


def main() -> None:
    rows, seen = [], set()

    def add(head: str, gloss: str, pos: str) -> None:
        gloss = gloss.lstrip(".,;: ")
        if gloss and (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((head, gloss, "ast", pos))

    for path in sorted(RAW.glob("prefix-*.html.gz")) + sorted(RAW.glob("cod-*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("utf-8", "replace")
        page = re.sub(r"<(/?)em>", r"<\1I>", re.sub(r"<(/?)strong>", r"<\1B>", page, flags=re.I), flags=re.I)
        page = re.sub(r"<(/?)i>", r"<\1I>", page).replace("&nbsp;", " ")
        page = re.sub(r"<(/?)b>", r"<\1B>", page)
        if "perfrecuente" in page:
            continue
        for match in ENTRY.finditer(page):
            body = match["body"]
            inverted = re.match(r"\s*</I>([^<]*)<I>(.*)$", body, re.S)   # "</I>v. <I>Afoscar. 2 ..."
            if inverted:
                body = f"<I>{inverted[1]}</I>" + re.sub(r"\s(\d)\s(?=[A-ZÁÉÍÓÚ¡¿\[*])", r" <B>\1 </B>",
                                                         inverted[2].replace("<I>", "").replace("</I>", ""))
            label = re.match(r"\s*<I>([^<]*)</I>", body) or re.match(       # or no italics at all
                r"\s*((?:sust|ax|v|alv|interx|pron|conx|prep|contr|art|num)\.(?:\s*(?:fam|aum|dim|occ)\.)*)\s", body)
            pos, degree = "", None
            if label:
                pos = POS.get(label[1].strip().split(".")[0].strip(), "")
                degree = re.search(r"\b(?:dim|aum)\.", label[1])   # "sust. dim. d'albarciu" keeps "dim."
                body = body[label.end():]
            main_part, *phrases = body.split("||")
            glosses = senses(main_part)
            if degree and glosses and re.match(r"(?:de|del|d’|d')\b", glosses[0]):
                glosses[0] = f"{degree[0]} {glosses[0]}"
            for head in headwords(match["head"]):
                for gloss in glosses:
                    add(head, gloss, pos)
            for phrase in phrases:
                bold = re.match(r"\s*<B>(.*?)</B>(.*)$", phrase, re.S | re.I)
                if not bold:
                    continue
                head = text(bold[1]).strip(" ,:")
                for gloss in senses(bold[2]):
                    if head:
                        add(head, gloss, "phrase")
    with (HERE / "alla-2000-dalla.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(rows), "rows,", len({row[0] for row in rows}), "headwords")


if __name__ == "__main__":
    main()
