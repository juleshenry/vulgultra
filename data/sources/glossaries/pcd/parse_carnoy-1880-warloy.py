#!/usr/bin/env python3
"""Carnoy, Vocabulaire du patois picard parlé à Warloy-Baillon (Somme), c. 1880 -> table.

Input: raw/scrape-warloy.baillon.free.fr/page_*.htm, the vocabulary pages of
http://warloy.baillon.free.fr/ (fetched December 2026), a transcription of Henry Carnoy's
unpublished manuscript (written about 1880: its introduction says Jouancoux's *Études*
"ne sont encore arrivées qu'à la lettre E"), published online by Chés Diseux d'Achteure and
Ch'Lanchron.

Each page is a table, one row per article: `<td>form</td><td>gloss</td>`. The form is in
Carnoy's own phonetic spelling (`bâjė`, `baǩę`, `bastrẽg’`), the site's tooltip giving a
modern Picard spelling (`bajeu`, `batchet`); the table keeps Carnoy's form, as attested.
Rows: headword = the form, a bracketed phrase frame filled in (`bâba (a —)` -> `a bâba`,
`s’risiė (yü ũ —)` -> `yü ũ s’risiė`); gloss = the definition after the gender (`m.`, `f.`,
`f, plur.`) and after a literal sense in brackets (`pipolę m. (pied de poulet). nom vulgaire
d’une renoncule`), up to the first full stop, `;` kept inside as `,` (synonyms of one sense). Examples (`On dit prov. ...`) and
remarks come after the first full stop and are not kept; notes on a form (`3e personne du
sing. ...`), `même sens que ...` and phrase explanations (`... signifie : ...`) are not rows. pos: noun when a gender is given.

    python3 parse_carnoy-1880-warloy.py
"""
from __future__ import annotations

import html
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-warloy.baillon.free.fr"
OUT = HERE / "carnoy-1880-warloy.tsv"

ROW = re.compile(r"<tr>\s*<td[^>]*>(.*?)</td>\s*<td[^>]*>(.*?)(?=</td>|<tr>|</table>)", re.S)
GENDER = re.compile(r"^(?:(?:[mf]|m\.\s*et\s*f)[.,]\s*(?:plur\.|pl\.)?\s*)")


def plain(fragment: str) -> str:
    fragment = re.sub(r"<span[^>]*class=\"nw\"[^>]*>.*?</span>", " ", fragment, flags=re.S)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return " ".join(html.unescape(fragment).replace("\xa0", " ").split())


def main() -> None:
    rows, seen = [], set()
    for path in sorted(RAW.glob("page_*.htm")):
        page = unicodedata.normalize("NFC", path.read_bytes().decode("utf-8", "replace"))
        for form_html, gloss_html in ROW.findall(page):
            form = plain(form_html)
            frame = re.search(r"\(([^)]*—[^)]*)\)?", form)
            form = re.sub(r"\s*\([^)]*\)?\s*", " ", form).strip(" .,")
            if frame:                                   # `bâba (a —)` -> `a bâba`
                form = " ".join(frame.group(1).replace("—", form).split())
            if not form or len(form.split()) > 3 or re.search(r"[0-9=]", form):
                continue
            text = plain(gloss_html)
            pos = "noun" if GENDER.match(text) else ""
            text = GENDER.sub("", text)
            text = re.sub(r"^\([^)]*\)\.?\s*", "", text)        # literal sense first: `(pied de poulet). nom vulgaire ...`
            gloss = re.split(r"(?<![A-Z])\.(?:\s|$)", text, maxsplit=1)[0]
            gloss = re.sub(r"\s*;\s*", ", ", gloss).strip(" ,:;.")
            gloss = re.sub(r",? au fém$", "", gloss)
            if not re.search(r"[a-zà-ÿ]{2}", gloss) or len(gloss.split()) > 20 or re.match(r"(?i)(voy|v\.|voir|même sens|\d)", gloss) \
                    or "signifie" in gloss or " — " in gloss:
                continue
            if (form, gloss) in seen:
                continue
            seen.add((form, gloss))
            rows.append((form, gloss, pos))
    with OUT.open("w", encoding="utf-8") as fh:
        fh.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss, pos in rows:
            fh.write(f"{form}\t{gloss}\tfr\t{pos}\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
