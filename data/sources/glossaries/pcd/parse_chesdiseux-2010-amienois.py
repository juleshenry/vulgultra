#!/usr/bin/env python3
"""Chés Diseux d'Achteure, "Chés mots d'éch Baroumoaite" -> headword/gloss table (Picard, Amiénois).

Input: raw/scrape-ches.diseux.free.fr/mots_*.htm, the pages of
http://ches.diseux.free.fr/vrac/mots_0.htm ... mots_u-z.htm (fetched December 2026): the word list
of the site's webmaster, "les mots que j'ai utilisés dans les tchuins d'ziu" since 1998, his
Picard being that of Ferrières, Ville-le-Marclet and Dreuil-Hamel (Somme, west of Amiens).
Words spelt the same in Picard and French were left out by the author. The year in the file
name is a rough date of the list (1998 onwards).

An entry: `<span class="cab">headword</span> pos : gloss ; <i>example</i> (translation).`, and
sometimes a second `pos : gloss` part (`baler v.t. : verser ; v.i. : se renverser.`). Rows: one per
`pos : gloss` part, gloss up to the first `;`, full stop or example; cross-references
(`conjug. cf. ...`, `voir ...`, `conc. ...`) and bracketed remarks are not glosses. A bracketed
frame is filled in (`atchénir (s’–)` -> `s’atchénir`), a feminine ending is not a row
(`glorimeu, euse`), other comma-separated forms are one row each (`éj, j’`). The `.` inside `balein.ne`, `baïon.nette` is the
author's mark for a nasal vowel followed by n, kept as written.

    python3 parse_chesdiseux-2010-amienois.py
"""
from __future__ import annotations

import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-ches.diseux.free.fr"
OUT = HERE / "chesdiseux-2010-amienois.tsv"

ENTRY = re.compile(r'<span class="cab">(.*?)</span>\s*<span class="nb">.*?</span>(.*?)(?=<p class="v">|</body>|$)', re.S | re.I)
PART = re.compile(r"(?:^|;\s*)(?P<pos>(?:(?:s|v|adj|adv|prép|conj|pron|interj|int|loc|art|num|n|nom)\.\s*(?:[a-z]{1,4}\.\s*)*(?:pl\.\s*)?)+)\s*:\s*(?P<gloss>[^;]*)")
POSMAP = {"s": "noun", "n": "noun", "nom": "noun", "v": "verb", "adj": "adj", "adv": "adv", "prép": "prep",
          "conj": "conj", "pron": "pron", "interj": "intj", "int": "intj", "art": "det", "num": "num"}


def plain(fragment: str) -> str:
    fragment = re.sub(r"<i>.*?</i>", " \u0001 ", fragment, flags=re.S)   # examples -> stop mark
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return " ".join(html.unescape(fragment).replace("\xa0", " ").replace("\xad", "").split())


def heads_of(head: str) -> list[str]:
    """`atchénir (s’–)` -> `s’atchénir`; `monction (d’leune)` -> `monction d’leune`;
    `glorimeu, euse` -> `glorimeu`; `éj, j’` -> both."""
    m = re.match(r"^(.*?)\s*\(([^)]*)\)\s*$", head)
    if m:
        word, frame = m.groups()
        if "–" in frame:
            head = re.sub(r"(?<=[’'])\s*–", word, frame).replace("–", word)
        else:
            head = f"{word} {frame}"
    parts = [p.strip() for p in head.split(",") if p.strip()]
    out = [parts[0]] if parts else []
    for p in parts[1:]:
        if len(p) <= 4 and len(parts[0]) > len(p) + 1 and p[:1] in "eéiè":
            continue                                    # feminine ending
        out.append(p)
    return [" ".join(h.split()) for h in out if not re.search(r"[()\[\]]", h)]


def main() -> None:
    rows, seen = [], set()
    for path in sorted(RAW.glob("mots_*.htm")):
        page = unicodedata.normalize("NFC", path.read_bytes().decode("utf-8", "replace"))
        for head_html, body in ENTRY.findall(page):
            head = plain(head_html).strip(" ,.")
            if not head or "\u0001" in head or len(head.split()) > 4:
                continue
            heads = heads_of(head)
            text = plain(body)
            for m in PART.finditer(text):
                pos = POSMAP.get(m.group("pos").split(".")[0].strip(), "")
                gloss = m.group("gloss").split("\u0001")[0]
                gloss = re.split(r"\.(?:\s|$)|\(conjug|\s\[", gloss)[0]
                gloss = re.sub(r"(?:,\s*(?:conc|cf|voir))+$", "", gloss.strip(" ,.:")).strip(" ,.:")
                if not re.search(r"[a-zà-ÿ]{2}", gloss) or re.match(r"(?i)(voir|cf\b|conc\b|conjug)", gloss) \
                        or len(gloss.split()) > 15:
                    continue
                for h in heads:
                    if (h, gloss) not in seen:
                        seen.add((h, gloss))
                        rows.append((h, gloss, pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for head, gloss, pos in rows:
            fh.write(f"{head}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
