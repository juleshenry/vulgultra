#!/usr/bin/env python3
"""Vasnier, Petit dictionnaire du patois normand (1862) -> headword/gloss table.

Upper Norman of the arrondissement of Pont-Audemer (Eure). Source: L.-F.
Vasnier, Petit dictionnaire du patois normand en usage dans l'arrondissement de
Pont-Audemer, Rouen, 1862; archive.org `petitdictionnai00vasngoog` (Google
scan). An entry reads `HEADWORD, word class ; definition. Example.`, the
headword in small capitals, which every OCR misreads in its own way. Three
readings are compared:
  raw/vasnier-1862_headwords.tsv     ocr_headwords.py: each entry's text
                                     (Tesseract, French model) and a second
                                     reading of its headword limited to capitals
  raw/petitdictionnai00vasngoog_djvu.txt   the ABBYY text archive.org serves
and the entry's own examples, which often repeat the word (`Il a adiré son
livre` under ADIRER).

A headword is kept when two witnesses agree on it letter for letter (accents and
case ignored): the capitals reading, Tesseract's first word, any ABBYY headword,
or a word of the entry's body (for a verb, its participle: stem + é/i). It must
also fit the alphabetical run of its neighbours. The gloss is the definition up
to the first full stop, semicolon or dash; every word of it must be a French
form (data/sources/kaikki_full), so that glosses the OCR damaged fall out.
Headwords are lower-cased, in the spelling of the agreeing reading that has
accents.

    python3 parse_vasnier-1862-pont-audemer.py
"""
from __future__ import annotations

import bisect
import csv
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENTRIES = HERE / "raw" / "vasnier-1862_headwords.tsv"
ABBYY = HERE / "raw" / "petitdictionnai00vasngoog_djvu.txt"
OUT = HERE / "vasnier-1862-pont-audemer.tsv"
FRENCH = HERE.parents[1] / "kaikki_full"
LETTERS = "A-Za-zÀ-ÖØ-öø-ÿŒœ"
ELIDED = {"l", "d", "qu", "s", "n", "c", "j", "m", "t", "jusqu", "lorsqu", "puisqu", "quelqu", "etc"}
ENTRY = re.compile(r"^(?P<head>[^,;]{2,40}?)\s*,\s*(?:ou\s+[^,;]{2,30},\s*)?(?P<pos>[^;:]{1,22}?)\s*[;:]\s*(?P<body>.*)$")
POS = [(r"^(?:loc[.,]? ?)?adv", "adv"), (r"^pr[ée]p", "prep"), (r"^conj", "conj"), (r"^interj", "intj"),
       (r"^pron", "pron"), (r"^(?:adj|part)", "adj"), (r"^[sS58$][.,]", "noun"), (r"^[vV][.,]", "verb")]
NOT_GLOSS = re.compile(r"(?i)^(?:v\.|voy|voir|m[êe]me|id\.|se dit|s['’]emploie|on dit|syn|terme|mot |du lat|"
                       r"corruption|pour |dans |en )")


def fold(word: str) -> str:
    plain = unicodedata.normalize("NFD", word.lower())
    return "".join(ch for ch in plain if "a" <= ch <= "z")


def french_forms() -> set[str] | None:
    table, lemmas = FRENCH / "fr_forms.tsv", FRENCH / "fr.jsonl"
    if not table.is_file():
        return None
    forms: set[str] = set()
    for line in table.open(encoding="utf-8"):
        forms.update(part.lower() for part in line.rstrip("\n").split("\t"))
    if lemmas.is_file():
        for line in lemmas.open(encoding="utf-8"):
            forms.add(json.loads(line).get("word", "").lower())
    return forms


def known(gloss: str, forms: set[str] | None) -> bool:
    if forms is None:
        return True
    for token in re.findall(rf"[{LETTERS}]+", gloss):
        low = token.lower()
        if len(low) > 1 and low not in ELIDED and low not in forms and low.replace("oe", "œ") not in forms:
            return False
    return True


def abbyy_heads() -> set[str]:
    heads = set()
    text = unicodedata.normalize("NFC", ABBYY.read_text(encoding="utf-8"))
    for line in text.split("\n"):
        found = re.match(r"^\s*([^\s,;»]+(?: \([^)]*\))?)\s*[,»;.]", line)
        if found:
            heads.add(fold(re.sub(r"\(.*?\)", "", found.group(1))))
    return heads


def clean_head(text: str) -> str:
    text = re.sub(r"\s*\((?:s|se|S|SE)\s*['’]?\)", "", text)  # reflexive marker
    return re.sub(r"[,.;:]+$", "", text).strip(" -’'")


def main() -> None:
    forms = french_forms()
    known_heads = abbyy_heads()
    stats = {"entries": 0, "no-entry": 0, "no-agreement": 0, "gloss": 0}
    kept = []
    with ENTRIES.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE):
            stats["entries"] += 1
            text = unicodedata.normalize("NFC", re.sub(r"\s+", " ", row["line"])).strip()
            found = ENTRY.match(text)
            if not found:
                stats["no-entry"] += 1
                continue
            caps = clean_head(unicodedata.normalize("NFC", row["caps"]))
            tess = clean_head(found.group("head"))
            body = found.group("body")
            body_words = {fold(w) for w in re.findall(rf"[{LETTERS}]+", body)}
            choice = None
            for candidate in (caps, tess):
                key = fold(candidate)
                if len(key) < 2 or not re.fullmatch(rf"[{LETTERS}'’ -]+", candidate):
                    continue
                witnesses = sum([key == fold(caps), key == fold(tess), key in known_heads,
                                 key in body_words or (key[-1:] == "r" and (key[:-1] in body_words
                                                                           or key[:-2] + "e" in body_words))])
                if witnesses >= 2:
                    choice = candidate
                    break
            if choice is None:
                stats["no-agreement"] += 1
                continue
            # spelling: prefer a reading with accents among those that agree
            for other in (caps, tess):
                if fold(other) == fold(choice) and other.lower() != fold(other) and choice.lower() == fold(choice):
                    choice = other
            gloss = re.split(r"\.(?=\s|$)|;|\s[—–-]\s|«", body)[0].strip(" ,.:")
            gloss = re.sub(r"\s+,", ",", gloss)
            if (not gloss or len(gloss) > 160 or NOT_GLOSS.match(gloss) or not known(gloss, forms)
                    or not re.search(r"[a-zà-ÿ]{2}", gloss)):
                stats["gloss"] += 1
                continue
            pos = next((name for pattern, name in POS if re.search(pattern, found.group("pos").strip())), "")
            kept.append((choice.lower(), pos, gloss))

    keys = [fold(k[0])[:2] for k in kept]
    run, run_index, previous = [], [], {}
    for n, value in enumerate(keys):
        at = bisect.bisect_right(run, value)
        if at == len(run):
            run.append(value); run_index.append(n)
        else:
            run[at] = value; run_index[at] = n
        previous[n] = run_index[at - 1] if at else None
    keep, n = set(), run_index[-1] if run_index else None
    while n is not None:
        keep.add(n)
        n = previous[n]

    rows, seen = [], set()
    for i, (head, pos, gloss) in enumerate(kept):
        if i in keep and (head, gloss) not in seen:
            seen.add((head, gloss))
            rows.append((unicodedata.normalize("NFC", head), gloss, pos))
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss, pos in rows:
            out.write(f"{head}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")
    print("  entries", stats["entries"], "| dropped: not an entry", stats["no-entry"], "| readings disagree",
          stats["no-agreement"], "| gloss", stats["gloss"], "| out of alphabetical run", len(kept) - len(keep))


if __name__ == "__main__":
    main()
