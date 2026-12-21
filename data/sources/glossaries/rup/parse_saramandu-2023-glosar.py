#!/usr/bin/env python3
"""Nicolae Saramandu, "Glosar aromân", *Fonetică și dialectologie* XLII (2023), pp. 103-176
(Institutul de Lingvistică „Iorgu Iordan – Al. Rosetti”, București).

    raw/saramandu_2023_glosar/ART_9_NICOLAE-SARAMANDU-Glosar_103-176.pdf
    https://lingv.ro/wp-content/uploads/2024/06/ART_9_NICOLAE-SARAMANDU-Glosar_103-176.pdf

Over 1,000 Aromanian words from the author's *Atlasul lingvistic al dialectului aromân* I (2014),
most of them on the body and illness; more than 400 are missing from T. Papahagi's dictionary
(marked ■ in the source). The glosses are Romanian, in ‛single quotes’.

The PDF is born-digital, one column. The Aromanian letters are set in legacy phonetic fonts that
put them on Latin-1 code points; most of them arrive under the font name TimesNewRomanPSMT, so the
codes are mapped here whatever the font (table GLYPHS, read off the rendered page: × ľ, ¤ o̯, © u̯,
Ö ḱ, Ñ h́, £ ǫ́, ˜ i̯, Ð ɣ́, Ë ḑ, ½ ấ, Ä î́, Í ǵ, Ì ĝ). The Cons font gives ' ḑ, I ń, 0 ǵ, 7 ḱ, 2 h́;
VOCALE_A-I gives ÷ e̯, ¨ ę́, ¦ ę. A capital I or a 0 inside a word in the Times font is the Cons
letter (ń, ǵ) whose font name was lost.

Entry grammar (the source's own):
    [■] headword[n], forms..., pl. forms pos. [1º] ‛[lit.] gloss’ ‛gloss’ References: examples
        ‛translation’ ...; 2º ‛gloss’ ...
    headword vezi other[, other].
Rows: the headword with each gloss quoted before the first example (an italic run); a gloss
that follows a new bold form inside the entry goes to that form. "[lit.]" is dropped from a
literal gloss, which is kept: it is the word's own meaning ("órḑŭ ‛[lit.] orz’ ‛urcior’").
A gloss holding "; " is split. "X vezi Y" gives X the glosses of Y (the first Y that has any).

    .venv/bin/python3 parse_saramandu-2023-glosar.py      (needs PyMuPDF)
"""
import csv
import difflib
import os
import re
import sys
import unicodedata

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(HERE, "raw", "saramandu_2023_glosar", "ART_9_NICOLAE-SARAMANDU-Glosar_103-176.pdf")
OUT = os.path.join(HERE, "saramandu-2023-glosar.tsv")
FIRST_PAGE = 4          # PDF page (1-based) whose heading "A" opens the glossary

IB, AC = "\u032F", "\u0301"
GLYPHS = {"×": "ľ", "¤": "o" + IB, "©": "u" + IB, "Ö": "ḱ", "Ñ": "h" + AC, "£": "ǫ" + AC,
          "˜": "i" + IB, "Ð": "ɣ" + AC, "Ë": "ḑ", "½": "ấ", "Ä": "î" + AC, "Í": "ǵ", "Ì": "ĝ",
          "ð": "~"}
CONS = {"'": "ḑ", "I": "ń", "0": "ǵ", "7": "ḱ", "2": "h" + AC}
VOCALE = {"÷": "e" + IB, "¨": "ę" + AC, "¦": "ę", "b": "ắ"}
POS = [("vb", "verb"), ("s.", "noun"), ("s ", "noun"), ("adj", "adj"), ("adv", "adv"), ("loc. adv", "adv"),
       ("interj", "other"), ("prep", "prep"), ("conj", "conj"), ("pron", "pron"), ("num", "num")]


def norm(s):
    s = s.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț")
    return unicodedata.normalize("NFC", s)


def map_span(font, text):
    """Return [(mapped text, is_phonetic)] per source character."""
    if font == "Cons":
        return [(CONS.get(c, c), True) for c in text]
    if font.startswith(("VOCALE", "00ZRCola")):
        return [(VOCALE.get(c, c), True) for c in text]
    out = []
    for i, c in enumerate(text):
        if c in GLYPHS:
            out.append((GLYPHS[c], True))
        elif c == "Î" and i and text[i - 1].isalpha() and text[i - 1].islower():
            out.append(("ɣ" + AC, True))           # the Î code inside a word is the letter ɣ́
        elif c in "I0":
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            letter = lambda x: x.isalpha() and x.islower() or x in GLYPHS   # noqa: E731
            if letter(prev) or (letter(nxt) and not (c == "0" and prev.isdigit())):
                out.append(("ń" if c == "I" else "ǵ", True))
            else:
                out.append((c, False))
        else:
            out.append((c, False))
    return out


def fill_styles(chars):
    """A phonetic glyph is set in a regular font even inside a bold or italic word: give it the
    style of the letter it touches, left first, else right."""
    for idx, (t, st) in enumerate(chars):
        if st != "?":
            continue
        new = None
        for rng in (range(idx - 1, -1, -1), range(idx + 1, len(chars))):
            for k in rng:
                if chars[k][0].isspace():
                    break
                if chars[k][1] != "?":
                    new = chars[k][1].replace("^", "")
                    break
            if new is not None:
                break
        chars[idx] = (t, new or "")


def paragraphs(doc):
    """Yield entries as lists of (char, style); style has B (bold), I (italic)."""
    para = []
    started = False
    for pno in range(FIRST_PAGE - 1, len(doc)):
        page = doc[pno]
        for blk in page.get_text("rawdict")["blocks"]:
            for ln in blk.get("lines", []):
                x0, y0 = ln["bbox"][0], ln["bbox"][1]
                if y0 < 125:                                  # running head
                    continue
                chars = []
                for sp in ln["spans"]:
                    font = re.sub(r"^[A-Z]{6}\+", "", sp["font"])
                    st = ("B" if "Bold" in font else "") + ("I" if "Italic" in font else "")
                    if sp["flags"] & 1:                       # superscript: homonym number
                        st += "^"
                    t = "".join(c["c"] for c in sp["chars"])
                    for ch, phon in map_span(font, t):
                        chars.append((ch, "?" if phon else st))
                fill_styles(chars)
                text = "".join(c for c, _ in chars).strip()
                if not text:
                    continue
                if re.fullmatch(r"\w", text) and x0 > 250:     # letter heading
                    started = True
                    continue
                if text.startswith("REȚEAUA") or text.startswith("REŢEAUA"):
                    if para:
                        yield para
                    return
                if not started:
                    continue
                if x0 > 130:                                  # indented first line: a new entry
                    if para:
                        yield para
                    para = []
                elif para:
                    para.append((" ", ""))
                para.extend(chars)
    if para:
        yield para


def runs(chars):
    out = []
    for c, st in chars:
        if out and out[-1][1] == st:
            out[-1][0] += c
        else:
            out.append([c, st])
    return out


def clean_head(w):
    w = norm(w).strip(" ,.;:()[]")
    return re.sub(r"\d+$", "", w).strip()


REFS = r"(?:ALAR|AMN|Note|MN|Supl|h\.)"
GLOSS_RE = re.compile(r"‛([^’‛]*?)(?:’|‛(?=\s)|(?=\s+" + REFS + r"))")


def parse(chars):
    tr = str.maketrans("şţŞŢ", "șțȘȚ")
    chars = [(c2, st) for c, st in chars for c2 in c.translate(tr)]     # one code point each
    k = 0
    while k < len(chars) and chars[k][0] in " ■":
        k += 1
    new = any(c == "■" for c, _ in chars[:k])
    chars = chars[k:]
    text = "".join(c for c, _ in chars)
    # pointer entry: "X vezi Y[, Z]."
    m = re.match(r"(.+?)\s+vezi\s+(.+?)\.?\s*$", text)
    if m and len(m.group(1).split()) <= 3 and "‛" not in m.group(1):
        heads = [clean_head(x) for x in re.split(r",\s*", m.group(2))]
        return {"head": clean_head(m.group(1).split(",")[0]), "vezi": [h for h in heads if h],
                "glosses": [], "new": new, "pos": ""}
    # headword: the first bold word (superscript digits dropped)
    i = 0
    head = ""
    while i < len(chars) and "B" in chars[i][1] and chars[i][0] not in ", ":
        if "^" not in chars[i][1]:
            head += chars[i][0]
        i += 1
    head = clean_head(head)
    if not head:
        return None
    e = {"head": head, "vezi": [], "glosses": [], "pos": "", "new": new}
    spans = [(mg.start(), mg.end(), mg.group(1)) for mg in GLOSS_RE.finditer(text, i)]
    if not spans:
        return finish(e, text[i:])
    inside = [False] * len(text)
    for a0, b0, _ in spans:
        for x in range(a0, b0):
            inside[x] = True
    # the head part ends at the first example: an italic word outside a gloss, after the first gloss
    cutoff = len(text)
    x = spans[0][1]
    while x < len(text):
        if not inside[x] and "I" in chars[x][1] and re.match(r"[^\W\d_]{2}", text[x:x + 2]):
            cutoff = x
            break
        x += 1
    # a new bold form after the first gloss takes the glosses after it
    forms = []
    x = spans[0][1]
    while x < cutoff:
        if not inside[x] and "B" in chars[x][1] and "I" not in chars[x][1] and "^" not in chars[x][1] \
                and text[x].isalpha():
            y = x
            while y < cutoff and "B" in chars[y][1] and text[y] not in ",;( ":
                y += 1
            w = clean_head(text[x:y])
            if re.search(r"[^\W\d_º]{2}", w):
                forms.append((x, w))
            x = y
        x += 1
    for a0, b0, g in spans:
        if a0 >= cutoff:
            break
        cur = head
        for fx, fw in forms:
            if fx < a0 and re.search(r"[^\W\d_]", fw):
                cur = fw
        e["glosses"].append((cur, g))
    return finish(e, text[i:spans[0][0]])


POS_RE = re.compile(r"(?:^|[\s,(])(vb\.|s\.\s?[fmn]\.|s\.(?=\s|$)|adj\.|adv\.|loc\. adv\.|interj\.|prep\.|"
                    r"conj\.|pron\.|num\.)")
POS_OF = {"vb.": "verb", "adj.": "adj", "adv.": "adv", "loc. adv.": "adv", "interj.": "other",
          "prep.": "prep", "conj.": "conj", "pron.": "pron", "num.": "num"}


def finish(e, pos_text):
    m = POS_RE.search(re.sub(r"\s+", " ", pos_text))
    if m:
        e["pos"] = POS_OF.get(m.group(1), "noun")
    return e


def bare(w):
    """Letters only, without diacritics: for comparing a pointer with its target."""
    w = unicodedata.normalize("NFD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z]", "", w.translate(str.maketrans("ɣδϑρ", "gdtr")))


def split_gloss(g):
    g = re.sub(r"^\[lit\.\]\s*", "", g.strip())
    g = re.sub(r"\s+", " ", g).strip(" ;,.")
    parts = [x.strip() for x in re.split(r";\s+", g)]
    return [x for x in parts if re.search(r"[^\W\d_]{2}", x)]


def main():
    doc = pymupdf.open(PDF)
    entries = [e for e in (parse(p) for p in paragraphs(doc)) if e]
    by_head = {}
    for e in entries:
        if e["glosses"]:
            by_head.setdefault(e["head"], e)
    rows, seen = [], set()

    def add(h, g, pos):
        for x in split_gloss(g):
            k = (h, x)
            if h and k not in seen:
                seen.add(k)
                rows.append((norm(h), norm(x), "ro", pos))

    for e in entries:
        for form, g in e["glosses"]:
            add(form, g, e["pos"] if form == e["head"] else "")
    unresolved = 0
    for e in entries:
        if e["vezi"]:
            # "X vezi Y" is a variant of Y only when it names one word that looks like X; a list
            # ("ĉorŭ vezi fĉorŭ, fusŭ, gúșă") or an unlike word ("curdéli vezi bagŭ") points to an
            # expression in Y's entry
            t = by_head.get(e["vezi"][0]) if len(e["vezi"]) == 1 else None
            if t is not None and difflib.SequenceMatcher(None, bare(e["head"]), bare(t["head"])).ratio() < 0.5:
                t = None
            if t is None:
                unresolved += 1
                continue
            for form, g in t["glosses"]:
                if form == t["head"]:
                    add(e["head"], g, t["pos"])
    rows.sort(key=lambda r: (r[0].lower(), r[0]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    if os.environ.get("GLOSAR_DEBUG"):
        with open(os.environ["GLOSAR_DEBUG"], "w", encoding="utf-8") as f:
            for e in entries:
                f.write(f"{e['head']}\t{e.get('pos', '')}\t{e['vezi']}\t{e['glosses']}\n")
    print(f"{len(entries)} entries ({sum(1 for e in entries if e['new'])} marked ■), "
          f"{sum(1 for e in entries if e['vezi'])} 'vezi' ({unresolved} unresolved); "
          f"{len(rows)} rows, {len({r[0] for r in rows})} headwords -> {os.path.basename(OUT)}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
