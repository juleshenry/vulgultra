#!/usr/bin/env python3
"""Saramandu (coord.), Tiugan, Floarea, Celac, Bojoga, *Dicționarul dialectului meglenoromân*,
the instalments printed in *Fonetică și Dialectologie* (Institutul de Lingvistică, București):

    B        FD XXX 2011,   pp. 51-117   raw/saramandu_dmr_fd/FD2011.pdf (whole volume, PDF pp. 49-113)
    C (part) FD XXXI 2012,  pp. 79-196   raw/saramandu_dmr_fd/FD2012.pdf (the volume PDF on lingv.ro keeps
                                         only the intro and the last page of C: PDF p. 83)
    Č, D-Dr  FD XXXIV 2015, pp. 134-241  raw/saramandu_dmr_fd/FD 2015-13-Saramandu.pdf
    Du-Dv    FD XXXV 2016,  pp. 163-204  raw/saramandu_dmr_fd/FD 2016-13-Saramandu.pdf
    Ḑ-F      FD XXXVI 2017, pp. 139-189  raw/saramandu_dmr_fd/FD 2017-15-NSaramandu.pdf + FD 2017-16-...
    G        FD XXXVII 2018, pp. 183-206 raw/saramandu_dmr_fd/diacronia-A29397.pdf

(A-Ă, FD XXIX 2010, is not online: lingv.ro's FD2010.pdf leaves it out and Diacronia has no PDF.)

The PDFs are born-digital, two columns. The Megleno-Romanian letters are set in legacy phonetic fonts
(Fiume, Fieri, VOCALE_A-I, Cons, FoneticeNormal, Times-NewRomanPlusA1/A2, ZRCola) that put them on
Latin-1 code points, so the text is read span by span with PyMuPDF and every span's characters are
mapped by the font's own table (GLYPHS below; established by looking at each glyph on the page
image). In the 2015 file the plain Times fonts also carry a broken encoding (ț -> Ń, Ț -> ł).

Entry grammar (the source's own):
    headword[^n], forms..., [pl. forms] pos. [III. Tranz.] Sigla refs; ... Dms. [1.] Romanian meaning.
        Example in italics. (Romanian translation.) Siglum. [2.] Meaning ...
    Var.: variant (siglum), variant ...
    Et.: etymology.
    headword vezi other.
Output rows: one per headword and numbered sense, the Romanian meaning as printed (trailing full stop
dropped); "X vezi Y" and the "Var.:" forms get Y's meanings (Y looked up with its homonym number if
one is printed, otherwise only when Y is unambiguous). Proverbs (♦), examples and the locutions
printed under an entry ("Am dor. A-l durea." under dor) are left out; source references and
part-of-speech labels that the layout lets into a meaning are cut from it.
(A-Ă, FD 2010, and the body of C, FD 2012, are in the printed volumes and in the book
Dicționarul dialectului meglenoromân, general și etimologic, vol. I (A-C), 2013, but in neither
the lingv.ro volume PDFs nor Diacronia, whose records BDD-A15299 and BDD-A15319 have no PDF.
No instalment after G (FD XXXVII 2018) appeared in FD 2019-2023.)

    .venv/bin/python3 parse_saramandu-2011-dmr.py      (needs PyMuPDF)
"""
import csv
import os
import re
import sys
import unicodedata
from collections import Counter, defaultdict

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "saramandu_dmr_fd")
OUT = os.path.join(HERE, "saramandu-2011-dmr.tsv")

# (file, first PDF page, last PDF page, instalment label, broken-Times flag)
SOURCES = [
    ("FD2011.pdf", 53, 113, "B", False),
    ("FD2012.pdf", 83, 83, "C", False),
    ("FD 2015-13-Saramandu.pdf", 5, 108, "Č-Dr", True),
    ("FD 2016-13-Saramandu.pdf", 5, 42, "Du-Dv", False),
    ("FD 2017-16-NSaramandu.pdf", 1, 47, "Ḑ-F", False),
    ("diacronia-A29397.pdf", 5, 24, "G", False),
]

IB, AC = "\u032F", "\u0301"
FIUME = {"˜": "i" + IB, "£": "ǫ" + AC, "×": "ĺ", "©": "u" + IB, "¤": "o" + IB, "³": "ǫ", "Ö": "ḱ",
         "µ": "ę", "μ": "ę", "Ë": "ḑ", "Í": "ǵ", "¦": "ú", "¡": "ó", "²": "ă" + AC, "â": "ń",
         "Ñ": "h" + AC, "–": "í", "q": "ę", "p": "ę" + AC, "'": "ĺ"}
AI = {"÷": "e" + IB, "¨": "ę" + AC, "¦": "ę", "b": "ă" + AC}
CONS = {"-": "ğ", "7": "ḱ", "'": "ḑ", "0": "ǵ", ":": "ĺ", "I": "ń", "É": "ǫ" + AC, "2": "h" + AC}
FON = {"é": "e" + IB, "}": "i" + IB}
A1 = {"Q": "I" + IB, "A": "ę" + AC, "R": "i" + IB, "I": "í", "y": "U" + IB, "l": "o" + IB, '"': "á",
      "{": "u" + IB, "n": "ú", "i": "O" + IB, "\\": "ó", ">": "Ę", "0": "Ă" + AC, ";": "ë", "u": "ü",
      "d": "ö"}
A2 = {"@": "ğ", "G": "Ĺ", "9": "Ḑ", "M": "Ń", "E": "Ḱ", "4": "č", "0": "ç", "C": "H" + AC, "?": "Ğ",
      ":": "ḑ", "3": "Č", "n": "ž", "N": "ń", "B": "ğ"}
ZR = {"\ue7e5": "U" + IB, "\ue72f": "u" + IB, "\uea01": "ḱ", "\ueb17": "ɣ" + AC, "ʢ": IB}
TIMES = {"\uf020": " "}
TIMES_2015 = {"\uf020": " ", "Ń": "ț", "ł": "Ț"}


def glyph_table(font, broken):
    if font.startswith(("Fiume", "Fieri")):
        return FIUME
    if font in ("A-I", "VOCALE_A-I", "V_it_A-I"):
        return AI
    if font == "Cons":
        return CONS
    if font == "FoneticeNormal":
        return FON
    if font.startswith(("Times-NewRomanPlusA1", "TimesNewRomanPlusA1")):
        return A1
    if font.startswith(("Times-NewRomanPlusA2", "TimesNewRomanPlusA2")):
        return A2
    if font.startswith(("00ZRCola", "TITUSCyberbit")):
        return ZR
    return TIMES_2015 if broken else TIMES


SKIP_FONTS = ("FreeSerif", "Helvetica")   # Diacronia's download stamp
BODY_TOP, BODY_BOTTOM = 125.0, 700.0


def norm(s):
    s = s.replace("ş", "ș").replace("ţ", "ț").replace("Ş", "Ș").replace("Ţ", "Ț")
    return unicodedata.normalize("NFC", s)


# --------------------------------------------------------------------------- page -> styled lines
class Line:
    __slots__ = ("x0", "y0", "y1", "chars", "col")

    def __init__(self, x0, y0, y1, chars, col):
        self.x0, self.y0, self.y1, self.chars, self.col = x0, y0, y1, chars, col


def fill_styles(chars):
    """A glyph from a phonetic font carries no bold/italic of its own (bold is faked by overprinting):
    give it the style of the letter it touches, left first, else right."""
    for idx, (t, st, x0, x1) in enumerate(chars):
        if not st.startswith("?"):
            continue
        sup = "^" if "^" in st else ""
        new = None
        for k in range(idx - 1, -1, -1):
            if chars[k][0].isspace():
                break
            if not chars[k][1].startswith("?"):
                new = chars[k][1].replace("^", "")
                break
        if new is None:
            for k in range(idx + 1, len(chars)):
                if chars[k][0].isspace():
                    break
                if not chars[k][1].startswith("?"):
                    new = chars[k][1].replace("^", "")
                    break
        chars[idx] = (t, (new or "") + sup, x0, x1)


def page_lines(page, broken):
    """Return per-column lists of Line; each Line.chars is a list of (text, style, x0, x1),
    style a string of B (bold) I (italic) ^ (superscript)."""
    mid = page.rect.width / 2
    raw = []
    placed = []     # (char, x0, baseline) of glyphs already taken, to drop fake-bold overprints
    for blk in page.get_text("rawdict")["blocks"]:
        for ln in blk.get("lines", []):
            x0, y0, x1, y1 = ln["bbox"]
            if y0 < BODY_TOP or y0 > BODY_BOTTOM:
                continue
            chars = []
            for sp in ln["spans"]:
                font = re.sub(r"^[A-Z]{6}\+", "", sp["font"])
                if font.startswith(SKIP_FONTS):
                    continue
                table = glyph_table(font, broken)
                fl = sp["flags"]
                style = ("B" if ("Bold" in font or fl & 16) else "") + \
                        ("I" if ("Italic" in font or fl & 2) else "") + ("^" if fl & 1 else "")
                if table not in (TIMES, TIMES_2015) and "Bold" not in font and "Italic" not in font:
                    style = "?" + ("^" if fl & 1 else "")    # phonetic font: style taken from neighbours
                for c in sp["chars"]:
                    cx0, cy0, cx1, cy1 = c["bbox"]
                    oy = c["origin"][1]
                    if c["c"] != " " and any(pc == c["c"] and abs(px - cx0) < 1.6 and abs(py - oy) < 1.0
                                             for pc, px, py in placed[-12:]):
                        continue                          # overprinted (fake bold) glyph
                    if c["c"] != " ":
                        placed.append((c["c"], cx0, oy))
                    chars.append((table.get(c["c"], c["c"]), style, cx0, cx1))
            fill_styles(chars)
            if chars and "".join(t for t, *_ in chars).strip():
                raw.append(Line(x0, y0, y1, chars, 0 if x0 < mid - 5 else 1))
    cols = []
    for col in (0, 1):
        ls = sorted((l for l in raw if l.col == col), key=lambda l: (l.y0 + l.y1) / 2)
        merged = []
        for l in ls:
            if merged:
                m = merged[-1]
                h = min(m.y1 - m.y0, l.y1 - l.y0)
                ov = min(m.y1, l.y1) - max(m.y0, l.y0)
                if ov > 0.5 * h:
                    # same baseline: merge, keep x order, add a space between separate pieces
                    a, b = (m, l) if m.x0 <= l.x0 else (l, m)
                    sep = [] if a.chars[-1][0].isspace() or b.chars[0][0].isspace() else [(" ", "", a.chars[-1][3], a.chars[-1][3])]
                    merged[-1] = Line(min(m.x0, l.x0), min(m.y0, l.y0), max(m.y1, l.y1),
                                      a.chars + sep + b.chars, col)
                    continue
            merged.append(l)
        cols.append(merged)
    return cols


# --------------------------------------------------------------------------- lines -> paragraphs
def paragraphs(doc_specs):
    """Yield paragraphs: list of (text, style) chars, across pages and columns in reading order."""
    para = []
    for fname, a, b, label, broken in doc_specs:
        doc = pymupdf.open(os.path.join(RAW, fname))
        for pno in range(a - 1, b):
            for lines in page_lines(doc[pno], broken):
                if not lines:
                    continue
                xs = sorted(l.x0 for l in lines)
                margin = xs[max(0, len(xs) // 10)]
                for l in lines:
                    indented = l.x0 > margin + 7
                    text = "".join(t for t, *_ in l.chars).strip()
                    if not text:
                        continue
                    if indented and para:
                        yield para
                        para = []
                    if para:
                        para.append(("\n", ""))
                    for t, st, *_ in l.chars:
                        for ch in t:
                            para.append((ch, st))
            yield_label = label
        if para:
            yield para
            para = []


# --------------------------------------------------------------------------- de-hyphenation
def join_lines(chars, vocab):
    """chars: list of (ch, style) with '\n' at line ends. Resolve end-of-line hyphens."""
    out = []
    i = 0
    n = len(chars)
    while i < n:
        ch, st = chars[i]
        if ch == "\n":
            # strip trailing spaces
            while out and out[-1][0] == " ":
                out.pop()
            if out and out[-1][0] == "-" and (len(out) < 2 or out[-2][0].isalpha()):
                # word broken by hyphen: drop it if the joined word is known unbroken
                j = len(out) - 2
                while j >= 0 and out[j][0].isalpha():
                    j -= 1
                left = "".join(c for c, _ in out[j + 1:-1])
                k = i + 1
                while k < n and chars[k][0] == " ":
                    k += 1
                m = k
                while m < n and chars[m][0].isalpha():
                    m += 1
                right = "".join(c for c, _ in chars[k:m])
                if right and (left + right).lower() in vocab and (left + "-" + right).lower() not in vocab:
                    out.pop()
                i = k
                continue
            out.append((" ", st))
            i += 1
            continue
        out.append((ch, st))
        i += 1
    return out


WORD = re.compile(r"[^\W\d_][^\W\d_\u0300-\u036f]*(?:[\u0300-\u036f][^\W\d_]*)*(?:-[^\W\d_]+)*", re.U)


# --------------------------------------------------------------------------- entry parsing
SIGLA = r"(?:ALDM|ALR|AtaM|Can(?:\s*T)?|Cap|Cerna|Dms|DP|Kats|MP|Pap(?:\s*M)?|Wild|W)"
SIGLUM_AT = re.compile(r"\s*" + SIGLA + r"(?![^\W\d_])")
POS_MAP = [("vb", "verb"), ("s.f", "noun"), ("s.m", "noun"), ("s.n", "noun"), ("s.", "noun"),
           ("subst", "noun"), ("adj", "adj"), ("adv", "adv"), ("loc. adv", "adv"), ("prep", "prep"),
           ("conj", "conj"), ("pron", "pron"), ("num", "num"), ("interj", "other"), ("art", "other"),
           ("n. pr", "other"), ("n.pr", "other"), ("n. pers", "other")]


def runs(chars):
    """Group (ch, style) into [text, style] runs (superscript folded into its own run)."""
    rs = []
    for ch, st in chars:
        if rs and rs[-1][1] == st:
            rs[-1][0] += ch
        else:
            rs.append([ch, st])
    return rs


def plain(chars):
    return "".join(c for c, _ in chars)


def strip_sup(s):
    return re.sub(r"\s+", " ", s).strip(" ,.;:")


def clean_word(w):
    w = norm(w).strip(" ,.;:()[]")
    w = re.sub(r"\d+$", "", w)          # homonym number printed as superscript
    return w.strip()


def skip_sigla(text, pos):
    """From pos, skip source references ('Can2 384; Cap 37 s.v. x, 118; Dms.'). Return new pos."""
    while True:
        m = SIGLUM_AT.match(text, pos)
        if not m:
            return pos
        j = m.end()
        if re.match(r" (?=[A-ZĂÂÎȘȚŞŢ][a-zăâîșțşţ]{2,})", text[j:]):    # 'Dms Flecăreală' (stop missing)
            return j + 1
        while j < len(text):
            c = text[j]
            if c == ";":
                j += 1
                # a bare page list continuing the same reference ('Cap 106; 114; Dms.')
                mnum = re.match(r"\s*\d+[\d/,\s–-]*;", text[j:])
                if mnum:
                    j += mnum.end()
                break
            if c == "." and (j + 1 >= len(text) or text[j + 1] == " "):
                k = j + 1
                while k < len(text) and text[k] == " ":
                    k += 1
                if k >= len(text) or text[k].isupper() or text[k] in "„“\"(♦" or \
                        re.match(r"\d+\.", text[k:]) or SIGLUM_AT.match(text, j + 1):
                    j += 1
                    break
            j += 1
        pos = j


def split_senses(chars, start):
    """From start, collect the roman (non-italic, non-bold) meaning text of each sense.
    Sense numbers are bold 'N.'; the meaning runs until the first italic or bold char."""
    senses = []
    i = start
    n = len(chars)
    text = plain(chars)
    while i < n:
        # skip spaces
        while i < n and chars[i][0] == " ":
            i += 1
        if i >= n:
            break
        m = re.match(r"(\d+)\.\s*", text[i:])
        if m and "B" in chars[i][1]:
            i += m.end()
            continue
        # skip references in front of the meaning
        j = skip_sigla(text, i)
        if j != i:
            i = j
            continue
        if "I" in chars[i][1] or "B" in chars[i][1]:
            # an example or a bold sense number later on: find the next bold sense number
            m2 = None
            for mm in re.finditer(r"(?<![\w/])(\d+)\.\s", text[i:]):
                k = i + mm.start()
                if "B" in chars[k][1] and "I" not in chars[k][1]:
                    m2 = k
                    break
            if m2 is None:
                break
            i = m2
            continue
        # roman meaning text; an italic word inside a sentence (a place name, a cited form) stays,
        # an italic run after a full stop is an example and ends the meaning
        j = i
        while j < n:
            st = chars[j][1]
            if "B" in st:
                break
            if "I" in st:
                k = j - 1
                while k >= i and chars[k][0] == " ":
                    k -= 1
                if k < i or text[k] in ".;:)!?„\"":
                    break
                # italic run mid-sentence: keep it if roman text resumes without a sentence end
                e = j
                while e < n and ("I" in chars[e][1] or chars[e][0].isspace()):
                    e += 1
                run = text[j:e].strip()
                if run and run[0] not in ".;:„\"" and len(run.split()) <= 3 and (
                        e >= n or ("B" not in chars[e][1]
                                   and not run.endswith((".", "!", "?", ";", ":")))):
                    j = e
                    continue
                break
            j += 1
        seg = text[i:j]
        # an Italic label inside roman text ("F i g.", "L i t.") and trailing references
        senses.append(seg)
        i = j
    out = []
    for seg in senses:
        seg = re.split(r"(?<=[.;:!?])\s*[„\"]", seg)[0]
        seg = re.sub(r"\bF\s?i\s?g\.", "Fig.", seg)
        seg = re.sub(r"\bL\s?i\s?t\.", "Lit.", seg)
        seg = re.sub(r"\bP\.\s?e\s?x\s?t\.", "P. ext.", seg)
        seg = seg.lstrip(" .;,:")
        # cut at a reference that follows a full stop or semicolon
        parts = re.split(r"(?<=[.;])\s+(?=" + SIGLA + r"(?![^\W\d_]))", seg)
        keep = []
        for p in parts:
            if SIGLUM_AT.match(p) and keep:
                q = skip_sigla(p, 0)
                p = p[q:]
            elif SIGLUM_AT.match(p):
                q = skip_sigla(p, 0)
                p = p[q:]
            keep.append(p)
        seg = " ".join(x.strip() for x in keep if x.strip())
        seg = re.sub(r"\s+", " ", seg).strip()
        seg = re.sub(r"\s*\([^)]*$", "", seg).strip()
        seg = seg.rstrip(" ;,:")
        if seg.endswith(".") and not re.search(r"\b(?:etc|s\.v|cca|lit|ș\.a)\.$", seg):
            seg = seg[:-1]
        if len(seg) < 2 or not re.search(r"[^\W\d_]{2}", seg):
            continue
        if re.fullmatch(r"(?:[IVX]+\.?\s*)?(?:Tranz|Intranz|Refl|Impers|Unipers)[\w.,\sșiî]*", seg):
            continue
        out.append(norm(seg))
    return out


def parse_entry(chars):
    """chars: de-hyphenated (ch, style) list of the head paragraph. Returns dict or None."""
    text = plain(chars)
    if not text.strip() or "B" not in chars[0][1]:
        return None
    # headword = leading bold run (without superscript)
    i = 0
    n = len(chars)
    while i < n and ("B" in chars[i][1] or chars[i][0] == " ") and chars[i][0] not in ",":
        if "I" in chars[i][1] and "B" in chars[i][1] and i > 0 and "I" not in chars[0][1]:
            break
        i += 1
    head = text[:i]
    # stop at ' vezi'
    m = re.match(r"(.*?)\s+vezi\b", head)
    if m:
        head = m.group(1)
        i = len(m.group(1))
    head_clean = clean_word(re.sub(r"\s+", " ", head))
    if not head_clean or not re.search(r"[^\W\d_]", head_clean):
        return None
    rest = text[i:]
    entry = {"head": head_clean, "senses": [], "pos": "", "vezi": None, "vars": []}
    mv = re.match(r"\s*\d*\s*vezi\s+(.+?)\s*\.?\s*$", rest)
    if mv:
        tgt = mv.group(1)
        # homonym number superscript is a digit right after the word
        tgt = re.sub(r"\([^()]*\)?\s*\.?$", "", tgt.strip())
        mm = re.match(r"(.+?)\s*(\d*)\s*[.,]?$", tgt.strip())
        if mm:
            entry["vezi"] = (clean_word(mm.group(1)), mm.group(2))
        return entry
    # grammar part: forms (bold), pl. (italic), pos (italic), roman numerals, Tranz./Intranz.
    j = i
    pos_text = []
    while j < n:
        c, st = chars[j]
        if c in " ,.;" or "^" in st:
            j += 1
            continue
        if "B" in st and "I" not in st:
            # another form, or a bold sense number
            if re.match(r"\d+\.", text[j:]):
                break
            while j < n and "B" in chars[j][1] and chars[j][0] != ",":
                j += 1
            continue
        if "I" in st:
            k = j
            while k < n and "I" in chars[k][1]:
                k += 1
            pos_text.append(text[j:k])
            j = k
            continue
        m3 = re.match(r"(?:[IVX]+[.,]?(?=\s)|pl\.|\([^()]{1,40}\)|Tranz\.|Intranz\.|Refl\.|Impers\.|Unipers\.|și\b|şi\b)\s*", text[j:])
        if m3:
            pos_text.append(m3.group(0))
            j += m3.end()
            continue
        break
    ptxt = "".join(c for c, st in chars[i:j] if "B" not in st and "^" not in st)
    ptxt_l = re.sub(r"\s+", "", ptxt.lower())
    ptxt_l = re.sub(r"^[,.;]*(?:pl\.?[,.;]*)?", "", ptxt_l)
    ptxt_l = re.sub(r"^(?:și|şi)", "", ptxt_l)
    for key, val in POS_MAP:
        if ptxt_l.startswith(key.replace(" ", "")):
            entry["pos"] = val
            break
    entry["senses"] = split_senses(chars, j)
    return entry


REF = r"(?:ALDM|ALR|AtaM|Can|Cap|Cerna|Dms|DP|Kats|MP|Pap|Wild)"


def clean_gloss(g):
    """Drop source references that slipped into a meaning ('Cap 241;', '(Can1 187)', 'h. 236/012;'),
    and example translations that were taken for a meaning ('(Odată, de mult ...) Cap2 26/14')."""
    if g.startswith("(") and re.search(r"\)\s*" + REF + r"\s?\w*\s+[\d/]+$", g):
        return ""
    g = re.sub(r"\s*\(" + REF + r"[^()]*\d[^()]*\)", "", g)
    g = re.sub(r"\s*\b" + REF + r"(?:\s?[MAT])?\d?\s+\d+(?:/\d+)?(?:\s*s\.v\.)?;?", "", g)
    g = re.sub(r"\s*\bCerna\s?[AT]/\d+(?:,\s*\d+)*;?", "", g)
    g = re.sub(r"^\d+\s+s\.v\.\s*", "", g)
    g = re.sub(r"^h\.\s*\d+/\d+;\s*", "", g)
    g = re.sub(r"[.;]\s*\d+(?:[;,]\s*(?:\d+|Dms))*$", "", g)
    if g.count(")") > g.count("("):
        g = g.rstrip(" )")
    g = re.sub(r"\s+", " ", g).strip(" ;,")
    if g in ("sau", "și", "şi") or not re.search(r"[^\W\d_]{2}", g):
        return ""
    return g


def parse_var(chars):
    """'Var.: form (siglum), form (siglum).' -> list of bold forms."""
    out = []
    for t, st in runs(chars):
        if "B" in st and "I" not in st and "^" not in st:
            for w in re.split(r"[,;]", t):
                w = clean_word(w)
                if w and re.search(r"[^\W\d_]", w) and not re.match(r"^\d", w):
                    out.append(w)
    return out


def main():
    paras = list(paragraphs(SOURCES))
    vocab = set()
    for p in paras:
        for w in WORD.findall(plain(p).replace("\n", " ")):
            vocab.add(w.lower())
    entries = []
    cur = None
    for p in paras:
        chars = join_lines(p, vocab)
        text = plain(chars).strip()
        if not text:
            continue
        if text.startswith(("Var.", "Var :")) and cur is not None:
            cur["vars"].extend(parse_var(chars[text.find(":") + 1 if ":" in text[:6] else 4:]))
            continue
        if text.startswith(("Et.", "Et ", "♦", "Sinonim", "Cf.", "Obs.")) or "B" not in chars[0][1]:
            continue
        if re.match(r"^[A-ZĂÂÎȘȚČĐḐḒḎḐḑĞ]\s*$", text):     # letter heading
            continue
        e = parse_entry(chars)
        if e is None:
            continue
        # a locution under the current entry ("Am dor. A-l durea." under dor): capitalised, no part
        # of speech, no "vezi"; proper names ("Nume de loc ...", "n.pr.") are entries of their own
        if (cur is not None and not e["pos"] and not e["vezi"] and e["head"][:1].isupper()
                and not (e["senses"] and re.match(r"(?:Nume|Numele|n\.\s?pr)", e["senses"][0]))):
            continue
        e["src"] = chars
        entries.append(e)
        cur = e

    # index by headword (with homonym number when one was printed, else plain)
    by_head = defaultdict(list)
    for e in entries:
        if e["senses"]:
            by_head[e["head"]].append(e)
    rows = []
    seen = set()

    def add(h, g, pos):
        h = norm(h)
        g = clean_gloss(g)
        # a part-of-speech label set in roman type was read as the start of the meaning
        m = re.match(r"(s\.\s?[fmn]\.|s\.|adv\.|adj\.|vb\.(?:\s?[IV]+\.?)?|interj\.|prep\.|conj\.|"
                     r"n\.\s?pr\.|num\.|pron\.)\s*", g)
        if m:
            lab = m.group(1).replace(" ", "")
            g = g[m.end():].strip()
            if not pos:
                pos = next((v for k, v in POS_MAP if lab.startswith(k.replace(" ", ""))), "")
        g = re.sub(r"^v\.\s+", "", g)
        if (re.match(r"vezi|în(?: expr\.?)?$|folosit (?:adjectival|adverbial)$", g)
                or not re.search(r"[^\W\d_]{2}", g)):
            return
        k = (h, g)
        if k in seen or not h or not g:
            return
        seen.add(k)
        rows.append((h, g, "ro", pos))

    for e in entries:
        for g in e["senses"]:
            add(e["head"], g, e["pos"])
    unresolved = 0
    for e in entries:
        if e["vezi"]:
            tgt, num = e["vezi"]
            cands = by_head.get(tgt, [])
            if len(cands) == 1 or (cands and num):
                t = cands[0] if len(cands) == 1 else None
                if t is None:
                    # homonym number: the n-th entry of that headword, in dictionary order
                    try:
                        t = cands[int(num) - 1]
                    except (ValueError, IndexError):
                        t = None
                if t is not None:
                    for g in t["senses"]:
                        add(e["head"], g, t["pos"])
                    continue
            unresolved += 1
            if os.environ.get("DMR_DEBUG"):
                print("unresolved vezi:", e["head"], "->", tgt, num, file=sys.stderr)
    for e in entries:
        for v in e["vars"]:
            if v != e["head"]:
                for g in e["senses"]:
                    add(v, g, e["pos"])
    if os.environ.get("DMR_DEBUG"):
        def marked(cs):
            o, last = [], None
            for c, st in cs:
                if st != last:
                    o.append("<" + st + ">")
                    last = st
                o.append(c)
            return "".join(o)
        with open(os.environ["DMR_DEBUG"], "w", encoding="utf-8") as f:
            for e in entries:
                f.write(f"{e['head']}\t{e['pos']}\t{e['vezi']}\t{' | '.join(e['senses'])}\t{e['vars']}\t{marked(e['src'])[:400]}\n")
    rows.sort(key=lambda r: (r[0].lower(), r[0]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        for r in rows:
            w.writerow(r)
    heads = {r[0] for r in rows}
    print(f"{len(entries)} entries parsed; {sum(1 for e in entries if e['senses'])} with meanings; "
          f"{sum(1 for e in entries if e['vezi'])} 'vezi' ({unresolved} unresolved); "
          f"{len(rows)} rows, {len(heads)} headwords -> {os.path.relpath(OUT, HERE)}", file=sys.stderr)


if __name__ == "__main__":
    main()
