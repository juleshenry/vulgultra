#!/usr/bin/env python3
"""micura.it German-Ladin dictionary pages  ->  micura-2026.badiot.tsv, micura-2026.gherdeina.tsv

Source: the dictionaries of the Istitut Ladin Micurà de Rü, San Martin de Tor,
https://www.micura.it/la/dizionars/{vb,gh}/dlplus: Val Badia (badiot) and Gherdëina
(gherdëina), German to Ladin. fetch_micura.py stores every result page of a starts-with
search per German initial in raw/scrape-micura/{vb,gh}/ (20 entries a page). An entry:

    <span class='dstich'>Abendmahl</span><i> n</i><i> sost.</i>
    <span class='dsempraez'> (Abendessen)</span><span class='rstich'>cëna</span> (cënes)<i> f</i>

German headword, its gender and part of speech, a German note, the Ladin equivalent,
its inflected forms, its gender. Rows: the Ladin equivalent as headword, the German
headword as gloss (with its note in brackets when there is one), gloss_lang de, pos from
the German part of speech (sost. noun, vb. verb, adj. adj, adv. adv, num. num, praep.
prep, pron. pron, interj. interj, conj. conj; nom. propr. noun).

Clean-up, all mechanical: a feminine ending in brackets is dropped from both sides
("analist(-a)" -> "analist", "Analytiker(-in)" -> "Analytiker"); a Ladin side holding
several equivalents separated by ";" gives a row for each ("alfabeticamënter; do
l'alfabet"); a bracketed note on the Ladin side is dropped ("imagaziné (te n post sigü)" ->
"imagaziné"). Multi-word equivalents are kept as printed.

The crawl is resumable; this parser reads whatever pages are on disk, and the table covers
the German initials whose pages were all fetched (raw/scrape-micura/_counts.json lists them).

    python3 parse_micura.py
"""
from __future__ import annotations

import csv
import gzip
import html
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-micura"
VALLEYS = {"vb": "badiot", "gh": "gherdeina"}
POS = [("sost", "noun"), ("nom. propr", "noun"), ("vb", "verb"), ("adj", "adj"), ("adv", "adv"), ("num", "num"),
       ("praep", "prep"), ("präp", "prep"), ("pron", "pron"), ("interj", "interj"), ("konj", "conj"), ("conj", "conj"),
       ("art", "det")]
ENTRY = re.compile(r"<a [^>]*>(?P<de>.*?)</a></span>(?P<tags>.*?)<span class='dsempraez'>(?P<note>.*?)</span>"
                   r"<span class='rstich'>(?P<lld>.*?)</span>", re.S)


def text(fragment: str) -> str:
    fragment = html.unescape(re.sub(r"<[^>]*>", " ", fragment))
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", fragment)).strip()


def drop_ending(word: str) -> str:
    return re.sub(r"\s*\(-[^()]*\)", "", word).strip()


def pos_of(tags: str) -> str:
    labels = [text(label) for label in re.findall(r"<i>(.*?)</i>", tags)]
    label = labels[-1].lower() if labels else ""
    return next((name for mark, name in POS if label.startswith(mark)), "")


def rows_of(folder: Path) -> list[tuple[str, str, str, str]]:
    rows, seen = [], set()
    for path in sorted(folder.glob("*.html.gz")):
        page = gzip.decompress(path.read_bytes()).decode("utf-8", errors="replace")
        for chunk in page.split("<span class= 'dstich'>")[1:]:
            match = ENTRY.match(chunk.split("<br/>", 1)[0])
            if not match:
                continue
            german = drop_ending(text(match.group("de")))
            note = text(match.group("note"))
            gloss = f"{german} {note}" if note else german
            pos = pos_of(match.group("tags"))
            for ladin in text(match.group("lld")).split(";"):
                ladin = drop_ending(re.sub(r"\s*\([^()]*\)", "", ladin)).strip(" ,")
                if not ladin or not german or not re.search(r"[^\W\d_]", ladin):
                    continue
                row = (ladin, gloss, "de", pos)
                if row not in seen:
                    seen.add(row)
                    rows.append(row)
    return rows


def main() -> None:
    counts = json.loads((RAW / "_counts.json").read_text()) if (RAW / "_counts.json").exists() else {}
    for valley, name in VALLEYS.items():
        folder = RAW / valley
        if not folder.is_dir():
            continue
        rows = rows_of(folder)
        target = HERE / f"micura-2026.{name}.tsv"
        with target.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            writer.writerows(rows)
        done = "".join(letter for letter in counts.get(valley, {}) if len(letter) == 1)
        print(target.name, len(rows), "rows,", len({row[0] for row in rows}), "headwords; initials complete:", done)


if __name__ == "__main__":
    main()
