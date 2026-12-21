#!/usr/bin/env python3
"""Pirsoul, Dictionnaire wallon-français (dialecte de Namur), 2nd ed. 1934 -> table.

Input: raw/pirsoul-1934_djvu.txt, archive.org's Tesseract OCR of
https://archive.org/details/dictionnaire-wallon-francais-dialecte-na2 .

An article reads `Headword[, variant], pos., French gloss : examples.` with the
headword capitalised at the start of a line. A line opens an article when it
starts with a word, a comma and a part-of-speech abbreviation (OCR variants such
as `n, f.` or `n m.` are accepted); a lower-case start counts only after a blank
line. The gloss is the text after the part of speech, cut at the first `:`,
`;`, ` — `, `(voy.`, or a full stop that ends a sentence, i.e. the first sense
only. Hyphenated line breaks are joined. The headword loses Pirsoul's leading
`*`, a reflexive `(s')`, and its capital; variants separated by commas are
split, one row each. Page running heads (`A — Amaker`) are dropped.

Two tables. pirsoul-1934-namur.tsv holds the rows whose headword a second witness has (a
word of raw/pirsoul-1902_djvu.txt, archive.org's OCR of the 1902 first edition
`dictionnaire-wallon-francais-dialecte-na`, or a headword of dtw-2026.tsv or
haust-1933-liege.tsv) and whose gloss is all French word forms (fr_50k + Wiktionary's French
forms). The rest, where the OCR's misreadings gather (`ataurdjf`, `RBerdèleû`, `£., gourdin`),
is pirsoul-1934-namur.doubtful.tsv.

    python3 parse_pirsoul-1934-namur.py
"""
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "raw" / "pirsoul-1934_djvu.txt"
OUT = HERE / "pirsoul-1934-namur.tsv"
OUT_DOUBT = HERE / "pirsoul-1934-namur.doubtful.tsv"
# witnesses: the 1902 first edition's OCR (an independent reading of the same words) and the
# headwords of the other Walloon tables
WITNESS_TEXT = HERE / "raw" / "pirsoul-1902_djvu.txt"
WITNESS_TABLES = [HERE / "dtw-2026.tsv", HERE / "haust-1933-liege.tsv"]
FRENCH = {line.split()[0] for line in (HERE.parents[1] / "frequency" / "fr_50k.txt").open(encoding="utf-8") if line.strip()}
for _line in (HERE.parents[1] / "kaikki_full" / "fr_forms.tsv").open(encoding="utf-8"):
    FRENCH.update(w.lower() for w in _line.rstrip("\n").split("\t") if w and " " not in w)

POS = [
    (r"n ?[.,:]? ?[.]?[mf][.,|}]+(?: et [mf][.,])?(?: pl[.,])?", "noun"),
    (r"n[.,]? pr(?:op)?[.,]", "noun"),
    (r"s[.,] ?[mf][.,]", "noun"),
    (r"n[.,]", "noun"),
    (r"[vV][.,)]+(?: ?(?:tr|intr|réfl|pr|n|a)[.,])?", "verb"),
    (r"ad[ji][.,]+(?: et n[.,](?: ?[mf][.,])?)?", "adj"),
    (r"loc[.,]? ?adv[.,]", "adv"),
    (r"adv[.,]", "adv"),
    (r"loc[.,](?: ?(?:prép|conj|adj|verb|interj)[.,])?", ""),
    (r"pr[ée]p[.,]", "prep"),
    (r"conj[.,]", "conj"),
    (r"(?:interj|inter|exclam|excl)[.,]", "intj"),
    (r"[mf][.,]", "noun"),
    (r"pron[.,](?: ?(?:pers|dém|poss|rel|ind|inter)[.,])?", "pron"),
    (r"pr[.,] ?(?:pers|dém|poss|rel|ind|inter)[.,]", "pron"),
    (r"art[.,]", "det"),
    (r"num[.,]", "num"),
    (r"onom[.,]", "intj"),
]
POS_RE = "|".join(f"(?:{p})" for p, _ in POS)
POS_AT = re.compile(rf"(?:,\s*|\s+)(?P<pos>{POS_RE})(?=[\s,]|$)")
LEAD = re.compile(r"^[\s,.'‘\"«*•]*(?:[+tf†] (?=[A-ZÀ-Ý]))?")


def split_start(line: str):
    """Return (head, pos, rest) if the line opens an article, else None."""
    body = line[LEAD.match(line).end():]
    for m in POS_AT.finditer(body):
        head = body[: m.start()].strip()
        if not head or len(head) > 60 or re.search(r"[\d:;!?«»]", head):
            return None
        parts = [p.strip() for p in head.split(",")]
        if len(parts) > 4 or any(not p or len(p.split()) > 3 for p in parts):
            return None
        return head, m.group("pos"), body[m.end():].lstrip(" ,")
    return None


RUNHEAD = re.compile(r"^\W{0,3}\w?\s*[A-ZÀ-Ý]\w* ?[—-] ?\w[\w'’-]*\W{0,4}\d*\s*$")


def pos_tag(abbr: str) -> str:
    for pattern, tag in POS:
        if re.fullmatch(pattern, abbr.strip(), re.I):
            return tag
    return ""


ABBR = {"t", "v", "voy", "cf", "etc", "ete", "qqn", "qqch", "qq", "p", "ex", "fig", "fam", "pl", "s", "m", "f",
        "n", "adj", "adv", "st", "mme", "dim", "syn", "lat", "fr", "all", "angl", "flam", "néerl", "esp"}


def first_sense(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    cut = len(text)
    for pattern in (r":", r";", r" — ", r" - ", r"\(voy", r"\(G\)", r"\(L\)"):
        m = re.search(pattern, text)
        if m and m.start() < cut:
            cut = m.start()
    for m in re.finditer(r"\.(?=\s|$)", text[:cut]):
        word = re.search(r"([\wÀ-ÿ]*)$", text[: m.start()]).group(1).lower()
        if word not in ABBR:
            cut = m.start()
            break
    gloss = text[:cut].strip(" ,.;|")
    gloss = re.sub(r"\s*\((?:vieux|G|L|N|S|E|O)\)\s*$", "", gloss)
    if re.search(r"[|`©<>\[\]{}=_\\@#%&*+]|\d", gloss):
        return ""
    return gloss


def articles(lines):
    current, prev_blank = None, True
    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            prev_blank = True
            continue
        if RUNHEAD.match(line):
            continue
        m = split_start(line)
        if m and (line.lstrip(" ,.*'«\"")[:1].isupper() or prev_blank):
            if current:
                yield current
            current = list(m)
            prev_blank = False
            continue
        if current is not None:
            current[2] = (current[2][:-1] if current[2].endswith("-") else current[2] + " ") + line.strip()
        prev_blank = False
    if current:
        yield current


def clean_head(head: str) -> list[str]:
    out = []
    for part in re.split(r",| et | ou ", head):
        part = re.sub(r"\([^)]*\)", "", part).strip(" *.'\"«»")
        part = unicodedata.normalize("NFC", part)
        # Tesseract reads Pirsoul's circumflexes as diaereses (pârin -> pärin) and
        # the suffix -adje as -adije; the book uses neither ä, ö, ü nor -adije.
        part = part.translate(str.maketrans("äöü", "âôû")).replace("adije", "adje")
        if not part or not re.search(r"[a-zà-ÿ]", part.lower()):
            continue
        if part[:1].isupper() and not part[1:2].isupper():
            part = part[0].lower() + part[1:]
        out.append(part)
    return out


def key(word: str) -> str:
    return unicodedata.normalize("NFC", word.lower().replace("’", "'"))


def witnesses() -> set[str]:
    seen = set()
    if WITNESS_TEXT.exists():
        text = key(WITNESS_TEXT.read_text(encoding="utf-8"))
        text = text.translate(str.maketrans("äöü", "âôû"))
        seen.update(re.findall(r"[a-zàâçèéêëîïôûœ'-]+", text))
    for path in WITNESS_TABLES:
        if path.exists():
            seen.update(key(line.split("\t", 1)[0]) for line in path.open(encoding="utf-8"))
    return seen


def confirmed(head: str, gloss: str, seen: set[str]) -> bool:
    words = re.findall(r"[a-zàâäçèéêëîïôöûüœ]+", gloss.lower().replace("'", " ").replace("’", " "))
    return key(head) in seen and not re.search(r"[A-Z]", head) and all(w in FRENCH or len(w) <= 2 for w in words)


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("a, n. m. ail"))
    end = next(i for i, l in enumerate(lines) if "Les Prénoms Namurois" in l)
    rows, seen = [], set()
    for head, abbr, rest in articles(lines[start:end]):
        gloss = unicodedata.normalize("NFC", first_sense(rest))
        if len(gloss) < 2 or not re.search(r"[a-zà-ÿ]{2}", gloss):
            continue
        tag = pos_tag(abbr)
        for h in clean_head(head):
            key = (h, gloss)
            if key in seen:
                continue
            seen.add(key)
            rows.append((h, gloss, "fr", tag))
    seen_words = witnesses()
    good = [r for r in rows if confirmed(r[0], r[1], seen_words)]
    doubt = [r for r in rows if not confirmed(r[0], r[1], seen_words)]
    for path, part in ((OUT, good), (OUT_DOUBT, doubt)):
        with path.open("w", encoding="utf-8") as fh:
            fh.write("headword\tgloss\tgloss_lang\tpos\n")
            for r in part:
                fh.write("\t".join(x.replace("\t", " ") for x in r) + "\n")
        print(f"{path.name}: {len(part)} rows, {len({r[0] for r in part})} headwords")


if __name__ == "__main__":
    main()
