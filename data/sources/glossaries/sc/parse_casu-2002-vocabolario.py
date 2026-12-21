#!/usr/bin/env python3
"""P. Casu, *Vocabolario sardo logudorese-italiano* (ed. G. Paulis, Nuoro: ISRE/Ilisso 2002), from
ISRE's online consultation → headword–gloss table (Logudorese of Ozieri, Italian glosses).

`raw/scrape-isre-casu/entries.jsonl` holds, one JSON line per entry, the answers of the site's own
`vocabolario_get_info` action (https://www.isresardegna.org/wp-admin/admin-ajax.php), fetched from
2026-12-20 by `crawl_casu.py` (`words-{letter}.json` are the letter lists it walked). An entry:

    <strong>abbìsciu</strong> <em>s</em>.<em>m</em>. diluvio. Rovescio. Abisso. || lat. <em>abyssus</em> ...
    <strong>abbellittàre</strong> <em>intr</em>. diventar un pochino bello. | <em>tr</em>. imbellettare.
    <strong>abbettiàda</strong> <em>s</em>.<em>f</em>. ira momentanea. <em>S’ha dadu ...</em> s’è un po’ adirato...

Senses are split at `|`, the etymology after `||` is dropped. In each sense the part of speech
(`s.m.`, `intr.`) is skipped, and the roman (Italian) text up to the first example in italics or
the first `→` is the gloss, split at `.`, `;`, `,` into glosses of at most four words; a piece that
is a usage note (`di strada`, `spec. di rigagnoli`, `più usato`, `nella frase`) is left out. A sense
that begins with a Sardinian phrase in italics (`<em>A s’abbettiada</em> iratamente`) glosses the
phrase, not the headword, and is skipped. A homonym number in the lemma (`càppa 1`) is dropped;
the stress accents are Casu's.

    python3 data/sources/glossaries/sc/parse_casu-2002-vocabolario.py
"""

from __future__ import annotations

import csv
import html
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-isre-casu" / "entries.jsonl"
POS_WORDS = {"s", "m", "f", "agg", "avv", "prep", "cong", "pron", "interiez", "tr", "intr", "rifl", "part",
             "pass", "pl", "fig", "ant", "sost", "inv", "n", "v", "e", "dim", "accr", "pegg", "escl", "loc"}


NOTE_STARTS = {"di", "del", "dello", "della", "dei", "degli", "delle", "dell’", "spec", "detto", "detta", "anche",
               "più", "nella", "nel", "oggi", "si", "cfr", "vedi", "come", "per", "in", "da", "dal", "dalla",
               "riferito", "usato", "voce", "termine", "tipo", "specie", "cioè", "ecc", "sim", "e", "o", "ma",
               "col", "coi", "con", "nelle", "al", "alla", "allo", "ai", "agli", "alle", "all’", "specialm",
               "specialmente", "fig", "assol", "sp", "lat", "it", "cat", "pron", "anticamente", "negli", "nei", "nello", "raramente", "solo", "sempre", "generalmente"}
OPEN_ENDS = {"di", "a", "da", "in", "con", "per", "su", "il", "la", "lo", "le", "gli", "i", "un", "una", "che", "e", "o"}


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def strip_pos(sense: str) -> tuple[str, str]:
    """Remove a leading run of part-of-speech abbreviations; return (pos, rest)."""
    pos = []
    rest = sense.lstrip()
    while True:
        m = re.match(r"^(?:<em>([a-z]+)</em>|([a-z]+))\.\s*", rest)
        if not m or (m.group(1) or m.group(2)) not in POS_WORDS:
            break
        pos.append((m.group(1) or m.group(2)) + ".")
        rest = rest[m.end():]
    return "".join(pos).replace(".", ". ").strip(), rest


def glosses(sense: str) -> list[str]:
    if sense.lstrip().startswith("<em>"):
        return []  # a Sardinian phrase in italics: the gloss is the phrase's
    text = re.split(r"<em>|→|<br", sense, maxsplit=1)[0]
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\([^)]*\)", " ", text)
    out = []
    for g in re.split(r"[.;,:]", text):
        g = nfc(g).strip(" '’\"")
        if not g or len(g.split()) > 4 or not re.search(r"[^\W\d_]", g) or "..." in g:
            continue
        if g[0].isupper() and g[1:] == g[1:].lower():
            g = g[0].lower() + g[1:]
        first, last = g.split()[0].lower(), g.split()[-1].lower()
        if first in NOTE_STARTS or last in OPEN_ENDS or g.lower().startswith(("l’atto", "l'atto")):
            continue  # a usage note (`di strada`, `più usato`, `nella frase`), not a gloss
        out.append(g)
    return out


def main() -> None:
    rows, seen, entries = [], set(), 0
    with RAW.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            body = json.loads(rec["body"])
            if not isinstance(body, dict) or not body.get("html"):
                continue
            entries += 1
            head = nfc(re.sub(r"\s+\d+$", "", html.unescape(body["lemma"])))
            if not head or head[0].isupper() or not re.fullmatch(r"[^\W\d_][^\W\d_'’ -]*", head):
                continue
            h = body["html"].split("||")[0]
            h = re.sub(r"^\s*<strong>.*?</strong>\s*", "", h, flags=re.S)
            first_pos = ""
            for i, sense in enumerate(h.split(" | ")):
                pos, rest = strip_pos(sense)
                if i == 0:
                    first_pos = pos
                for g in glosses(rest):
                    if (head, g) not in seen:
                        seen.add((head, g))
                        rows.append((head, g, "it", pos or first_pos))
    with (HERE / "casu-2002-vocabolario.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(entries, "entries;", len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
