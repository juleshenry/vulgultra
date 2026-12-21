#!/usr/bin/env python3
"""Delboulle, Glossaire de la vallée d'Yères (1876) -> headword/gloss table.

Upper Norman of the Yères valley (Seine-Maritime, near Le Tréport). Source:
A. Delboulle, Glossaire de la vallée d'Yères, pour servir à l'intelligence du
dialecte haut-normand et à l'histoire de la vieille langue française, Le Havre,
1876; archive.org `glossairedelaval00delbuoft` (University of Toronto scan).
Input: raw/glossairedelaval00delbuoft_djvu.txt, the ABBYY text archive.org
serves (clean: one column, accents kept).

An entry reads `HEADWORD[, VARIANT], word class. — Definition : « example »`.
The gloss is the definition up to the first colon, guillemet or full stop,
joined across at most three following lines. Kept only when:
  * the headword is in capitals, has no digit or stray sign;
  * the headword fits the alphabetical run of its neighbours (first two
    letters, accents ignored), which drops misread headwords;
  * the definition is not a cross-reference (`V. ...`, `Même sens que ...`).
Feminine endings printed after the headword (`, ÈRE`, `, EUSE`) are dropped;
other capitalised variants are kept as headwords of their own. Headwords are
lower-cased; the gloss keeps the book's spelling with its first letter
lower-cased (not for proper nouns).

    python3 parse_delboulle-1876-yeres.py
"""
from __future__ import annotations

import bisect
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "glossairedelaval00delbuoft_djvu.txt"
OUT = HERE / "delboulle-1876-yeres.tsv"
FRENCH = HERE.parents[1] / "kaikki_full"
LETTERS = "A-Za-zÀ-ÖØ-öø-ÿŒœ"
ELIDED = {"l", "d", "qu", "s", "n", "c", "j", "m", "t", "jusqu", "lorsqu", "puisqu", "quelqu", "etc"}

CAPS = "A-ZÀ-ÖØ-ÞŒÆ"
HEADTERM = rf"[{CAPS}][{CAPS}'’\- ]*[{CAPS}]"
ENTRY = re.compile(
    rf"^({HEADTERM}(?: ?\((?:s['’]|se|en|à|la|le|les|l['’]|y)\))?)"  # headword
    rf"((?: ?, ?[{CAPS}][{CAPS}'’\- ]*[{CAPS}](?: ?\([^)]{{1,8}}\))?(?=[ ,]))*)"  # capitalised variants / endings
    r" ?[,.] ?([^—]{1,30}?) ?— ?(.*)$")
SUFFIX = re.compile(r"^(?:I?[ÈE]RE|EUSE|EUX|E?TTE|ESSE|ÉE|E|IVE|ELLE|ENNE|ONNE|OTTE|OTE|INE|ANTE|ENTE|ARDE|"
                    r"AUDE|ASSE|OUSE|IÈRE|RESSE|ÉRESSE|TRICE|IÉE|AISE|OISE|EAUX|AUX|S)$")
POS = [(r"^loc\.? ?adv|^adv", "adv"), (r"^loc\.? ?pr|^pr[ée]p", "prep"), (r"^conj", "conj"),
       (r"^interj", "intj"), (r"^pron", "pron"), (r"^adj|^part", "adj"),
       (r"^n\.? ?pr", "propn"), (r"^[nu1][.,]? ?|^nom", "noun"), (r"^[vV]", "verb"), (r"^loc", "")]
NOT_GLOSS = re.compile(r"(?i)^(?:v\.|voy|voir|m[êôe]me|id\.|se dit|s['’]emploie|on dit|syn|comme |dans |en |au fém|"
                       r"se conjugue|usité|terme|mot |du lat|etym|dériv|corruption)")
# The book prints an initial capital É without its accent (EGRAFIGNER, ECOLE): restore it where French
# spelling demands it, i.e. before a single consonant (or consonant + l/r, ch, ph, gn) and a vowel.
INITIAL_E = re.compile(r"^e(?=(?:[bcdfgjkpqtvz][lr]?|[lr](?![lr])|ch|ph|gn)[aeiouyàâäéèêëîïôöûüœ])")


def fold(word: str) -> str:
    plain = unicodedata.normalize("NFD", word.lower())
    return "".join(ch for ch in plain if "a" <= ch <= "z")


def lines() -> list[str]:
    text = unicodedata.normalize("NFC", SRC.read_text(encoding="utf-8"))
    rows = [re.sub(r"\s+", " ", line).strip() for line in text.split("\n")]
    start = next(i for i, line in enumerate(rows) if line.startswith("A, Al, pron."))
    end = next(i for i, line in enumerate(rows) if line.startswith("Havre. — Imprimerie"))
    return rows[start - 3:end]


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


def accent_first(gloss: str, forms: set[str] | None) -> str:
    """The book prints capitals without accents (`Ecouter`): restore é on the first word."""
    first = re.match(rf"[{LETTERS}]+", gloss)
    if forms and first and first.group().lower().startswith("e"):
        word = first.group().lower()
        if word not in forms and ("é" + word[1:]) in forms:
            return "é" + gloss[1:]
    return gloss


def known(gloss: str, forms: set[str] | None) -> bool:
    """Every word of the gloss is a French form: glosses the OCR damaged fall out."""
    if forms is None:
        return True
    for token in re.findall(rf"[{LETTERS}]+", gloss):
        low = token.lower()
        if len(low) > 1 and low not in ELIDED and low not in forms and low.replace("oe", "œ") not in forms:
            return False
    return True


def gloss_of(body: str) -> str:
    body = re.split(r"\s?[:«»;]|\.(?=\s|$)| — |\(", body)[0]
    return re.sub(r"\s+", " ", body).strip(" ,.-—")


def candidates():
    rows = lines()
    for i, line in enumerate(rows):
        found = ENTRY.match(line)
        if not found:
            continue
        head, variants, pos_text, body = found.groups()
        extra = 1
        while not re.search(r"[:«;]|\.(?:\s|$)", body) and extra <= 3 and i + extra < len(rows):
            nxt = rows[i + extra]
            if not nxt or ENTRY.match(nxt):
                break
            body = body[:-1] + nxt if body.endswith("-") else body + " " + nxt
            extra += 1
        heads = [head]
        for variant in re.split(r" ?, ?", variants.strip(" ,")):
            bare = re.sub(r"\s*\([^)]*\)", "", variant).strip()
            if bare and not SUFFIX.match(bare) and len(fold(bare)) >= 3:
                heads.append(variant.strip())
        yield heads, pos_text, body.strip()


def main() -> None:
    stats = {"entries": 0, "gloss": 0, "head": 0, "unknown": 0}
    forms = french_forms()
    kept = []
    for heads, pos_text, body in candidates():
        stats["entries"] += 1
        if any(re.search(r"\d", h) for h in heads):
            stats["head"] += 1
            continue
        gloss = gloss_of(body)
        if not gloss or NOT_GLOSS.match(gloss) or len(gloss) > 160 or not re.search(r"[a-zà-ÿ]{2}", gloss):
            stats["gloss"] += 1
            continue
        pos = next((name for pattern, name in POS if re.search(pattern, pos_text.strip())), "")
        gloss = gloss.replace("•", "").replace("■", "").strip(" ,")
        if pos != "propn" and len(gloss) > 1 and re.match(r"^.['’]?[a-zà-ÿ]", gloss):
            gloss = accent_first(gloss[0].lower() + gloss[1:], forms)
        if not known(gloss, forms):
            stats["unknown"] += 1
            continue
        kept.append((heads, pos, gloss))

    keys = [fold(k[0][0])[:2] for k in kept]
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
    for i, (heads, pos, gloss) in enumerate(kept):
        if i not in keep:
            continue
        for head in heads:
            head = INITIAL_E.sub("é", unicodedata.normalize("NFC", head.lower()))
            row = (head, gloss, pos)
            if row not in seen:
                seen.add(row)
                rows.append(row)
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss, pos in rows:
            out.write(f"{head}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")
    print("  entries", stats["entries"], "| dropped: headword", stats["head"], "| gloss", stats["gloss"], "| gloss not French", stats["unknown"],
          "| out of alphabetical run", len(kept) - len(keep))


if __name__ == "__main__":
    main()
