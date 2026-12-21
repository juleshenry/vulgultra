#!/usr/bin/env python3
"""Institut d'Estudis Aranesi, *Vocabulari basic der aranés* (Vielha: IEA, 1st ed. December 2017,
ISBN 978-84-697-8304-7) → headword–gloss table (Aranese, monolingual: Aranese definitions).

`raw/iea_basic.pdf` (https://www.institutestudisaranesi.cat/wp-content/uploads/2018/11/BASIC.pdf)
is born-digital, two columns a page, about 2,500 entries:

    abelha n. f. Insècte que viu en eishames e qu'elabòre cera e mèu.
    aur n. m. Metau preciós de color auriò ludent ... Sin.: òr.
    adobar v. tr. 1 Premanir o condimentar es aliments. 2 Reparar, apraiar ua causa espatlada.

Words are read with `pdftotext -bbox`, split into the two columns at the page's gutter and
grouped into lines; an entry starts on a line that begins with a lower-case head and a part of
speech (`n. f.`, `v. tr./intr.`, `adj. m./f.`, `loc. adv.`). The gloss (gloss_lang `gsc`) is the
first sense of the definition up to its first full stop, if it is at most twelve words; each
synonym given after `Sin.:` is a gloss too. Only the head as printed is a headword: the feminine
ending `-a`, `-òla` after it is not expanded.

    python3 data/sources/glossaries/gsc/parse_iea-2017-vocabulari-basic.py
"""

from __future__ import annotations

import csv
import html
import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "iea_basic.pdf"
FIRST, LAST = 14, 93
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
PAGE = re.compile(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', re.S)
POS_TOK = r"(?:n|v|adj|adv|loc|interj|pron|prep|conj|art|num|m|f|pl|tr|intr|pron|inv|det|indef|pers|poss|dem|rel|interr|quant)\."
POS = rf"{POS_TOK}(?:(?:\s*(?:,|/|e)\s*|\s+){POS_TOK}|/[a-z]+\.)*"
ENTRY = re.compile(rf"^(?P<head>[a-zà-úçï·’'!¡?¿-][^.:;()0-9]*?)(?:, -[a-zà-úçï·]+)?\s+(?P<pos>{POS})\s+(?P<def>.*)$")


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", s).strip())


def pages():
    xml = subprocess.run(["pdftotext", "-bbox", "-f", str(FIRST), "-l", str(LAST), str(PDF), "-"],
                         capture_output=True, text=True, check=True).stdout
    for w, _h, body in PAGE.findall(xml):
        words = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in WORD.findall(body)]
        yield float(w), words


def gutter(width: float, words) -> float:
    """The middle of the widest x-band between 30% and 70% of the page that no word covers."""
    covered = [False] * int(width)
    for x0, _, x1, _, _ in words:
        for x in range(int(x0), min(int(x1) + 1, int(width))):
            covered[x] = True
    best, start, run = (0, width / 2), None, 0
    for x in range(int(width * 0.3), int(width * 0.7)):
        if not covered[x]:
            start = x if start is None else start
            run = x - start + 1
            if run > best[0]:
                best = (run, start + run / 2)
        else:
            start = None
    return best[1]


def lines(words):
    """Words on one baseline (yMax within 3 pt: the bold head sits a little apart) make a line."""
    groups = []
    for x0, y0, x1, y1, t in sorted(words, key=lambda w: w[3]):
        if groups and y1 - groups[-1][0] <= 3:
            groups[-1][1].append((x0, t))
        else:
            groups.append((y1, [(x0, t)]))
    for _, ws in groups:
        yield " ".join(t for _, t in sorted(ws))


def entries():
    out = []
    for width, words in pages():
        g = gutter(width, words)
        for col in ([w for w in words if w[2] <= g], [w for w in words if w[0] >= g]):
            for line in lines(col):
                if re.fullmatch(r"\d+|[A-Z]", line.strip()):
                    continue  # page number, letter heading
                if ENTRY.match(line) or not out:
                    out.append(line)
                elif out[-1].endswith(("-", "\u00ad")) and not out[-1].endswith(" -"):
                    out[-1] = out[-1][:-1] + line  # a word broken at the line end (hyphen, soft hyphen)
                else:
                    out[-1] += " " + line
    return out


def main() -> None:
    rows, seen, n = [], set(), 0
    for e in entries():
        m = ENTRY.match(nfc(re.sub(r"\u00ad\s*", "", e)))
        if not m:
            continue
        n += 1
        head, pos, body = m.group("head").strip(), m.group("pos"), m.group("def")
        glosses = []
        first = re.sub(r"^1\s+", "", body)
        first = re.split(r"\s2\s|(?<!\b[A-Za-z])\.\s|\.$|\sEx\.:|\sSin\.:", first)[0].strip(" .")
        if first and len(first.split()) <= 12 and not first.startswith(("Veir", "Ex.")):
            glosses.append(first[0].lower() + first[1:] if first[1:2].islower() else first)
        mv = re.match(r"^Veir (\S+?)\.?$", body.strip())
        if mv:
            glosses.append(mv.group(1))
        for syn in re.findall(r"Sin\.:\s*([^.]+)", body):
            for s in syn.split(","):
                s = re.sub(r",? -[a-zà-ú]+$", "", s.strip())
                if s and len(s.split()) <= 3:
                    glosses.append(s)
        for h in [x.strip() for x in head.split(",") if x.strip() and not x.strip().startswith("-")]:
            for g in glosses:  # `actor, actritz`: both heads
                g = nfc(g)
                if g and g != h and (h, g) not in seen:
                    seen.add((h, g))
                    rows.append((h, g, "gsc", pos))
    with (HERE / "iea-2017-vocabulari-basic.tsv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(n, "entries;", len(rows), "rows,", len({r[0] for r in rows}), "headwords")


if __name__ == "__main__":
    main()
