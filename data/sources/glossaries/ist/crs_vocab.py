"""Shared reading of the Istriot dictionaries of the Centro di Ricerche Storiche, Rovigno, from
archive.org's OCR text (the `_djvu.txt` of the items RovignoAtti-NN-YYYY). Used by
parse_pellizzer-1992-rovigno.py, parse_balbi-2003-gallesano.py, parse_cergna-2016-valle.py and
parse_cernecca-1986-valle.py.

The dictionaries spell the voiced sibilant with ʃ (and Rovigno writes eî, oû for its diphthongs);
the OCR reads ʃ as f (now and then j or s). f_to_esh() decides each f of a headword by lining the
headword up (edit distance) with the closest word of the Italian gloss: an f that falls on an
Italian s, z or g (Rovigno caʃoùpula ~ casupola, uʃànsa ~ usanza) is ʃ; one that falls on an
Italian f (feîso ~ fisso), or a headword like no gloss word, keeps the OCR's f. A headword
that the OCR begins with a capital S (Svulasà) begins with ʃ.
"""
import csv
import difflib
import re
import unicodedata

ACCENTS = str.maketrans("àèìòùáéíóúâêîôûäëïöü", "aeiouaeiouaeiouaeiou")
ABBREV = {"dim", "accr", "pegg", "vezz", "es", "lat", "fig", "scherz", "ecc", "cfr", "id", "v", "s", "m",
          "f", "pl", "agg", "avv", "sec", "lett", "ven", "it", "triest", "dign", "rov", "gall", "vall",
          "ant", "sim", "spec", "detto", "dial", "pop", "loc", "prov", "sp", "fr", "ted", "gr", "sl",
          "cr", "volg", "rifl", "intr", "tr", "sost", "part", "pass", "pres", "ger", "num", "pron",
          "prep", "cong", "inter", "escl", "art", "dimin", "accresc", "spreg", "bot", "zool", "mar",
          "fam", "lo", "d", "e", "o", "c", "n", "p", "ca", "sig", "sing", "plur", "anat", "agr", "ecc",
          "ital", "friul", "venez", "istr", "dalm", "croat", "slov", "ted", "ingl", "giul", "tosc",
          "letteral", "letter", "estens", "scient", "vc", "der", "mar", "comun", "partic", "gen"}


def norm(s):
    return unicodedata.normalize("NFC", s)


def paragraphs(path, first_line=0):
    """OCR text -> list of paragraphs (lines joined; end-of-line hyphens resolved)."""
    lines = open(path, encoding="utf-8").read().split("\n")[first_line:]
    paras, cur = [], []
    for ln in lines:
        s = ln.strip()
        if not s:
            if cur:
                paras.append(cur)
                cur = []
            continue
        cur.append(s)
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        t = p[0]
        for nxt in p[1:]:
            if re.search(r"[a-zàèìòù]-$", t) and re.match(r"[a-zàèìòù]", nxt):
                t = t[:-1] + nxt
            else:
                t += " " + nxt
        out.append(norm(re.sub(r"\s+", " ", t)).strip())
    return out


def first_sentence(t):
    """Text up to the first full stop that ends a sentence (not an abbreviation)."""
    for m in re.finditer(r"\.(?=\s|$)", t):
        before = re.search(r"([^\W\d_]+)$", t[:m.start()])
        w = before.group(1).lower() if before else ""
        if w in ABBREV or (len(w) == 1):
            continue
        rest = t[m.end():].lstrip()
        if not rest or rest[0].isupper() or rest[0] in "«\"“*(/£" or rest[0].isdigit() or len(w) >= 3:
            return t[:m.start()]
    return t


def senses(rest):
    """'1. Filare. Example ... 2. Scappare. ...' -> ['Filare', 'Scappare']; else [first sentence]."""
    parts = re.split(r"(?:^|\s)\d\.\s+(?=[A-ZÀÈÌÒÙ(«\"])|(?<=[.;])\s\d\.\s+(?=[a-z])", " " + rest)
    parts = [p for p in parts if p.strip()]
    if len(parts) > 1 and not re.match(r"\s*\d", rest.strip()):
        parts = parts[1:] if not re.search(r"[^\W\d_]{3}", parts[0]) else parts
    out = []
    for p in parts:
        g = first_sentence(p.strip())
        g = re.split(r":\s|\s/\s|^/\s|\s«", g)[0]          # an example follows a colon (italic / as OCR'd)
        g = re.sub(r"^(?:T\.\s?\w+\.|\(?(?:fig|scherz|spreg|volg|pop|ant|estens)\.\)?)\s*[-–—]?\s*", "", g.strip())
        g = re.split(r"\s[\\*]\s", g)[0]                     # the etymology mark *
        g = g.strip(" ,;:-–—.")
        if g.count("(") > g.count(")"):
            g = g[:g.rindex("(")].strip(" ,;")
        g = re.sub(r"\s+", " ", g)
        if re.match(r"(?:Anche|V\.|Vedi|Cfr\.|Lo stesso che|Dal|Dall’|Dall'|Da)\b", g):
            continue
        if re.search(r"[^\W\d_]{2}", g):
            out.append(g)
    return out


def bare(s):
    return re.sub(r"[^a-z]", "", s.lower().translate(ACCENTS))


VOWELS = set("aeiou")


def align(a, b):
    """Edit-distance alignment of two bare strings; returns (cost, {index in a: index in b})."""
    def sub(x, y):
        if x == y:
            return 0.0
        if x in VOWELS and y in VOWELS:
            return 0.5
        if x == "f" and y in "szgc":
            return 0.5
        return 1.0
    n, m = len(a), len(b)
    d = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        d[i][0] = i
    for j in range(1, m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + sub(a[i - 1], b[j - 1]))
    i, j, pairs = n, m, {}
    while i > 0 and j > 0:
        if d[i][j] == d[i - 1][j - 1] + sub(a[i - 1], b[j - 1]):
            pairs[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif d[i][j] == d[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return d[n][m], pairs


def f_to_esh(head, glosses, letters="szgc"):
    """Decide each f of an OCR headword: ʃ when it lines up with an Italian s/z/g/c."""
    if "f" not in head and not head.startswith("S"):
        return head
    if re.match(r"S[a-zàèìòù]", head):
        head = "ʃ" + head[1:]                # the OCR's capital S for an initial ʃ
    if "f" not in head:
        return head
    words = [w for g in glosses for w in re.findall(r"[^\W\d_]+", g)[:4] if len(w) > 2]
    hb = head.lower().translate(ACCENTS)
    decided = list(head)
    best = None
    for w in words:
        wb = w.lower().translate(ACCENTS)
        if len(hb) != len(head) or not wb:
            continue
        cost, pairs = align(hb, wb)
        if cost <= 0.4 * max(len(hb), len(wb)) and (best is None or cost < best[0]):
            best = (cost, pairs, wb)
    if best is None:
        return head
    _, pairs, wb = best
    for i, c in enumerate(head):
        if c == "f" and i in pairs and wb[pairs[i]] in letters:
            decided[i] = "ʃ"
    return "".join(decided)


def write(path, rows):
    rows = sorted(set(rows), key=lambda r: (r[0].lower(), r[0], r[1]))
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    return rows


# ---------------------------------------------------------------- the scan: ʃ descends, f does not
SCAN_CAND = set("fsSjJʃ")            # what the OCR makes of ʃ
SCAN_DESC = set("pqgyç")             # letters that descend anyway
SCAN_POS = re.compile(r"(?:s\.|v\.|agg\.|avv\.|prep\.|cong\.|inter\.|escl\.|pron\.|num\.|art\.|loc\.|part\.)")


def descenders(pg, wc, cand=SCAN_CAND, dpi=300):
    """wc: the rawdict chars of one bold roman word on page pg. Returns the indexes of the letters in
    cand under which the page image has ink below the baseline (each run of such ink goes to the
    nearest letter that can descend at all)."""
    import pymupdf                        # PyMuPDF, only needed here
    sc = dpi / 72
    base = wc[0]["origin"][1]
    x0, x1 = wc[0]["bbox"][0], wc[-1]["bbox"][2]
    if x1 - x0 < 2:
        return set()
    pix = pg.get_pixmap(dpi=dpi, clip=pymupdf.Rect(x0, base + 1.0, x1, base + 3.0), colorspace=pymupdf.csGRAY)
    cols = [sum(1 for y in range(pix.height) if pix.samples[y * pix.stride + x] < 110) for x in range(pix.width)]
    runs, start = [], None
    for x, v in enumerate(cols + [0]):
        if v and start is None:
            start = x
        elif not v and start is not None:
            if x - start >= 2 and sum(cols[start:x]) >= 4:
                runs.append(x0 + (start + x) / 2 / sc)
            start = None
    able = [i for i, c in enumerate(wc) if c["c"] in cand | SCAN_DESC]
    width = (x1 - x0) / len(wc)
    found = set()
    for cx in runs:
        if not able:
            break
        i = min(able, key=lambda k: abs((wc[k]["bbox"][0] + wc[k]["bbox"][2]) / 2 - cx))
        if abs((wc[i]["bbox"][0] + wc[i]["bbox"][2]) / 2 - cx) <= 1.5 * width and wc[i]["c"] in cand:
            found.add(i)
    return found


def scan_headwords(pdf_path, pages=None, dpi=300):
    """Read the PDF's own OCR layer and page images. For every line that opens with a word followed
    by a part-of-speech label (a headword: bold roman, where f has no descender), look for ink below
    the baseline under its f/s/S/j/J (descenders()). Returns {ocr word: word with ʃ there}; j and J,
    never Rovigno letters, always count as ʃ."""
    import pymupdf
    doc = pymupdf.open(pdf_path)
    out = {}
    for pno in (pages or range(len(doc))):
        pg = doc[pno]
        for b in pg.get_text("rawdict")["blocks"]:
            for ln in b.get("lines", []):
                chars = [c for s in ln["spans"] for c in s["chars"]]
                text = "".join(c["c"] for c in chars)
                m = re.match(r"(\S+) ", text)
                if not m or not SCAN_POS.match(text[m.end():]):
                    continue
                w = m.group(1)
                wc = chars[:len(w)]
                if len(wc) != len(w) or not any(c["c"] in SCAN_CAND for c in wc):
                    continue
                found = descenders(pg, wc, dpi=dpi)
                out.setdefault(w, "".join("ʃ" if (i in found or c in "jJ") else c for i, c in enumerate(w)))
    return out


def base_letters(s):
    """Same length as s: each character reduced to a bare lower-case letter (ʃ, j -> f)."""
    out = []
    for ch in s:
        b = unicodedata.normalize("NFD", ch)[0].lower()
        out.append("f" if b in "ʃj" else b)
    return "".join(out)


def match_key(s):
    """base_letters with s folded into f too: the letters the two OCRs confuse with ʃ."""
    return base_letters(s).replace("s", "f")


class ScanIndex:
    """Look up an OCR headword of the text in the scan's decisions, lining the two OCRs up."""

    def __init__(self, decisions):
        self.by2 = {}
        for w, d in decisions.items():
            self.by2.setdefault(match_key(w)[:2], []).append((match_key(w), w, d))

    def apply(self, head):
        """-> head with ʃ where the scan saw one, or None when the scan has no such word.
        Where one OCR has S and the other f or j at the same place, the print has ʃ (neither OCR
        confuses S with f otherwise)."""
        hb = match_key(head)
        best, score = None, 0.0
        for wb, w, d in self.by2.get(hb[:2], []):
            r = difflib.SequenceMatcher(None, hb, wb, autojunk=False).ratio()
            if r > score:
                best, score = (wb, w, d), r
        if not best or score < 0.8:
            return None
        wb, w, d = best
        out = list(head)
        sm = difflib.SequenceMatcher(None, hb, wb, autojunk=False)
        for tag, a0, a1, b0, b1 in sm.get_opcodes():
            if tag != "equal" and not (tag == "replace" and a1 - a0 == b1 - b0):
                continue
            for k in range(a1 - a0):
                h, o, dd = head[a0 + k], w[b0 + k], d[b0 + k]
                if h in SCAN_CAND and (dd == "ʃ" or (h == "S") != (o == "S") and {h, o} & set("fjJ")):
                    out[a0 + k] = "ʃ"
        return "".join(out)
