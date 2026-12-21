#!/usr/bin/env python3
"""LEI (Lessico Etimologico Italiano), born-digital volume PDFs → one table per lect.

Reads the volume PDFs in `raw/lei/` (as served by https://stampa.lei-digitale.it/pdf/,
untouched) through `pdftotext -bbox`: each page has two columns with the line count
(5, 10, …) between them; the running head (first line) and the footnotes (after the
"———" rule) are left out, and each column is read top to bottom.

An article is a Latin etymon, then paragraphs of attestations, each a dialect label,
perhaps a locality in brackets, the form, its part of speech, a gloss ‘…’ and sources:

    emil.occ. (parm.) dio Pariset, ALaz.sett. (Porto Santo Stefano) ddio (Fanciulli,ID 42).
    Novar. (Oleggio) d í n ć u escl. ‘perdinci’ Fortina, vogher. d í ŋ ć u Maragliano.

A paragraph gives the meaning once, after its first form; a form without a gloss of its
own shares it; ‘id.’ is the gloss before; `~` is the form before. Phonetic forms, set
letter-spaced (`d í n ć u`), are joined up; a form with a character the PDF's phonetic
font does not map to a letter (`¹`, `½`) is left out, as are forms of more than three
words (phrases and proverbs) and labels of no daughter lect (Tuscan, Umbrian, southern
Italian …). `LABELS` maps LEI's labels to lects; a locality label in brackets
(`emil.occ. (parm.)`) refines the label before it. Labels ending in "a." (`ven.a.`,
`fior.a.`) are old.

Writes `../{lect}/lei-2026.doubtful.tsv` and `../{lect}/lei-2026-old.doubtful.tsv` (gloss in
Italian, part of speech from LEI's `m.`, `f.`, `agg.`, `v.tr.` …), from every volume in `raw/lei/`.
Doubtful: on volume XX a sample of 40 rows had 22 right. LEI's paragraphs run many
localities and senses together, its phrases are cut short at a capitalised word ("a quel
Dio"), and its phonetic font often maps to no letter. Volume XX (288 pages) gives about
700 rows, half of them standard Italian; only that volume is in `raw/lei/`.

    python3 data/sources/glossaries/cross-lect/parse_lei.py
"""

from __future__ import annotations

import csv
import html
import re
import statistics
import subprocess
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "lei"
OUT = HERE.parent
NAME = "lei-2026"

LECT_LABELS = {
    "it": "it",
    "lmo": "lomb lomb.alp lomb.alp.occ lomb.alp.or lomb.occ lomb.or lomb.or.-alp mil com valtell berg bresc tic "
           "tic.alp tic.alp.occ tic.alp.centr tic.merid tic.prealp cremon crem lodig pav novar valses breg "
           "posch borm valvest valcam",
    "pms": "piem tor astig cun monf canav bielm vercell langhe",
    "lij": "lig lig.gen lig.occ lig.or lig.alp lig.centr gen savon",
    "eml": "emil emil.occ emil.or bol parm piac moden regg ferr",
    "rgn": "romagn faent ravenn rimin imol forl",
    "vec": "ven ven.merid ven.centr.-sett ven.centro-sett ven.lagun venez trevis vic pad ver bellun poles "
           "ven.adriat.or triest ven.or trent trent.or trent.occ rover feltr",
    "ist": "istr rovign dign",
    "lld": "lad lad.ates lad.cador gard bad fass livinall amp comel moen",
    "fur": "friul friul.occ friul.centr friul.or carn",
    "co": "corso cors corso cismont corso oltramont gallur sass",
    "sc": "sard logud campid nuor",
    "scn": "sic sic.or sic.occ sic.centr palerm catan messin",
    "dlm": "vegl dalm",
}
LABELS = {label: lect for lect, labels in LECT_LABELS.items() for label in labels.split()}
SKIP = set("""tosc fior sen pis lucch lucch.-vers aret pist prat cort umbro umbro.sett umbro merid.-or march march.sett
march.centr march.merid laz roman abr abr.or abr.occ molis camp nap pugl dauno-appenn bar salent salent.sett
salent.centr salent.merid luc cal cal.sett cal.centr cal.merid alaz alaz.sett alaz.merid trasimeno teram
lad.anaun lad.fiamm lad.ven anaun vogher oltrep mant it.reg gallo-it it.sett it.merid it.centr""".split())
POS = {"m.": "noun", "f.": "noun", "agg.": "adj", "v.tr.": "verb", "v.intr.": "verb", "v.rifl.": "verb",
       "v.assol.": "verb", "v.pron.": "verb", "avv.": "adv", "escl.": "intj", "inter.": "intj", "prep.": "prep",
       "cong.": "conj", "pron.": "pron", "m.pl.": "noun", "f.pl.": "noun", "agg.sost.": "adj", "num.": "num"}
LABEL = re.compile(r"(?<![\w.~’'])([A-Za-zÀ-ÿ][a-zà-ÿ]*\.(?:[a-zà-ÿ]+\.|-[a-zà-ÿ]+\.|centr\.-sett\.)*)")
QUOTE = re.compile(r"‘([^’]{1,200})’")


def columns(pdf: Path) -> list[str]:
    """The text lines of every column of the volume, in reading order."""
    data = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, check=True).stdout.decode("utf-8")
    lines: list[str] = []
    for page in re.findall(r"<page [^>]*>(.*?)</page>", data, flags=re.S):
        words = [(float(a), float(b), float(c), html.unescape(t)) for a, b, c, _, t in
                 re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', page)]
        if not words:
            continue
        top = min(w[1] for w in words)
        words = [w for w in words if w[1] > top + 6]                     # the running head
        if not words:
            continue
        left, right = min(w[0] for w in words), max(w[2] for w in words)
        middle = (left + right) / 2
        counts = [w for w in words if re.fullmatch(r"\d{1,2}", w[3]) and int(w[3]) % 5 == 0
                  and abs((w[0] + w[2]) / 2 - middle) < 40]
        if len(counts) >= 2:
            low = min(w[0] for w in counts) - 0.5
            high = max(w[2] for w in counts) + 0.5
        else:
            low = high = middle
        count_ids = {id(w) for w in counts}
        for side in (lambda w: w[2] <= high and w[0] < low + 1, lambda w: w[0] >= low and w[2] > high):
            column = [w for w in words if side(w) and id(w) not in count_ids]
            rule = [w[1] for w in column if re.fullmatch(r"[—–-]{3,}", w[3])]
            if rule:
                column = [w for w in column if w[1] < min(rule) - 1]
            rows: list[list] = []
            for w in sorted(column, key=lambda w: (w[1], w[0])):
                if rows and abs(rows[-1][0] - w[1]) < 3:
                    rows[-1][1].append(w)
                else:
                    rows.append([w[1], [w]])
            for _, row in rows:
                lines.append(" ".join(w[3] for w in sorted(row, key=lambda w: w[0])))
        lines.append("")
    return lines


def unspace(text: str) -> str:
    """Joins letter-spaced phonetic forms: `d í n ć u` → `dínću`."""
    return re.sub(r"(?<!\S)((?:[^\s(),;‘’]\s){2,}[^\s(),;‘’])(?=[\s,;.)]|$)", lambda m: m.group(1).replace(" ", ""), text)


def paragraphs(lines: list[str]):
    """Joins column lines into paragraphs: one starts where a line opens with a capitalised
    label or a section number after a line that ended a sentence."""
    current = ""
    for line in lines:
        line = line.strip()
        if not line:
            continue
        starts = re.match(r"(?:[IVX]+\.)?\d?(?:\.[a-z])?\.?\s*[A-ZÀ-Ý][a-zà-ÿ]*\.", line) or re.match(r"[IVX]+\.\d", line) \
            or re.match(r"\d\.[a-z]?\.?\s", line)
        if current and starts and current.rstrip().endswith((".", ":", ")")):
            yield current
            current = ""
        if current.endswith("-") and line[:1].islower():
            current = current[:-1] + line
        else:
            current = (current + " " + line).strip()
    if current:
        yield current


def lect_of(label: str) -> tuple[str | None, bool]:
    key = label.lower().rstrip(".")
    old = key.endswith(".a") or key == "a"
    if old:
        key = key[:-2]
    if key in SKIP or any(key.startswith(s + ".") for s in SKIP if "." not in s and s not in LABELS):
        return None, old
    for candidate in (key, key.split(".")[0]):
        if candidate in LABELS:
            return LABELS[candidate], old
    return None, old


FORM_WORD = re.compile(r"^[~a-zà-ÿʼ’'ŋʃʒθðɛɔəɐɲʎχçćčšžźśñõãẽĩũȩęǫ̀-̈]+$", re.I)


def attestations(paragraph: str):
    """Yields (lect, old, form, gloss, pos) for one paragraph."""
    text = unspace(paragraph)
    text = re.sub(r"^(?:[IVX]+\.)?\d?(?:\.[a-z])?\.?\s+", "", text)
    first_gloss, last_gloss, last_form = "", "", ""
    pieces = list(LABEL.finditer(text))
    for n, match in enumerate(pieces):
        lect, old = lect_of(match.group(1))
        chunk = text[match.end():pieces[n + 1].start() if n + 1 < len(pieces) else len(text)]
        local = re.match(r"\s*\(([^()]*)\)", chunk)
        if local:
            inner = local.group(1).strip()
            if re.fullmatch(r"[a-zà-ÿ.\-]+\.", inner):           # "(parm.)": a narrower label
                sub, sub_old = lect_of(inner)
                if sub or inner.lower().rstrip(".") in SKIP:
                    lect = sub
            chunk = chunk[local.end():]
        if lect is None and match.group(1).lower().rstrip(".") not in LABELS:
            continue
        gloss_match = QUOTE.search(chunk)
        head = chunk[:gloss_match.start()] if gloss_match else chunk
        head = re.split(r"\(|,|;|\s[A-ZÀ-Ý]", head)[0]
        pos = ""
        words = []
        for word in head.split():
            if word in POS or re.fullmatch(r"(?:v|agg|loc|sost|inf|part|pl|sing|escl|inter|avv)\.[a-z.]*", word):
                pos = pos or POS.get(word, "")
                break
            words.append(word)
        form = " ".join(words).strip(" .:")
        if form in ("~", "") and last_form and form == "~":
            form = last_form
        form = form.replace("~", last_form) if "~" in form and last_form else form
        gloss = ""
        if gloss_match and gloss_match.start() < 80:
            gloss = gloss_match.group(1).strip()
            if gloss.lower().rstrip(".") == "id":
                gloss = last_gloss
            if not first_gloss:
                first_gloss = gloss
            last_gloss = gloss
        gloss = gloss or first_gloss
        if not form:
            continue
        last_form = form
        if lect is None or not gloss or len(form.split()) > 3:
            continue
        if not all(FORM_WORD.match(w) for w in form.split()):
            continue
        yield lect, old, unicodedata.normalize("NFC", form), unicodedata.normalize("NFC", " ".join(gloss.split())), pos


def main() -> None:
    tables: dict[tuple[str, bool], set] = defaultdict(set)
    count = Counter()
    for pdf in sorted(RAW.glob("*.pdf")):
        count["volumes"] += 1
        for paragraph in paragraphs(columns(pdf)):
            count["paragraphs"] += 1
            for lect, old, form, gloss, pos in attestations(paragraph):
                tables[(lect, old)].add((form, gloss, "it", pos))
    for (lect, old), rows in sorted(tables.items()):
        name = f"{NAME}-old.doubtful.tsv" if old else f"{NAME}.doubtful.tsv"
        folder = OUT / lect
        folder.mkdir(exist_ok=True)
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            writer.writerows(sorted(rows, key=lambda row: (row[0].lower(), row[1])))
        print(f"{lect}/{name}", len(rows), "rows,", len({row[0] for row in rows}), "headwords")
    print(count["volumes"], "volumes,", count["paragraphs"], "paragraphs")


if __name__ == "__main__":
    main()
