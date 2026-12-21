#!/usr/bin/env python3
"""S. Cergna, *Vocabolario del dialetto di Valle d'Istria*, Centro di Ricerche Storiche Rovigno,
Collana degli Atti 41, 2015 [archive.org item dated 2016], 421 pp. (enlarges D. Cernecca 1986).

    raw/RovignoAtti-41-2016.pdf    https://archive.org/download/RovignoAtti-41-2016/RovignoAtti-41-2016.pdf
                                   (born-digital PDF of the Centro; real text, fonts kept)

The PDF is typeset text, so the parser reads the fonts: an entry opens with a bold headword, then the
part of speech and a dash; meanings are in roman type, examples in italic, each example followed by
its Italian translation in roman:

    colàr s. m. – 1. Collare, striscia di cuoio ... Metighi l colàr al can, metti il collare al cane.
                 2. Collo del maiale. L colar del porco ſè bon ntei capuſi, la parte del collo ...

Rows: each numbered sense's roman text up to its first italic word, cut at the first sentence.
"V. X" entries take X's meanings. Valle's voiced s is printed as a descending long s and encoded
in the PDF as ſ (U+017F); it is kept as the PDF has it (Pellizzer's Rovigno table writes the same
letter ʃ, from a scan). Toponyms (top.) and personal names are left out.

    .venv/bin/python3 parse_cergna-2016-valle.py         (needs PyMuPDF)
"""
import os
import re
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crs_vocab as cv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "RovignoAtti-41-2016.pdf")
OUT = os.path.join(HERE, "cergna-2016-valle.tsv")

POS = re.compile(r"\s*((?:s\.\s?[mf]\.(?:\s?(?:e|o)\s?[mf]\.)?(?:\s?pl\.)?|s\.\s?pl\.|agg\.(?:\s?e\s?s\.\s?[mf]\.)?|"
                 r"vb\.\s?(?:tr|intr|rifl|impers|pron)\.(?:\s?(?:e|o)\s?(?:tr|intr|rifl)\.)?|vb\.|avv\.|prep\.(?:\s?art\.)?|"
                 r"cong\.|inter\.|escl\.|pron\.(?:\s?\w+\.)?|num\.(?:\s?\w+\.)?|art\.(?:\s?\w+\.)?|"
                 r"loc\.\s?\w+\.|part\.\s?pass\.|top\.|n\.\s?pr\.|antrop\.|sopr\.|inter\.|interiez\.)"
                 r"(?:\s?\([^)]*\))?)\s*[–-]\s*")
POS_OF = [("vb", "verb"), ("s.", "noun"), ("agg", "adj"), ("avv", "adv"), ("prep", "prep"), ("cong", "conj"),
          ("pron", "pron"), ("num", "num"), ("inter", "other"), ("escl", "other"), ("art", "other"),
          ("loc", "other"), ("part", "adj")]
SKIP_POS = ("top", "n.pr", "n. pr", "antrop", "sopr")


def style(font):
    if "Bold" in font:
        return "b"
    if "Italic" in font:
        return "i"
    return "r"


def lines(doc):
    """(x0, [(text, style)]) for every text line of the dictionary, running heads dropped."""
    for pno in range(len(doc)):
        for b in doc[pno].get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                spans = [(s["text"], style(s["font"])) for s in ln["spans"]]
                t = "".join(s for s, _ in spans).strip()
                if not t or t.startswith("S. CERGNA") or re.fullmatch(r"\d+", t):
                    continue
                yield ln["bbox"][0], spans


def entries(doc):
    cur = None
    for x0, spans in lines(doc):
        first = next(((s, st) for s, st in spans if s.strip()), None)
        if first and first[1] == "b":
            head = ""
            k = 0
            while k < len(spans) and (spans[k][1] == "b" or (spans[k][1] == "i" and spans[k][0] == "ſ")):
                head += spans[k][0]
                k += 1
            rest = "".join(s for s, _ in spans[k:])
            if POS.match(rest) and re.match(r"[^\W\d]", head.strip()):
                if cur:
                    yield cur
                cur = {"head": cv.norm(head.strip()), "spans": list(spans[k:])}
                continue
        if cur is not None:
            prev = cur["spans"][-1][0] if cur["spans"] else ""
            if re.search(r"[^\W\d_]-$", prev.rstrip()) and spans and re.match(r"[a-zàèìòùéó]", spans[0][0]):
                t, st = cur["spans"][-1]
                cur["spans"][-1] = (t.rstrip()[:-1], st)
            else:
                cur["spans"].append((" ", "r"))
            cur["spans"].extend(spans)
    if cur:
        yield cur


def clean(g):
    g = re.sub(r"\s+", " ", g)
    g = re.sub(r"\((?:[A-Z]{1,4}|[IVX]+)[^)]*\)", "", g)          # source references (GM, 437) (III, 88)
    g = g.replace("“", "").replace("”", "").replace('"', "")
    g = re.split(r"(?:^|\s|\.)(?:Anche|V\.|Dim\.|Accr\.|Pegg\.|Spreg\.|Cfr\.|Detto)(?=[\s:]|$)", g)[0]
    g = cv.first_sentence(g.strip())
    g = re.sub(r"\s+([,;:.])", r"\1", g).strip(" ,;:–-.")
    return g


def senses(spans):
    """Roman text of each numbered sense up to its first italic word."""
    out, cur, collecting, n = [], "", True, 1
    vezi = None
    for k, (t, st) in enumerate(spans):
        if st == "i" and t.strip() and not re.fullmatch(r"[\s,;:.!?()–-]*", t):
            if collecting and re.search(r"(?:^|\s)V\.\s*$", cur) and vezi is None and not out:
                vezi = t.strip(" .,;")
            if collecting:
                out.append(cur)
            cur, collecting = "", False
            continue
        if st == "i":
            continue
        if not collecting:
            m = re.search(r"(?:^|[\s.;)])%d\.\s" % (n + 1), t)
            if m:
                n += 1
                cur, collecting = t[m.end():], True
            continue
        cur += t
        m = re.search(r"(?:^|[\s.;)])%d\.\s" % (n + 1), cur)
        if m:                                      # next sense with no example in between
            out.append(cur[:m.start() + 1])
            n += 1
            cur = cur[m.end():]
    if collecting:
        out.append(cur)
    gl = []
    for s in out:
        s = re.sub(r"^\s*1\.\s*", "", s)
        g = clean(s)
        if re.search(r"[^\W\d_]{2}", g) and not re.match(r"(?:V|Vedi)\b", g):
            gl.append(g)
    return gl, vezi


def main():
    doc = pymupdf.open(SRC)
    ents = []
    for e in entries(doc):
        text = "".join(t for t, _ in e["spans"])
        m = POS.match(text)
        posl = m.group(1).replace(" ", "")
        if posl.startswith(SKIP_POS) or e["head"][0].isupper():
            continue
        # drop the pos text from the spans
        cut, spans = m.end(), []
        for t, st in e["spans"]:
            if cut >= len(t):
                cut -= len(t)
                continue
            spans.append((t[cut:], st))
            cut = 0
        gl, vezi = senses(spans)
        pos = next((v for k, v in POS_OF if posl.startswith(k)), "")
        ents.append({"hw": e["head"], "pos": pos, "gl": gl, "vezi": vezi})
    first = {}
    for e in ents:
        if e["gl"]:
            first.setdefault(e["hw"], e)
    rows, via = [], 0
    for e in ents:
        gl = e["gl"]
        if not gl and e["vezi"] and e["vezi"] in first:
            gl = first[e["vezi"]]["gl"]
            via += 1
        for g in gl:
            rows.append((e["hw"], cv.norm(g), "it", e["pos"]))
    rows = cv.write(OUT, rows)
    print(f"{len(ents)} entries ({via} 'V.' resolved); {len(rows)} rows, {len({r[0] for r in rows})} "
          f"headwords -> {os.path.basename(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
