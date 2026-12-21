#!/usr/bin/env python3
"""Brachet 1883, Dictionnaire du patois savoyard (Albertville) -> headword-gloss table.

Source: F. Brachet, *Dictionnaire du patois savoyard tel qu'il est parlé dans le canton
d'Albertville*, Albertville, 1883. archive.org item `DictionnaireDuPatoisSavoyard` (a Google
scan), OCR text raw/savoyard_albertville_djvu.txt
(https://archive.org/download/DictionnaireDuPatoisSavoyard/savoyard_albertville_djvu.txt).

The patois-French part (from `Abada` to "DICTIONNAIRE FRANÇAIS-PATOIS") has
articles `Cotària, n. f. Aiguillée de fil ou de laine.` Rows: each headword variant before the
part of speech (first letter lowered), gloss = the French up to the first full stop, its first
capital lowered. Endings given as variants (`Couet, ta`) are dropped and endings glued with a
hyphen are cut (`Coulan-na` -> `Coulan`); etymologies in parentheses are removed. The
French-patois part (spelling notes) is not used.

    python3 parse_brachet-1883-albertville.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "savoyard_albertville_djvu.txt"
OUT = HERE / "brachet-1883-albertville.tsv"
START = "\nAbada,"
STOP = "DICTION  NAI  RE"

POS = (r"(?:[n»w«hkm]|7i)\s?[.,]?\s*[mf/^][.^/]?\s*pl\.|(?:[n»w«hkm]|7i)\s?[.,]\s*[mf/^][.^/]?|n\s[mf]|v\s\.|v\\\\|\*'\.|adj\s\.|inter\s?j\s?\.|n\.\s*[mf]\.?\s*pl\.|n\.\s*[mf]\.?(?:\s*f\.)?|n\.\s*fi|tt\.\s*f\.|v\.\s*au\s*passé\.|p\.|s\.\s*m\.(?:\s*pl\.)?|s\.\s*f\.(?:\s*pl\.)?|s\.\s*m\.\s*et\s*f\.|s[mf]\.(?:\s*pl\.)?|smpl\.|sfpl\.|"
       r"v\.\s*[anr]\.|v\.\s*pr\.|v\.|adj\.(?:\s*et\s*s\.)?|adv\.|prép\.|conj\.|pron\.(?:\s*\w+\.)?|int\.|interj\.|"
       r"excl\.|art\.|part\.\s*p\.|loc\.\s*\w+\.|loc\.|pl\.")
ENTRY = re.compile(rf"^(?P<head>[^\s,.;:—\-–][^.;:]{{0,60}}?),\s*(?P<pos>{POS})\s*(?P<rest>.*)$")
ENDING = re.compile(r"-(?:a|oua|ua|ia|ya|da|ta|sa|za|ra|na|la|ye|e|ë|aye|âye|ire|ïre|euse|ze|che|chi)$")
PAGE = re.compile(r"^\s*[—-]\s*\d+\s*[—-]\s*$|^\s*\d+\s*$")


def lines_of_vocabulary():
    text = TXT.read_text(encoding="utf-8")
    start = text.find(START)
    stop = text.find(STOP, start)
    return text[start:stop].split("\n")


def entries():
    head = None
    for raw in lines_of_vocabulary():
        line = raw.strip().strip("`'")
        if not line or PAGE.match(line):
            continue
        m = ENTRY.match(line)
        if m and m.group("head")[0].isupper() and m.group("head")[1:2].islower():
            if head:
                yield head
            head = [m.group("head"), m.group("pos"), m.group("rest")]
        elif head:
            rest = head[2]
            if rest.endswith("¬"):
                head[2] = rest[:-1] + line
            elif rest.endswith("-") and not rest.endswith(" -"):
                head[2] = rest[:-1] + line
            else:
                head[2] = rest + " " + line
    if head:
        yield head


def variants(head: str):
    head = re.sub(r"\([^)]*\)", " ", head)
    out = []
    for part in re.split(r",|\bou\b|\bet\b|=", head):
        part = " ".join(part.split()).strip(" -")
        if not part or not re.search(r"[a-zà-ÿ]", part):
            continue
        if out and len(part) <= 3 and part[0].islower():
            continue  # feminine ending such as "ta", "a"
        if any(c.isdigit() for c in part) or len(part.split()) > 4:
            continue
        part = re.sub(r"(?<=[a-zà-ÿ])A(?![A-Z])", "â", part)  # the scan's â reads as A
        part = ENDING.sub("", part)  # convenablo-a -> convenablo
        out.append(part)
    return out


def gloss_of(rest: str) -> str:
    rest = rest.replace("¬ ", "")
    rest = re.sub(r"\s*Digitized\s+by\s+Google\s*(?:—\s*\d+\s*—)?\s*", " ", rest)  # the scan's page footer
    rest = re.sub(r"\((?:lat|b\.-lat|all|celt|germ|anc|vx|prov|fr|ital|it|esp|gr)[^)]*\)", "", rest)
    rest = re.sub(r"\([^)]*\)", "", rest)
    m = re.match(r"(.+?)(?:\.\s|\.$|$)", rest.strip())
    gloss = m.group(1) if m else rest
    gloss = " ".join(gloss.split()).strip(" ;,:—-")
    gloss = re.sub(r"\s+([;,])", r"\1", gloss)
    if len(gloss) > 1 and gloss[0].isupper() and not gloss[1].isupper():
        gloss = gloss[0].lower() + gloss[1:]
    return gloss


def norm_pos(pos: str) -> str:
    """The OCR reads `n. m.` as `». m.`, `w. m.`, `7i. m.`, `v.` as `*'.`: normalise."""
    pos = re.sub(r"\s+", "", pos)
    if re.match(r"^(?:[n»w«hkm]|7i)[.,]?[mf/^]", pos):
        gender = "f" if pos.rstrip(".pl")[-1:] in "f/^" or "f" in pos[1:3] else "m"
        return f"n.{gender}." + ("pl." if pos.endswith("pl.") else "")
    return {"v.": "v.", "*'.": "v.", "v\\": "v.", "adj.": "adj."}.get(pos, pos.replace("interj.", "interj."))


def main():
    rows, seen = [], set()
    for head, pos, rest in entries():
        gloss = gloss_of(rest)
        if not gloss or len(gloss) > 150 or not re.search(r"[a-zà-ÿ]{2}", gloss):
            continue
        for form in variants(head):
            form = unicodedata.normalize("NFC", form[0].lower() + form[1:])
            key = (form, gloss)
            if key not in seen:
                seen.add(key)
                rows.append((form, gloss, norm_pos(pos)))
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss, pos in rows:
            out.write(f"{form}\t{unicodedata.normalize('NFC', gloss)}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
