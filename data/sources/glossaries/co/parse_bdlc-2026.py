#!/usr/bin/env python3
"""Banca di Dati di a Lingua Corsa (BDLC, Università di Corsica) → headword–gloss tables.

`raw/scrape-bdlc/` holds the site's own thematic-search pages and answer JSON, fetched
2026-12-20 by `crawl_bdlc.py` from https://bdlc.univ-corse.fr/:

    sub-T-S.html     the questions of sub-theme S, with English labels:
                     <option value='?page=theme&theme=3&id=4&idque=58' >'barley'</option>
    answers/Q.json   the answers to question Q, one per locality:
                     {"getLemme": "cane (u) n.m.", "getCommuneL": "Luri", "getFormePhonique": ...}

The headword is the answer's lemma (the BDLC's normalised spelling), without its article `(u)`,
`(a)`, `(l')`, its part of speech (`n.m.`, `vb.`, `loc.`) and the point marks `(b.)`, `(s)`.
The gloss is the question's English label without its quotes and parentheses (`'tool' used to
thresh wheat`, `central part of the 'yoke'`); a verb gives `to` + the quoted verb (`he is wheezing
'wheeze (to)'` → `to wheeze`), and a label that is a sentence (`(he is) 'affectionate'`) or longer
than eight words gives only its quoted words. A row per distinct headword–gloss pair.

Tables by where the answer was recorded:

    co/bdlc-2026.tsv            the Corsican points (all of Corsica but Bonifacio)
    co/bdlc-2026-sardinia.tsv   La Maddalena (Gallurese) and Sassari (Sassarese): Corsican-type
                                varieties of Sardinia, kept apart as in sc/spano-1851-{gall,sass}
    co/bdlc-2026-bonifacio.tsv  Bonifacio, whose dialect is Ligurian, not Corsican

    python3 data/sources/glossaries/co/parse_bdlc-2026.py
"""

from __future__ import annotations

import csv
import html
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-bdlc"
SARDINIA = {"La Maddalena", "Sassari"}
LIGURIAN = {"Bonifacio"}
POS = re.compile(r"^(?:n\.|vb\b|loc\b|adj\b|adv\b|pron\b|prep\b|conj\b|interj\b|art\b|num\b|part\b|pp\b)")


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def gloss_of(label: str) -> str:
    label = nfc(html.unescape(label))
    quoted = re.findall(r"(?:^|(?<=[\s(]))'(.+?)'(?=$|[\s,).;:s])", label)
    if quoted and re.search(r"\(to\)$", quoted[0]):  # a verb: `he is wheezing 'wheeze (to)'` -> `to wheeze`
        return nfc("to " + quoted[0][:-4])
    m = re.fullmatch(r"([^'()]+?) \(to\)(.*)", label)  # `doze (to)`
    if m:
        label = "to " + m.group(1) + m.group(2)
    whole = nfc(re.sub(r"'s\b", "s", re.sub(r"\([^)]*\)", " ", label)).replace("'", " "))
    whole = re.sub(r"^(?:a|an|the) ", "", whole)
    subject = re.match(r"^(?:he|she|it|they|is|are|has)\b", whole)
    if quoted and (subject or len(whole.split()) > 8):
        g = nfc(re.sub(r"\([^)]*\)", " ", " ".join(quoted)))
    else:
        g = whole
    m = re.fullmatch(r"(.+?) \(to\)(.*)", g)
    if m:
        g = "to " + m.group(1) + m.group(2)
    return nfc(g.strip(" '’"))


def lemma_of(raw: str) -> tuple[str, str]:
    s = nfc(html.unescape(raw))
    s = re.sub(r"\s*\((?:b|s)\.?\)\s*$", "", s)
    words, pos = [], ""
    for i, w in enumerate(s.split(" ")):
        if w.startswith("(") or POS.match(w):
            rest = s.split(" ")[i:]
            pos = " ".join(x for x in rest if POS.match(x))
            break
        words.append(w)
    return nfc(" ".join(words)), pos


def main() -> None:
    labels = {}
    for p in sorted(RAW.glob("sub-*.html")):
        for q, lab in re.findall(r"idque=(\d+)' >([^<]*)", p.read_text(encoding="utf-8", errors="replace")):
            labels.setdefault(int(q), lab)
    tables = {"bdlc-2026": [], "bdlc-2026-sardinia": [], "bdlc-2026-bonifacio": []}
    seen = set()
    for p in sorted((RAW / "answers").glob("*.json"), key=lambda x: int(x.stem)):
        q = int(p.stem)
        g = gloss_of(labels.get(q, ""))
        if not g or not re.search(r"[A-Za-z]", g):
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))["data"]
        except (ValueError, KeyError):
            continue
        for r in data:
            head, pos = lemma_of(r.get("getLemme") or "")
            if "!" in head:  # a call to an animal (`heu! ghjé!`): kept only as a single word
                head = head.strip("!") if head.count(" ") == 0 else ""
            if not head or head[0].isupper() or not re.search(r"[^\W\d_]", head) or len(head.split()) > 4:
                continue
            where = (r.get("getCommuneL") or "").strip()
            table = ("bdlc-2026-sardinia" if where in SARDINIA else
                     "bdlc-2026-bonifacio" if where in LIGURIAN else "bdlc-2026")
            key = (table, head, g)
            if key in seen:
                continue
            seen.add(key)
            tables[table].append((head, g, "en", pos))
    for name, rows in tables.items():
        with (HERE / f"{name}.tsv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            w.writerow(["headword", "gloss", "gloss_lang", "pos"])
            w.writerows(rows)
        print(f"co/{name}.tsv", len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
