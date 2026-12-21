#!/usr/bin/env python3
"""Spano, *Vocabolariu sardu-italianu* (1851), 2004 Ilisso edition → headword–gloss tables by variety.

Input: `raw/spano-2004_djvu.txt`, the OCR text of G. Spano, *Vocabolariu sardu-italianu*, ed.
G. Paulis, Nuoro: Ilisso 2004 (Bibliotheca Sarda), which prints Spano's 1851 dictionary with the
5,000 lemmas of his manuscript appendix merged in (in capitals) and, at the end, the appendix's
"Parole dimenticate o errate per stampa".

An entry reads `head, [pos] Tag [, -alt Tag] gloss, gloss. Further text`, where Tag is Spano's
variety label: Log. (Logudorese), Mer. (Meridionale, i.e. Campidanese), Sett. (Settentrionale,
i.e. Sassarese and Gallurese), Gall. (Gallurese), Dial. Com. (all dialects), Sass. (Sassarese).
The head gets the tags that follow it; an alternative ending (`comunàle, agg. Log., -àli Mer.
Sett.`) is spelled out against the head (`comunàli`) and gets its own tags. The gloss is the
Italian text up to the first full stop, colon or cross-reference, split at commas and semicolons.
An entry with no gloss of its own but a cross-reference (`abbalvàre, v. a. Log. > abbarbare`)
takes the glosses of the entry it points to.

One table per tag (an entry with two tags is in both); entries with none go to `-untagged`:

    spano-1851-log.tsv  -mer  -sett  -gall  -sass  -common  -untagged

Capitals (appendix lemmas) are lower-cased; everything else is as printed. The OCR's `£` for
`f.` is read as `f.`.

    python3 data/sources/glossaries/sc/parse_spano-1851-vocabolariu.py
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "spano-2004_djvu.txt"

TAGS = {"Log.": "log", "Mer.": "mer", "Sett.": "sett", "Gall.": "gall", "Sass.": "sass", "Com.": "common"}
POS_TOKENS = {
    "v.", "a.", "n.", "r.", "p.", "e", "ed", "m.", "f.", "£", "£.", "agg.", "avv.", "prep.", "cong.",
    "interj.", "interc.", "pron.", "part.", "pl.", "s.", "sost.", "dim.", "accr.", "avverb.",
    "Dial.", "intr.", "att.", "impers.", "irr.", "anom.", "contr.", "comp.", "superl.", "assol.", "recipr.", "neut.", "pass.", "rifl.", "art.", "num.", "card.", "ord.", "sup.",
}
ABBREVIATIONS = {
    "alb", "ucc", "pesc", "bot", "zool", "fig", "pl", "impers", "propr", "dim", "accr", "ant", "sost",
    "ins", "arb", "erb", "anim", "met", "metaf", "ecc", "etc", "agg", "avv", "m", "f", "v", "n", "a",
    "r", "p", "pron", "prep", "cong", "interj", "interc", "part", "sett", "log", "mer", "gall", "lat",
    "gr", "sp", "spagn", "cat", "ital", "voc", "fr", "pesce", "pianta", "uccello", "erba", "arbusto",
}
LETTER = r"A-Za-zÀ-ÖØ-öø-ÿ"
HEAD_RE = re.compile(rf"^([{LETTER}][{LETTER}'’]*(?: [{LETTER}][{LETTER}'’]*){{0,3}}), (.*)$")
STARTERS = re.compile(r"^(?:v\. |m\.|f\.|£|agg\.|avv\.|prep\.|cong\.|interj\.|interc\.|pron\.|part\.|pl\.|s\. |Log\.|Mer\.|Sett\.|Gall\.|Sass\.|Dial\. Com\.|Algh\.|> |\+ |-[a-zà-ù]|\(|[a-zà-ù]+, )")


def lines_of_body() -> list[str]:
    text = RAW.read_text(encoding="utf-8")
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("a, prima lettera vocale"))
    end = next(i for i, l in enumerate(lines) if i > start and l.startswith("APPENDICE AL VOCABOLARIU"))
    extra = next(i for i, l in enumerate(lines) if i > end and l.startswith("Parole dimenticate o errate"))
    return lines[start:end] + lines[extra + 1:]


def clean(lines: list[str]) -> list[str]:
    """Drop page numbers and running heads; keep blank lines as entry hints."""
    stripped = [l.strip() for l in lines]
    keep = []
    for i, l in enumerate(stripped):
        if re.fullmatch(r"\d{1,3}", l):
            continue
        if l and re.fullmatch(rf"[{LETTER}'’]+", l):
            near = stripped[max(0, i - 3):i + 4]
            if any(re.fullmatch(r"\d{1,3}", x) for x in near):
                continue
        keep.append(l)
    return keep


def entries(lines: list[str]) -> list[str]:
    out: list[str] = []
    cur = ""
    prev_blank = True
    for l in lines:
        if not l:
            prev_blank = True
            continue
        m = HEAD_RE.match(l)
        is_start = False
        if m and STARTERS.match(m.group(2)):
            ends = cur.rstrip().endswith((".", "?", "!", ")")) or not cur
            caps = m.group(1).isupper()
            if ends or prev_blank or caps:
                is_start = True
        if is_start:
            if cur:
                out.append(cur)
            cur = l
        else:
            if cur.endswith("-") and not cur.endswith(" -"):
                cur = cur[:-1] + l
            else:
                cur = (cur + " " + l) if cur else l
        prev_blank = False
    if cur:
        out.append(cur)
    return out


def expand(head: str, alt: str) -> str:
    """Spell out an alternative ending such as -àli against comunàle."""
    alt = alt.lstrip("-")
    base = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()
    bh = base(head)
    for k in (2, 1):
        if len(alt) >= k and (k == 2 or len(alt) <= 3):
            i = bh.rfind(base(alt[:k]))
            if i > 0:
                return head[:i] + alt
    return ""


def parse(entry: str):
    entry = entry.replace("£", "f.")
    entry = re.sub(r"(?<![0-9])\b4 (?=[a-zà-ù])", "a ", entry)  # italic a read as 4
    m = HEAD_RE.match(entry)
    head, rest = m.group(1), m.group(2)
    if not (head.islower() or head.isupper()):
        raise ValueError("not a head")
    if head.isupper():
        head = head.lower()
    tokens = rest.split()
    groups = [[head, set(), []]]  # form, tags, pos
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        bare = tok.rstrip(",;")
        nxt = tokens[i + 1].rstrip(",;") if i + 1 < len(tokens) else ""
        if bare in TAGS:
            groups[-1][1].add(TAGS[bare])
        elif bare in POS_TOKENS or bare == "Dial.":
            if bare not in ("Dial.",):
                groups[-1][2].append(bare)
        elif re.fullmatch(r"\([^)]*\)", bare):
            pass
        elif bare.startswith("-") and len(bare) > 1 and (nxt in TAGS or nxt == "Dial." or nxt in POS_TOKENS):
            form = expand(head, bare)
            if not any(g[1] for g in groups) and re.search(r"(?:du|tu|[aàiì]u)$", form) and re.search(r"(?:re|ri|ài|ai|ì|à)$", head):
                pass  # a participle listed beside its verb (avviziài, -au): the glosses are the verb's; skip it
            else:
                groups.append([form, set(), []])
        elif (re.fullmatch(rf"[a-zà-ù][{LETTER}]*", bare) and (nxt in TAGS or nxt in POS_TOKENS)
              and (i == 0 or tokens[i - 1].endswith(",")) and tok.endswith(",")):
            groups.append([bare, set(), []])
        else:
            break
        i += 1
    # Forms listed one after another before a tag share it: in `isossàre, isossigheddare, v. a. Log.`
    # both are Logudorese. An untagged group takes the tags of the next tagged one.
    pending = []
    for g in groups:
        if g[1]:
            for p in pending:
                p[1].update(g[1])
            pending = []
        else:
            pending.append(g)
    gloss_text = " ".join(tokens[i:])
    xref = None
    mref = re.match(r"^(?:>|\+|vedi)\s*([a-zà-ù][a-zà-ù'’]*)", gloss_text)
    if mref:
        xref = mref.group(1)
        gloss_text = ""
    cut = re.split(r"\.\s+(?=[A-ZÀ-Ý(—\-])|\.$|:|\s[>+]\s|\s[>+]$|\. Dal |\bdal [GL]|\bDal |\bLat\.|\bVoc\. ", gloss_text, maxsplit=1)[0]
    glosses = []
    cut = re.sub(r"\([^)]*\)", " ", cut)
    cut = re.sub(r"^(?:(?:colle|colla|coi|con tutti i|con|e) (?:desin\.|deriv\.|derivati|desinenze)\s*)+(?:e (?:deriv|desin)\.\s*)?", "", cut.strip())
    for g in re.split(r"[,;]", cut):
        g = re.sub(r"\s+", " ", g).strip().rstrip(".").strip()
        if g.startswith("-"):
            continue
        if not re.search(r"[aeiouàèéìíòóù]", g.lower()) or re.search(r"\b(?:Log|Mer|Sett|Gall|Sass|Com)\b", g):
            continue
        words = g.split()
        hb = "".join(c for c in unicodedata.normalize("NFD", head) if not unicodedata.combining(c)).lower()
        if len(words) > 1 and any("".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower() == hb for w in words):
            continue  # a Sardinian phrase with the head in it, not a gloss
        if g.lower() in ABBREVIATIONS or g.startswith(("propr.", "dicesi", "detto ", "term.")):
            continue
        if re.fullmatch(r"v\. [a-z. ]+", g):
            continue
        if not g or len(g) < 2 or re.search(r"[0-9/|\\>+=«»\[\]{}]", g):
            continue
        if len(g.split()) > 6:
            continue
        if g.startswith(("Fig", "fig.", "Agg", "agg.", "Sost", "Per ")):
            continue
        glosses.append(g)
    pos = " ".join(groups[0][2])
    return groups, glosses, pos, xref


def main() -> None:
    raw_entries = entries(clean(lines_of_body()))
    parsed = []
    by_head: dict[str, list[str]] = {}
    for e in raw_entries:
        try:
            groups, glosses, pos, xref = parse(e)
        except Exception:
            continue
        parsed.append((groups, glosses, pos, xref))
        if glosses:
            by_head.setdefault(groups[0][0].lower(), glosses)
    base = lambda s: "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()
    by_base = {base(k): v for k, v in by_head.items()}
    tables: dict[str, list] = {k: [] for k in ("log", "mer", "sett", "gall", "sass", "common", "untagged")}
    seen = set()
    for groups, glosses, pos, xref in parsed:
        if not glosses and xref:
            glosses = by_head.get(xref.lower()) or by_base.get(base(xref)) or []
        if not glosses:
            continue
        for form, tags, _ in groups:
            if not form or not re.fullmatch(rf"[{LETTER}'’ ]+", form) or len(form) < 1:
                continue
            form = unicodedata.normalize("NFC", form)
            for tag in (sorted(tags) or ["untagged"]):
                for g in glosses:
                    g = unicodedata.normalize("NFC", g)
                    key = (tag, form, g)
                    if key in seen:
                        continue
                    seen.add(key)
                    tables[tag].append((form, g, "it", pos))
    for tag, rows in tables.items():
        path = HERE / f"spano-1851-{tag}.tsv"
        with path.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            w.writerow(["headword", "gloss", "gloss_lang", "pos"])
            w.writerows(rows)
        print(path.name, len(rows), "rows,", len({r[0] for r in rows}), "headwords")
    print("entries found", len(raw_entries))


if __name__ == "__main__":
    main()
