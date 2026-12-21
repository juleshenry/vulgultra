#!/usr/bin/env python3
"""Dawson and Smirnova, *Dictionnaire fondamental français-picard* (ARLP, 2020),
33-page extract -> headword-gloss table.

The extract (raw/dawson_smirnova_2020_dffp_extract.pdf; "Tous droits ...
réservés") holds the front matter and the entries `à` to `baisser`, French ->
Picard in the Feller-Carton based spelling:
    acheter v.tr (acquérir) acater. As-tu acheté le sucre ? t'os acaté du chuke ? ...
raw/dawson_smirnova_2020_dffp_extract.txt is `pdftotext` (reading order) of it.

Rules: an entry starts on a line "french pos ..." (pos n.m, n.f, v.tr, v.i,
adj, adv, prép, ...); "— S'abandonner v. pr ..." sub-entries too. Each
numbered sense "1. (definition) translations. Examples" gives its
translations: the text after the bracketed definition up to the first full
stop, split at commas, semicolons and "!"; bracketed notes ("(litt. avaler)",
"(VI)" area codes) are cut; "a/b" alternatives are expanded ("aler/daler aveuc"
-> "aler aveuc", "daler aveuc"; suffix variants "ahoker/-tcher" keep the first
form only). Translations of more than four words are dropped. Gloss = the
French headword.

    python3 parse_dawson-2020-dffp-extract.py
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "dawson_smirnova_2020_dffp_extract.txt"
OUT = HERE / "dawson-2020-dffp-extract.tsv"

POS = (r"(?:n\.m|n\.f|n\.|v\.tr|v\.i|v\.intr|v\.\s?pr|adj|adv|prép\.?|conj|interj|loc\.\s?\w+\.?|"
       r"pron\.?(?:\s?(?:pers|dém|rel|indéf|interr)\.?)?|num|art\.\s?(?:contr|déf|indéf|part)\.?)")
START = re.compile(rf"^(?P<sub>—\s*)?(?P<fr>[A-Za-zàâçéèêëîïôûùüœÀÉ’'\- ]+?)\s+(?:1\.\s*)?(?P<pos>{POS})(?=[\s(]|$)\s*(?P<rest>.*)$")
NOISE = re.compile(r"^\d+$|DFP\.indd|^\d\d/\d\d/\d{4}")


def body_lines():
    started = False
    for line in SRC.read_text(encoding="utf-8").replace("\f", "\n").split("\n"):
        line = unicodedata.normalize("NFC", line.strip()).replace("’", "'")
        if not line or NOISE.search(line):
            continue
        if line.startswith("à prép."):
            started = True
        if started:
            yield line


def entries():
    fr = pos = None
    buf: list[str] = []
    for line in body_lines():
        m = START.match(line)
        if m and (m.group("sub") or m.group("fr")[:1].islower()) and len(m.group("fr").split()) <= 4:
            if fr:
                yield fr, pos, " ".join(buf)
            fr, pos, buf = m.group("fr").strip(), m.group("pos"), [m.group("rest")]
        elif fr:
            buf.append(line)
    if fr:
        yield fr, pos, " ".join(buf)


def strip_brackets(text: str) -> str:
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"\([^()]*\)", " ", text)
    text = text.split("(")[0]  # a bracket left open where the definition ran on ("par ex.")
    return " ".join(text.split())


def expand(item: str):
    tokens = item.split()
    choices = []
    for tok in tokens:
        alts = [a for a in tok.split("/") if a and not a.startswith("-")]
        choices.append(alts or [tok.split("/")[0]])
    for combo in itertools.islice(itertools.product(*choices), 8):
        yield " ".join(combo)


def translations(body: str):
    # cut the "— Sub-entry" parts off: they are entries of their own
    body = body.split("—")[0]
    for sense in re.split(r"(?:^|\s)\d\.\s", body):
        sense = sense.strip()
        if not sense:
            continue
        sense = re.sub(r"^(?:v\.\s?\w+\.?|adj|adv|interj|prép\.?)\s+", "", sense)  # "2. v.i (...)"
        sense = re.sub(r"/\s+", "/", sense)
        if sense.startswith("("):
            depth = 0
            for i, ch in enumerate(sense):
                depth += (ch == "(") - (ch == ")")
                if depth == 0:
                    sense = sense[i + 1:]
                    break
        head = re.split(r"\.(?:\s|$)", sense, maxsplit=1)[0]
        head = strip_brackets(head)
        for item in re.split(r"\s*[,;!]\s*", head):
            item = item.strip(" .:•")
            if not item or len(item.split()) > 4 or not any(c.isalpha() for c in item):
                continue
            if re.search(r"\b(?:ne se traduit|voir|cf)\b", item):
                continue
            yield from expand(item)


def main() -> None:
    rows, seen = [], set()
    for fr, pos, body in entries():
        fr_word = fr[0].lower() + fr[1:]
        for word in translations(body):
            word = " ".join(word.split())
            if (word, fr_word) not in seen:
                seen.add((word, fr_word))
                rows.append((word, fr_word, pos.replace(" ", "")))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, pos in rows:
            fh.write(f"{word}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
