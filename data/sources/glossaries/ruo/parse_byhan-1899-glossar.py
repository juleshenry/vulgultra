#!/usr/bin/env python3
"""A. Byhan, "Istrorumänisches Glossar", *6. Jahresbericht des Instituts für rumänische Sprache zu
Leipzig* (1899), pp. 174–396 (Istro-Romanian -> German), from our OCR of the scan:

    raw/byhan_1899_glossar/byhan_1899_istrorumaenisches_glossar.pdf   the Google Books scan,
        https://www.istro-romanian.com/literature/documents/1897_byhan_glossar.pdf
    raw/byhan_1899_glossar/byhan_1899_tesseract.txt                   ocr_byhan-1899.py (deu+hrv)

An entry is a paragraph:  headword[, -endings] German meaning (italic) Siglum page[; variant Siglum
page]: example: etymology.   e.g.  "baling, -ne Kugel, Ball Grt. 631: venez. balin ..."
                                     "bandićra, -re Maj., bandera Iv. 6 Fahne, Flagge. ..."
The meaning is the words straight after the headword and its endings, up to the first siglum
(Grt., Maj., Wgd., N., Iv., ...); when the siglum comes first, the first later run of words that
holds a capitalised (German) noun. "X s. Y." pointers take Y's meaning.

The German meanings read well. The headwords do not: the OCR has no glyphs for Byhan's accents
and his e with a hook (ẹ) and gives é as ć, ó as ö, á and ă both as ä, final ẹ as g or &
("bakćte" for bakétẹ, "baling" for balínẹ). The only repairs made here are ć -> é, ö -> ó, ü -> ú
and & -> ă inside headwords, and a final g after a consonant -> ę (balínę read "baling"); a headword with a digit or other junk in it is left out; the rest stays
as the OCR has it. Hence the .doubtful.tsv name. A meaning is kept only if it reads as German
(capitalised nouns, German endings, a list of short German words); Istro-Romanian variants before
it ("izbu Ofen") are dropped and a comment after it ("... hat nichts mit ...") is cut.

    python3 parse_byhan-1899-glossar.py
"""
import csv
import os
import re
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw", "byhan_1899_glossar", "byhan_1899_tesseract.txt")
OUT = os.path.join(HERE, "byhan-1899-glossar.doubtful.tsv")

# Byhan's sources and their OCR misspellings (from counting "Xxx." tokens in the OCR)
SIGLA = {"Grt", "Maj", "Wgd", "N", "Iv", "Nem", "Žej", "Zej", "S", "Asc", "Ase", "J", "El", "Sl", "SI", "Kur",
         "G", "WdR", "WaR", "WadR", "Arch", "Budm", "Hs", "Ir", "Cod", "Wed", "Wqgd", "Wgad", "Iren", "Schuch", "R",
         "U", "Ort", "Susn", "Etym", "T", "Bd", "B", "Grad", "W", "H", "A", "Wb", "Vor", "Mikl", "Cihac", "Gart",
         "II", "I", "IL", "III", "IV", "V", "VI", "Fr", "Wd", "Wg", "Gr", "Mi", "Ms"}
# etymology starts: the meaning is never found after these
ETYM = re.compile(r"(?:^|[\s.;,(])(?:Dr|Ar|ar|Mgl|mgl|kr|Kr|slov|Slov|ven|venez|it|ital|Ital|lat|Lat|alb|Alb|türk|tiirk|"
                  r"bulg|serb|vgl|Vgl|cfr|Cfr|istr|Istr|friaul|nsl|asl|magy|ngr|Etym)\.(?=\s)")
GERMAN_PREP = {"in", "bei", "aus", "von", "im", "zu", "und", "=", "s."}


HEADLINE = re.compile(r"[_\s]*[a-zäöüăâîčšžćéíóúàèì][\w&ăâîčšžćéíóúäöü'-]*(?:,\s*-|,\s|\s+s\.\s|\s+[A-ZÄÖÜŽ]|\s+-|:)")


def paragraphs():
    """Entries: a line that starts like "headword, -" / "headword Gloss" / "headword s. " begins a new
    entry when the line before ended with "." or a blank line or page break came between them."""
    with open(SRC, encoding="utf-8") as f:
        text = unicodedata.normalize("NFC", f.read())
    out, cur, gap, prev = [], "", True, ""
    for line in text.split("\n"):
        s = line.strip()
        if s.startswith("=== page") or not s:
            gap = True
            continue
        if re.fullmatch(r"[—\-–_\s]*\d*[—\-–_\s]*|\[?[A-ZĆČŠŽ]{1,2}\.?\]?|[^\w]{0,3}\w?[^\w]{0,3}", s):
            continue
        if HEADLINE.match(s) and (gap or re.search(r"\.\s*$", prev)):
            if cur:
                out.append(cur)
            cur = s
        elif cur:
            cur = cur[:-1] + s if re.search(r"[a-zäöüăâîșțčšžćé]-$", cur) else cur + " " + s
        gap, prev = False, s
    if cur:
        out.append(cur)
    return out


def is_siglum(tok):
    core = tok.strip(",;:()")
    if re.fullmatch(r"[\d,]+[a-z]?|[IVXL]+", core):
        return True
    return core.endswith(".") and core[:-1].split("-")[0] in SIGLA or core.rstrip(".") in SIGLA and len(core) <= 3


def fix_head(hw):
    hw = hw.strip(" ,;:._")
    hw = hw.replace("ć", "é").replace("ö", "ó").replace("ü", "ú").replace("&", "ă")
    # Byhan's final ę (balínę, bakétę) comes out as g after a consonant: "baling", "barétg"
    hw = re.sub(r"(?<=[^\Waeiouyäéíóúáàèìòù])g$", "ę", hw)
    return hw


GRAMMAR = {"imper", "pl", "sg", "f", "m", "n", "adj", "adv", "part", "perf", "praes", "präs", "inf", "conj", "ipf",
           "fut", "pr", "pers", "subst", "gen", "dat", "acc", "akk", "voc", "refl", "intr", "tr", "fem", "masc", "neutr"}
STOP = {"dass", "dasselbe", "desgl", "ebenso", "vgl", "s"}


def meaning(head):
    """Runs of plain words between sigla, page numbers and endings; a full stop before a capital ends it all."""
    toks = head.split()
    runs, cur = [], []
    for i, t in enumerate(toks):
        core = t.strip(",;:.()")
        if is_siglum(t) or t.startswith("-") or core.lower() in GRAMMAR and t.rstrip(",;").endswith("."):
            if cur:
                runs.append(cur)
            cur = []
            continue
        cur.append(t)
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if t.endswith(".") and len(core) > 2 and re.match(r"[A-ZÄÖÜ]", nxt) and not is_siglum(nxt):
            break                                    # "Fahne, Flagge. Ersteres ..."
        if t.endswith(";") or t.endswith("."):
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return [r for r in runs if r]


def clean(words):
    words = list(words)
    if "neben" in words:                             # "ingardese neben ingrădi einzäunen"
        k = len(words) - 1 - words[::-1].index("neben")
        words = words[k + 2:]
    while words and words[-1].strip(",;.") in GERMAN_PREP:
        words.pop()
    while words and words[0].strip(",;.") in GERMAN_PREP | {"und", "oder", "aber"}:
        words.pop(0)
    g = " ".join(words).strip(" ,;.:")
    if g.lower().strip(".") in STOP:
        return ""
    return g


SHORT = set("""kurz gut alt neu hoch tief warm kalt schön groß klein viel sehr gern oft hier dort wo wie was wer nicht nur
noch schon dann wann heute gestern morgen mit ohne für gegen durch um voll leer blind taub stumm krank gesund rot blau grün
gelb weiß schwarz grau braun satt naß nass dick dünn lang breit faul frisch jung arm reich stark schwach süß sauer bitter
scharf weich hart glatt nackt klar falsch wahr recht links rechts oben unten vorn hinten innen außen bald jetzt immer nie
wieder zurück fort weg ja nein so auch ich du er sie es wir ihr mein dein sein unser ein eine zwei drei vier fünf sechs
sieben acht neun zehn elf zwölf zwanzig dreißig vierzig fünfzig sechzig siebzig achtzig neunzig hundert tausend ganz halb
zahm wild still froh wach matt fest los dumm klug fett mager tot nah weit fern spät früh selten sehr""".split())
NOT_GERMAN = SIGLA | {"Mgl", "Dr", "Ar", "Kr", "Il", "Ist", "Istr", "Ital", "Slov", "Alb", "Etym", "Vgl", "Sp"}
COMMENT = re.compile(r"\s(?:\(|hat\s|ist\s|sind\s|scheint|bedeutet|kommt|wird\s|kann\s|gehört|steht|vielleicht)")


def is_german(w):
    w = w.strip(",;.:!?()")
    if not w or re.search(r"[čšžćđ\d&]", w) or w in NOT_GERMAN:
        return False
    if w[0].islower() and re.search(r"(?:ä|esc|esk|sc|sk)$", w):   # Istro-Romanian ă / -esc read as ä
        return False
    return bool(re.fullmatch(r"[A-ZÄÖÜ][a-zäöüß]{2,}(?:-\w+)?", w) or w in SHORT or re.search(r"[äöüß]", w)
                or len(w) >= 4 and re.search(r"(?:en|ern|eln|ig|lich|isch|bar|los|haft|sam|sch|ch|cht|tz|ck|ei|ung)$", w)
                and re.fullmatch(r"[a-zäöüß]+", w))


def german(g):
    """German, not Istro-Romanian or Italian: the gloss from its first German word on (or "")."""
    g = COMMENT.split(" " + g, 1)[0].strip()
    g = re.sub(r"\s*\bW\w{0,3}d\.?-?\s?Hs\.?", "", g)        # Weigand's manuscript siglum "Wgd.-Hs."
    words = g.split()
    k = next((i for i, w in enumerate(words) if is_german(w)), None)
    if k is None:
        return ""
    words = words[k:]
    good = sum(is_german(w) for w in words)
    if good * 2 < len(words):
        return ""
    return " ".join(words).strip(" ,;.:!")


def main():
    entries, pointers = {}, []
    n = 0
    for p in paragraphs():
        p = re.sub(r"^[\W_]+", "", p)
        m = re.match(r"([a-zäöüăâîčšžćéíóúàèìĺ][\w&ăâîčšžćéíóúäöü'-]*)(.*)", p)
        if not m:
            continue
        hw, rest = fix_head(m.group(1)), m.group(2)
        if len(hw) < 2 or re.search(r"[\d&!?]|[A-Z]", hw):  # OCR junk in the headword: leave the entry out
            continue
        ptr = re.match(r"\s*(?:,[^.:;]*?)?\s+s\.\s+([^\s.,;]+)\s*\.?\s*$", rest)
        if ptr:
            pointers.append((hw, fix_head(ptr.group(1))))
            continue
        # endings right after the headword: ", -re", ", -bit, -bésk", "-u"
        rest = re.sub(r"^\s*(?:,?\s*-[^\s:,]+)+,?", "", rest)
        listing = rest.lstrip().startswith(":")      # "mile, -le: mil, -le Meile Maj.: ..."
        head = rest.lstrip()[1:] if listing else rest
        k = ETYM.search(head)
        if k:
            head = head[:k.start() + 1]
        head = head.split(":")[0]
        runs = meaning(head)
        if not runs:
            continue
        gloss = ""
        words = head.split()
        if not listing and words and not is_siglum(words[0]):
            gloss = german(clean(runs[0]))
        if not gloss:
            # the meaning closes the list of attestations: the first run of German words in it
            gloss = next((g for g in (german(clean(r)) for r in runs) if g), "")
        if not gloss or not re.search(r"[a-zäöüß]{2}", gloss) or len(gloss) > 80:
            continue
        n += 1
        entries.setdefault(hw, []).append(gloss)
    rows = set()
    for hw, gs in entries.items():
        for g in gs:
            rows.add((hw, g, "de", ""))
    for hw, target in pointers:
        for g in entries.get(target, []):
            rows.add((hw, g, "de", ""))
    rows = sorted(rows, key=lambda r: (r[0].lower(), r[0], r[1]))
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(["headword", "gloss", "gloss_lang", "pos"])
        w.writerows(rows)
    print(f"{n} entries, {len(pointers)} pointers; {len(rows)} rows, {len({r[0] for r in rows})} headwords -> "
          f"{os.path.basename(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
