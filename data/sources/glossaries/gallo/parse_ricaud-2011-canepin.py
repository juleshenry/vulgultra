#!/usr/bin/env python3
"""Ricaud, *Mon canepin de galo* (v3.2, 2011) -> headword-gloss table.

A thematic Gallo-French lexicon, two columns: Gallo on the left, French on
the right. raw/ricaud_mon_canepin_de_galo.pdf is the archive.org copy
(item `galocanepin`); raw/ricaud_mon_canepin_de_galo.txt is `pdftotext -layout`
of it, which this script reads.

Rules:
- Each page is split at the column where its French column starts (the most
  frequent start column of a second field on that page); a line with no text
  at that column is not a pair and is skipped (running text, examples).
- A Gallo cell listing variants with commas ("Le mo, le moqe, le bé, la goule")
  gives one row per variant, all with the whole French cell as gloss; when
  both cells have the same number of comma-separated parts ("Un ecolier, ene
  ecolière / Un enseignant, une enseignante") they are paired in order.
- A leading article (un, ene, le, la, l', les, des, dou, du) is taken off the
  Gallo form, and the French article off the gloss; bracketed labels such as
  "(f.)", "(vi)", "(fig.)" are taken off the headword. Theme titles printed in
  capitals ("LA RELIJION  LA RELIGION") are lower-cased and kept.
- Cells of more than six words (sentences) are dropped.

    python3 parse_ricaud-2011-canepin.py
"""
from __future__ import annotations

import collections
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "ricaud_mon_canepin_de_galo.txt"
OUT = HERE / "ricaud-2011-canepin.tsv"

GALLO_ART = re.compile(r"^(?:(?:un|ene|eune|le|la|les|des|dou|du)\s+|l')(?=\S)", re.I)
FR_ART = re.compile(r"^(?:(?:un|une|le|la|les|des|du|de la)\s+|l')(?=\S)", re.I)
LABEL = re.compile(r"\s*\((?:[a-z]{1,5}\.?(?:\s*[a-z]{1,5}\.?)?|(?:f|m|pl)\.[^)]*)\)\s*", re.I)
FOOTER = re.compile(r"Canepin de Galo", re.I)


def norm(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("’", "'").replace("‘", "'")
    return " ".join(text.split())


def strip_art(text: str, pattern: re.Pattern) -> str:
    # "l'" glues to the noun; others are separate words
    m = pattern.match(text)
    if not m:
        return text
    rest = text[m.end():]
    return rest if rest else text


def split_commas(text: str) -> list[str]:
    """Split at commas that are not inside brackets."""
    parts, depth, cur = [], 0, ""
    for ch in text:
        depth += ch == "("
        depth -= ch == ")" and depth > 0
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return parts


def second_field_starts(line: str):
    for m in re.finditer(r"\S\s{2,}(?=\S)", line):
        yield m.end()


def split_pages(text: str):
    return text.split("\f")


def pairs():
    for page in split_pages(SRC.read_text(encoding="utf-8"))[1:]:  # page 1 is the cover
        lines = [ln.rstrip() for ln in page.split("\n")]
        starts = collections.Counter()
        for ln in lines:
            if FOOTER.search(ln):
                continue
            for s in second_field_starts(ln):
                if s >= 20:
                    starts[s] += 1
        if not starts:
            continue
        # allow the column to drift by a character or two
        col, _ = starts.most_common(1)[0]
        for ln in lines:
            if FOOTER.search(ln) or len(ln) <= col - 2:
                continue
            cut = None
            for c in (col, col - 1, col + 1, col - 2, col + 2):
                if 1 < c < len(ln) and ln[c - 2:c] == "  " and ln[c] != " " and ln[:c].strip():
                    cut = c
                    break
            if cut is None:
                continue
            left, right = ln[:cut].strip(), ln[cut:].strip()
            if not left or not right or "   " in right:
                continue
            yield left, right


def rows():
    seen = set()
    for left, right in pairs():
        left, right = norm(left), norm(right)
        caps = left.isupper() and right.isupper()
        if caps:
            left, right = left.lower(), right.lower()
        if len(left.split()) > 6 or len(right.split()) > 8:
            continue
        heads = split_commas(left)
        glosses = split_commas(right)
        if len(heads) > 1 and len(heads) == len(glosses):
            pairs_ = list(zip(heads, glosses))  # "Un ecolier, ene ecolière / Un enseignant, une enseignante"
        else:
            pairs_ = [(h, right) for h in heads]
        for variant, gloss in pairs_:
            gloss = strip_art(gloss.strip(), FR_ART)
            head = LABEL.sub(" ", variant).strip(" .;:")
            head = strip_art(head, GALLO_ART).strip()
            if not head or not any(ch.isalpha() for ch in head) or not gloss:
                continue
            if head[0].isupper() and not head[1:2].isupper():
                head = head[0].lower() + head[1:]
            g = gloss[0].lower() + gloss[1:] if gloss[:1].isupper() and not gloss[1:2].isupper() else gloss
            key = (head, g)
            if key in seen:
                continue
            seen.add(key)
            yield head, g


def main() -> None:
    out = list(rows())
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss in out:
            fh.write(f"{head}\t{gloss}\tfr\t\n")
    print(f"{OUT.name}: {len(out)} rows, {len({h for h, _ in out})} headwords")


if __name__ == "__main__":
    main()
