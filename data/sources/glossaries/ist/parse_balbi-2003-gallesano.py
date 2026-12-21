#!/usr/bin/env python3
"""M. Balbi and M. Moscarda Budić, *Vocabolario del dialetto di Gallesano d'Istria*, Centro di Ricerche
Storiche Rovigno, Collana degli Atti 20, 2003.

    raw/RovignoAtti-20-2003.pdf   https://archive.org/download/RovignoAtti-20-2003/RovignoAtti-20-2003.pdf
                                  (the Centro's scan, with an Adobe OCR layer that keeps bold and italic)

Entry grammar, as the OCR layer gives it:
    headword, (bold)  pos (italic)  [anche variant (bold).]  1. Meaning (roman). Example (italic).
        Translation (roman). 2. Meaning ...
Rows: each numbered sense's roman text up to its first italic word, cut at the first sentence;
"V. X" entries take X's meanings. Proper names and toponyms are left out.

The print writes the voiced s ʃ (Galiʃan); the OCR reads it f (Galifan), now and then s or S. In
the bold roman headwords ʃ descends below the line and f does not: crs_vocab.descenders() looks under
each headword in the page image, and an f/s/S with ink under it is written ʃ. Gallesano's j (jò, cajo)
is a letter of its own and is left alone; the OCR's capital J inside a word (pùliJo, acuJadòr) is ʃ.

    .venv/bin/python3 parse_balbi-2003-gallesano.py        (needs PyMuPDF)
"""
import os
import re
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crs_vocab as cv  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "RovignoAtti-20-2003.pdf")
OUT = os.path.join(HERE, "balbi-2003-gallesano.tsv")

POS_OF = [("v", "verb"), ("p.p", "adj"), ("s", "noun"), ("agg", "adj"), ("avv", "adv"), ("loc", "other"),
          ("prep", "prep"), ("cong", "conj"), ("pron", "pron"), ("num", "num"), ("escl", "other"),
          ("inter", "other"), ("intr", "other"), ("art", "other")]
SKIP_POS = ("n.p", "n.pr", "top", "sopr", "antr")
CAND = set("fsS")


def style(font):
    if "Bold" in font:
        return "b"
    if "Italic" in font:
        return "i"
    return "r"


def lines(doc):
    """(page, [(chars, style)]) per text line, running heads and page numbers dropped."""
    for pno in range(len(doc)):
        pg = doc[pno]
        for b in pg.get_text("rawdict")["blocks"]:
            for ln in b.get("lines", []):
                spans = [(s["chars"], style(s["font"])) for s in ln["spans"]]
                t = "".join(c["c"] for ch, _ in spans for c in ch).strip()
                if not t or t.startswith(("M. BALBI", "M.BALBI")) or re.fullmatch(r"\d+", t) \
                        or re.fullmatch(r"[A-Z]", t):
                    continue
                yield pg, spans


POSLABEL = re.compile(r"\s*(?:s\.?\s?[mf]|s\.|v\.|agg|avv|prep|cong|pron|escl|inter|intr|loc|p\.\s?p|num|art|n\.\s?p|top|sopr)")


def entries(doc):
    """An entry opens a line: a short word or phrase and a comma (the OCR makes it bold or roman), then
    the part of speech in italic."""
    cur = None
    for pg, spans in lines(doc):
        texts = [("".join(c["c"] for c in ch), st, ch) for ch, st in spans]
        allchars = [c for _, _, ch in texts for c in ch]
        line = "".join(c["c"] for c in allchars)
        m = re.match(r"\s*([^\W\d][^,]{0,38}?)\s?,", line)
        if m:
            # the first non-blank text after the comma must be an italic part-of-speech label
            after, seen = None, 0
            for t, st, _ in texts:
                piece = t[max(0, m.end() - seen):] if seen + len(t) > m.end() else ""
                seen += len(t)
                if piece.strip():
                    after = (piece, st)
                    break
            if after and after[1] == "i" and POSLABEL.match(after[0]) and not re.search(r"[.!?]", m.group(1)):
                if cur:
                    yield cur
                hchars = allchars[m.start(1):m.start(1) + len(m.group(1))]
                rest_spans, seen = [], 0
                for t, st, _ in texts:
                    if seen + len(t) <= m.end():
                        seen += len(t)
                        continue
                    rest_spans.append((t[max(0, m.end() - seen):], st))
                    seen += len(t)
                cur = {"page": pg, "hchars": hchars, "head": m.group(1).strip(), "spans": rest_spans}
                continue
        if cur is not None:
            prev = cur["spans"][-1][0] if cur["spans"] else ""
            first = texts[0][0] if texts else ""
            if re.search(r"[^\W\d_]-\s*$", prev) and re.match(r"[a-zàèìòùéó]", first):
                t, st = cur["spans"][-1]
                cur["spans"][-1] = (t.rstrip()[:-1], st)
            else:
                cur["spans"].append((" ", "r"))
            cur["spans"].extend((t, st) for t, st, _ in texts)
    if cur:
        yield cur


def esh(pg, hchars):
    """The headword with ʃ for every f/s/S that has ink below the baseline."""
    word = "".join(c["c"] for c in hchars)
    out = list(word)
    # test word by word (multiword headwords)
    i = 0
    while i < len(hchars):
        j = i
        while j < len(hchars) and hchars[j]["c"].strip():
            j += 1
        if j > i:
            for k in cv.descenders(pg, hchars[i:j], cand=CAND):
                out[i + k] = "ʃ"
        i = j + 1
    word = "".join(out).strip()
    return re.sub(r"(?<=[a-zàèìòùéó])J|J(?=[a-zàèìòùéó])", "ʃ", word)    # the OCR's J for ʃ


def clean(g):
    g = re.sub(r"\s+", " ", g)
    g = re.sub(r"^(?:Fig\.|fig\.)\s*", "", g)
    g = re.sub(r"^(?:come|anche)\s+(?=[A-Z])", "", g)         # "come paromo (bold). A ciascuno"
    g = g.replace("“", "").replace("”", "").replace('"', "")
    g = re.split(r"(?:^|\s|\.)(?:Anche|anche|V\.|Dim\.|Accr\.|Pegg\.|Cfr\.)(?=[\s:]|$)", g)[0]
    g = cv.first_sentence(g.strip())
    g = re.sub(r"\s+([,;:.])", r"\1", g).strip(" ,;:–-.")
    g = re.sub(r"(?<=[a-zà-ù])- (?=[a-zà-ù])", "", g)
    return g


SENSE = r"(?:^|[\s.;)])(?:%d|%s)\s?\.\s"


def senses(spans):
    out, cur, collecting, n, vezi = [], "", True, 1, None
    for t, st in spans:
        if st == "b":          # variants in bold ("anche bandòn.") and bold numbers
            if collecting and re.search(r"(?:^|\s)V\.\s*$", cur) and vezi is None and not out:
                vezi = t.strip(" .,;")
            if re.fullmatch(r"\s*\d\s?\.\s*", t) and not collecting:
                n += 1
                cur, collecting = "", True
            continue
        if st == "i" and t.strip() and not re.fullmatch(r"[\s,;:.!?()–-]*", t):
            if collecting and re.search(r"(?:^|\s)V\.\s*$", cur) and vezi is None and not out:
                vezi = t.strip(" .,;")
            if collecting and cur.strip():
                out.append(cur)
                cur, collecting = "", False
            continue
        if st == "i":
            continue
        nxt = SENSE % (n + 1, "l" if n == 0 else "XX")
        if not collecting:
            m = re.search(nxt, t)
            if m:
                n += 1
                cur, collecting = t[m.end():], True
            continue
        cur += t
        m = re.search(nxt, cur)
        if m:
            out.append(cur[:m.start() + 1])
            n += 1
            cur = cur[m.end():]
    if collecting and cur.strip():
        out.append(cur)
    gl = []
    for k, s in enumerate(out):
        s = re.sub(r"^\s*(?:1|l)\s?\.\s*", "", s)
        s = re.sub(r"^\s*[mf]\.?\s+(?=[A-Z])", "", s)          # "s. f Tana": the gender left in roman
        g = clean(s)
        if k and not re.match(r"[A-ZÀ-Ý]", g):                 # later senses start with a capital;
            break                                               # lower case = a picture caption's list
        if re.search(r"[^\W\d_]{2}", g) and not re.match(r"(?:V|Vedi)\b", g):
            gl.append(g)
    return gl, vezi


def main():
    doc = pymupdf.open(SRC)
    ents, mended = [], 0
    for e in entries(doc):
        spans = e["spans"]
        # the part of speech: the first italic run
        k = next((i for i, (t, st) in enumerate(spans) if st == "i" and t.strip()), None)
        if k is None:
            continue
        posl = spans[k][0].strip().replace(" ", "")
        if posl.startswith(SKIP_POS):
            continue
        head = esh(e["page"], e["hchars"])
        mended += head != e["head"]
        if head[0].isupper() and not head.startswith("ʃ"):
            continue
        gl, vezi = senses(spans[k + 1:])
        pos = next((v for p, v in POS_OF if posl.startswith(p)), "")
        ents.append({"hw": cv.norm(head), "pos": pos, "gl": gl, "vezi": vezi})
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
    print(f"{len(ents)} entries ({via} 'V.' resolved, {mended} headwords given ʃ from the scan); "
          f"{len(rows)} rows, {len({r[0] for r in rows})} headwords -> {os.path.basename(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
