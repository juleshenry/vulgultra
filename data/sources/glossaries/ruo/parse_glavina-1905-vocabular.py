#!/usr/bin/env python3
"""A. Glavina, "Vocabular istriano-român", in *Calindaru lu Rumeri din Istrie* (1905), pp. 68–78
(Istro-Romanian -> Romanian).

    raw/glavina_1905_vocabular/glavina_1905_vocabular.pdf    the scan (no text layer),
        https://www.istrianet.org/istria/illustri/glavina/works/1905_calindaru/068-vocabular.pdf
    raw/glavina_1905_vocabular/glavina_1905_tesseract.tsv    our OCR of it (ocr_glavina-1905.py)

Two columns of entries; an entry starts at the column's margin, its continuation lines are indented:
    acmoce, adv., acum
    adorescu — adoreaĭ — adoreait, v., ador.
    bolăn, f. bolnea, aj., bolnav
    bandea, s., parte, lature; laobandea, adv., laoparte      (a second headword after ";")
Written as .doubtful.tsv: a 50-row sample had 41 right (the misses are entries of the two columns
that the OCR still joins). Rows: the headword (the first form) with its Romanian meaning, the text after the part of speech,
split at ";". Wherever a "word, pos.," follows inside an entry (after ";", or run on from the other
column where the OCR joined the two) a new entry starts.

    python3 parse_glavina-1905-vocabular.py
"""
import collections
import csv
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "glavina_1905_vocabular", "glavina_1905_tesseract.tsv")
OUT = os.path.join(HERE, "glavina-1905-vocabular.doubtful.tsv")   # sample 41/50: see acq notes

POS = (r"(?:s\.\s?(?:[fmn]|pluralet)\.?|s\.|adv\.?|conj\.?|[vV]\.?|aj\.?|adj\.?|pron\.?(?:\s?pos\.)?|prep\.?|num\.?|"
       r"interj\.?|part\.?)(?=[,\s])")
POS_OF = [("s", "noun"), ("adv", "adv"), ("conj", "conj"), ("v", "verb"), ("aj", "adj"), ("adj", "adj"),
          ("pron", "pron"), ("prep", "prep"), ("num", "num"), ("interj", "other"), ("part", "adj")]
ENTRY = re.compile(r"(?P<hw>[^\W\d][^,;—]*?)(?:\s*—\s*[^,;]+?)*,\s*(?:(?:f|pl|m)\.\s[^,]+?,?\s+)?"
                   r"(?P<pos>" + POS + r"(?:\s*și\s*" + POS + r")?)(?:,\s*|\s+)(?P<gloss>.*)")


def lines():
    words = collections.defaultdict(list)
    widths = {}
    with open(SRC, encoding="utf-8") as f:
        next(f)
        for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(row) >= 10 and row[1] == "1":
                widths[int(row[0])] = int(row[9])
            if len(row) < 13 or row[1] != "5" or not row[12].strip():
                continue
            page, blk, par, ln = int(row[0]), int(row[3]), int(row[4]), int(row[5])
            words[(page, blk, par, ln)].append((int(row[7]), int(row[8]), row[12]))
    out = []
    for key, ws in words.items():
        ws.sort()
        out.append({"page": key[0], "width": widths.get(key[0], 0), "left": ws[0][0], "top": min(w[1] for w in ws),
                    "text": unicodedata.normalize("NFC", " ".join(w[2] for w in ws))})
    return out


def entries():
    ls = lines()
    for page in sorted({l["page"] for l in ls}):
        pl = [l for l in ls if l["page"] == page]
        mid = pl[0]["width"] / 2
        for col in (0, 1):
            cl = sorted((l for l in pl if (l["left"] < mid) == (col == 0)), key=lambda l: l["top"])
            cl = [l for l in cl if not re.fullmatch(r"[—\-–\s\d|]*|[A-ZĂÂÎȘŞȚŢ]\s*\|?", l["text"].strip())]
            if not cl:
                continue
            lefts = sorted(l["left"] for l in cl)
            margin = lefts[len(lefts) // 10]
            cur = None
            for l in cl:
                t = l["text"].strip(" |")
                if l["left"] <= margin + 30:
                    if cur:
                        yield cur
                    cur = t
                elif cur is not None:
                    cur = cur[:-1] + t if re.search(r"\w-$", cur) else cur + " " + t
            if cur:
                yield cur


RUNON = re.compile(r"(?:;\s*|(?<![—-])\s)(?=[^\W\d][^\s,;—]*(?:\s*—\s*[^\s,;]+)*,\s*" + POS + ")")


def parse(text, out):
    """Parse one entry; a second "word, pos.," inside its gloss starts another entry."""
    m = ENTRY.match(text.strip())
    if not m:
        return
    gloss = m.group("gloss")
    k = RUNON.search(gloss)
    if k:
        parse(gloss[k.end():], out)
        gloss = gloss[:k.start()]
    out.append((m.group("hw").strip(), m.group("pos"), gloss))


def main():
    rows, n = [], 0
    for e in entries():
        found = []
        parse(e, found)
        for hw, posl, gloss in found:
            if " " in hw and not re.fullmatch(r"\w+ \(\w+\)", hw):
                continue
            n += 1
            posl = posl.replace(" ", "")
            pos = next((v for k, v in POS_OF if posl.lower().startswith(k)), "")
            for g in gloss.split(";"):
                g = g.strip(" .,|")
                if re.search(r"[^\W\d_]{2}", g):
                    rows.append((hw, g, "ro", pos))
    rows = sorted(set(rows), key=lambda r: (r[0].lower(), r[0], r[1]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(f"{n} entries; {len(rows)} rows, {len({r[0] for r in rows})} headwords -> {os.path.basename(OUT)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
