#!/usr/bin/env python3
"""Meyer-Lübke, REW 3rd ed. 1935, from the archive.org OCR → one table per lect.

Reads `data/sources/etym/raw/romanischesetymo03meyeuoft_djvu.txt` (archive.org's OCR of
W. Meyer-Lübke, *Romanisches etymologisches Wörterbuch*, 3rd ed., Heidelberg: Winter, 1935;
a `[[file]]` of sources.toml) and `rewonline-languages.tsv` (REW's language abbreviations
and the lect of each, written by `parse_rewonline.py` from the REWOnline entries).

An entry is a numbered head, the etymon and its meaning, then the reflexes:

    8540. taléntum „Anlage“.
    It. talento, log. talentu, frz. talent (> prov. talan, sp., pg. talante), kors.
    talentu „gutes Los“, … — Ablt.: it. talentare „gefallen“, … — Diez 314; …

A language abbreviation (`log.`, `Ait.` = Old Italian, `sp., pg.` = both) is followed by
its forms; a gloss „…“ after them is theirs (several glosses in a row are all theirs);
a form with no gloss of its own, in the entry's first paragraph, has the etymon's
meaning (the gloss of the numbered meaning when the paragraph starts "2."). After the
first " — " (derivatives, compounds, references) only forms with a gloss of their own
are kept. Brackets `[…]` (learned words) are read; `(> …)` (loans) are read; other
round brackets (commentary) are not. A run of form words not separated by commas ends
the language: what follows is commentary. Forms with characters the OCR made up
(`abal&ä`, digits) and single letters are dropped.

The OCR loses or garbles letters with diacritics (`tagliare` is right, `Zaglia` for
*taglia*, `täia` for *tăia*), so the tables are `.doubtful.tsv`. REWOnline
(`parse_rewonline.py`) is the same book with the letters intact: when its crawl is
complete, these tables can go.

Writes `../{lect}/meyer-luebke-1935-rew.doubtful.tsv` and, for forms with an "old"
abbreviation (`afrz.`, `aprov.`, `ait.` …), `../{lect}/meyer-luebke-1935-rew-old.doubtful.tsv`;
columns `headword gloss gloss_lang pos latin_etymon` (gloss in German; noun when the
German gloss is capitalised; the etymon when the head names no other language).

    python3 data/sources/glossaries/cross-lect/parse_meyer-luebke-1935-rew.py
"""

from __future__ import annotations

import csv
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OCR = ROOT / "data" / "sources" / "etym" / "raw" / "romanischesetymo03meyeuoft_djvu.txt"
LANGUAGES = HERE / "rewonline-languages.tsv"
OUT = HERE.parent
NAME = "meyer-luebke-1935-rew"

# Abbreviations REWOnline's entries so far have not shown, or shows as "???".
EXTRA = {"arom.": "rup", "mazed.": "rup", "megl.": "ruq", "istrorum.": "ruo", "vegl.": "dlm",
         "nprov.": "oc", "npr.": "oc", "bearn.": "gsc", "oengad.": "rm", "valtell.": "lmo",
         "berg.": "lmo", "nfrz.": "fr", "lütt.": "wa", "arum.": "ro"}
NOT_OLD = {"arum.", "arag.", "ast.", "aost.", "abt.", "alb.", "aless.", "albig.", "alemt.", "alemtej.", "ampezz.",
           "aran.", "arbed.", "astur.", "auvergn.", "aveyr.", "aret."}
OPEN = "„‚"
CLOSE = "“‘’*®\"'"
GLOSS = re.compile(r"(?:[„‚]|,,)\s*([^„‚“‘’*®\"]{1,90}?)\s*[“‘’*®\"']")
TOKEN = re.compile(r"(?P<gloss>(?:[„‚]|,,)[^„‚“‘’*®\"]{1,90}?[“‘’*®\"'])"
                   r"|(?P<punct>[,;:])"
                   r"|(?P<word>[^\s,;:„‚“‘’()\[\]]+)")
GERMAN = set("""mit im in und auch als aus von vom zu zur zum der die das des dem den ein eine einer eines nach
wie für ist sind bei vgl usw oder aber noch nur so da daß dass wo durch über unter sich es er sie wird wurde
werden hat haben auf an am nicht kein keine weil wohl ob dazu daher daneben dagegen vielleicht""".split())
HEAD = re.compile(r"^(\d{1,5})([a-e]?)\.\s+(\S.*)$")
RUNNING = re.compile(r"^\d{1,5}[a-e]?\.\s.*\s—\s\d{1,5}[a-e]?\.\s")       # page header "8535. tak — 8542. taliäre."
LETTER = re.compile(r"^[^\W\d_]+(?:['’-][^\W\d_]+)*$")


def load_languages() -> dict[str, str]:
    lects = dict(EXTRA)
    with LANGUAGES.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row["lect"]:
                lects[row["abbrev"]] = row["lect"]
    return lects


def entries(lines: list[str]):
    """Yields (number, head text, body lines) for each numbered entry, in order. The head runs
    to the first blank line ("1a. aanmarren (ndl.) „ein Schiff an-" / "binden“.")."""
    start = max(i for i, line in enumerate(lines[:6000]) if line.startswith("ROMANISCHES ETYMOLOGISCHES"))
    end = next(i for i, line in enumerate(lines) if i > start and re.match(r"^W ?ortverzeichnisse", line))
    number, letter, head, body = 0, "", None, []
    for line in lines[start + 1:end]:
        line = line.rstrip()
        if RUNNING.match(line):
            continue
        found = HEAD.match(line)
        if found and is_head(int(found.group(1)), found.group(2), found.group(3), number, letter):
            if head is not None:
                yield number, join(head), body
            new = int(found.group(1))
            number = new if number < new <= number + 60 or (new == number and found.group(2)) else number + 1
            letter, head, body = found.group(2), [found.group(3)], []
        elif head is not None:
            if body or not line.strip():
                body.append(line)           # the body starts at the first blank line
            else:
                head.append(line)
    if head is not None:
        yield number, join(head), body


def is_head(new: int, letter: str, text: str, number: int, last_letter: str) -> bool:
    """Is "N. text" the head of the next entry? The next number (or the same with a later
    letter, "33a."), or a little further on (the OCR loses some heads), with the head's gloss
    quote; or, the OCR having misread the number ("34. abies" for 24), an etymon and its gloss
    quote ("1. Lomb. …", "3. *acus Neutr." are numbered meanings in the body)."""
    if text.startswith(("„", "(", ",,")) or text[:1].isdigit():
        return False
    quote = re.search(r"[„‚]|,,", text)
    if new == number and letter > last_letter:
        return True
    if number < new <= number + 2 or (number < new <= number + 40 and quote):
        return True
    etymon = re.match(r"\*?[a-zäöüāēīōūăĕĭŏŭ&][^\s.]*[\s,(]", text)
    return bool(etymon and quote and new > 9 and abs(new - number) <= 60)


def join(lines: list[str]) -> str:
    text = ""
    for line in lines:
        line = line.strip()
        if not line:
            text += "\n"
        elif text.endswith("k-") and line.startswith("k"):      # old German "zusammendrük-ken"
            text = text[:-2] + "c" + line
        elif text.endswith("-") and not text.endswith(" -"):
            text = text[:-1] + line
        else:
            text += " " + line
    return text


def drop_brackets(text: str) -> str:
    """Drops round-bracket commentary, keeps `(> loans)` and `[learned words]`."""
    out, stack = [], []
    for i, char in enumerate(text):
        if char == "(":
            keep = text[i + 1:i + 3].lstrip().startswith(">")
            stack.append(keep)
            continue
        if char == ")" and stack:
            stack.pop()
            out.append(" , ")
            continue
        if stack and not all(stack):
            continue
        if char in "[]>":
            out.append(" ")
            continue
        out.append(char)
    return "".join(out)


def clean_gloss(text: str) -> str:
    text = re.sub(r"^(?:[„‚]|,,)|[“‘’*®\"']$", "", text.strip())
    return unicodedata.normalize("NFC", " ".join(text.split())).strip(" ,;.")


def read_head(head: str) -> tuple[str, list[str], bool]:
    """(etymon, meanings, latin?) from a head line ("taliäre ‚spalten‘, 2. „schneiden“")."""
    glosses = [clean_gloss(g) for g in GLOSS.findall(head)]
    start = re.search(r"[„‚(]|,,", head)
    etymon = head[:start.start()] if start else head
    etymon = unicodedata.normalize("NFC", etymon.strip(" ,.;"))
    latin = not re.search(r"\((?!\d)[^)]*\.\)", head)        # "(ndl.)", "(gall.)" name another language
    return etymon, glosses, latin


COMMON = {"prov", "kat", "frz", "sp", "pg", "it", "log", "engad", "friaul", "rum", "afrz", "aprov", "lomb"}


def language(key: str, lects: dict[str, str]):
    """(lect, old) for an abbreviation as the OCR gives it (`afız.`, `Irz.`, `iriaul.` too), or None."""
    for variant in (key, key.replace("ı", "r"), re.sub(r"^[il]", "f", key.replace("ı", "r"))):
        if variant in lects:
            return lects[variant], False
        if variant.startswith("a") and variant[1:] in lects and variant not in NOT_OLD:
            return lects[variant[1:]], True
    return None


def reflexes(segment: str, lects: dict[str, str], default: str | None):
    """Yields (lect, old, form, gloss) for one stretch of an entry."""
    tokens = [(m.lastgroup, m.group(m.lastgroup)) for m in TOKEN.finditer(segment)]
    group: list[tuple[str, bool]] = []      # the languages whose forms are being read
    forms: list[str] = []                   # forms of the group, awaiting a gloss
    glossed: list[str] = []                 # forms that got the last gloss (a second gloss is theirs too)
    last = None                             # kind of the token before
    key_before = ""                         # the last abbreviation read
    last_gloss: list[str] = []              # the glosses last given ("id." repeats them)
    open_ = False                           # the group still takes forms
    results = []

    def flush():
        if default:
            for form in forms:
                results.extend((lect, old, form, default) for lect, old in group)
        forms.clear()

    for i, (kind, value) in enumerate(tokens):
        after = tokens[i + 1] if i + 1 < len(tokens) else (None, "")
        if kind == "word":
            key = value.lower()
            lang, abbreviation = None, False
            if key == "id." and open_ and forms and last_gloss:      # "bologn. azet id.": the gloss before
                for form in forms:
                    results.extend((lect, old, form, g) for lect, old in group for g in last_gloss)
                glossed = list(forms)
                forms.clear()
                open_ = False
                last = "gloss"
                continue
            if key.endswith(".") and len(key) <= 14 and key[:1].isalpha():
                lang = language(key, lects)
                # an abbreviation is followed by a form or by another abbreviation ("prov., kat. rotar")
                abbreviation = lang is not None or (after[0] == "word" and after[1][:1].islower()) \
                    or (after == ("punct", ",") and i + 2 < len(tokens) and tokens[i + 2][1].endswith("."))
            elif key in COMMON and after == ("punct", ",") and last in (None, "punct", "gloss"):
                lang, abbreviation = language(key + ".", lects), True       # "prov, mealha": the OCR lost the dot
            if abbreviation:
                shared = last == "lang" or (last == "punct" and i >= 2 and tokens[i - 1][1] == ","
                                             and tokens[i - 2][1].lower() == key_before and open_ and not forms)
                if lang is not None and group and shared:      # "sp., pg. abarca": both languages' forms
                    group.append(lang)
                else:
                    flush()
                    group, glossed = ([lang] if lang else []), []
                open_ = lang is not None
                last, key_before = "lang", key
                continue
            if not open_ or not group:
                last = "word"
                continue
            if last not in ("lang", "punct"):        # two words in a row: a phrase or commentary
                ahead = [kind_ for kind_, _ in tokens[i + 1:i + 4]]
                if forms and "gloss" in ahead and "punct" not in ahead[:ahead.index("gloss")]:
                    forms.pop()                      # "hidye blä „Lunge“", "bokal de pisso „…“": the phrase's gloss
                open_ = False
                last = "word"
                continue
            end = value.endswith(".")
            form = value.rstrip(".")
            if form.lower() in GERMAN or not LETTER.match(form) or len(form) < 2 or form.isupper() \
                    or (form[0].isupper() and last == "punct"):
                open_ = False
                last = "word"
                continue
            forms.append(unicodedata.normalize("NFC", form))
            glossed = []
            if end:
                open_ = False
            last = "word"
        elif kind == "gloss":
            gloss = clean_gloss(value)
            if gloss:
                last_gloss = last_gloss + [gloss] if last == "gloss" or (last == "punct" and tokens[i - 2][0] == "gloss") \
                    else [gloss]
            if gloss and group:
                targets = list(forms) or (glossed if last in ("gloss", "punct") else [])
                for form in targets:
                    results.extend((lect, old, form, gloss) for lect, old in group)
                glossed = targets
                forms.clear()
            last = "gloss"
        else:
            if value == ";":
                flush()
                open_ = False
                group, glossed = [], []
            elif value == ":":
                open_ = False
            last = "punct"
    flush()
    return results


SUBHEAD = re.compile(r"(?:^|(?<=[.;,]\s))\s*(\d\.\s+|\d{3,5}[a-e]?\.\s+(?=\*?[A-ZÄÖÜ]))?"
                     r"(\*?[a-zäöüāēīōūăĕĭŏŭA-ZÄÖÜ][^\s.,;„‚]*(?:,\s*-\S+)?)\s+"
                     r"((?:[„‚]|,,)[^„‚“‘’*®\"]{1,60}[“‘’*®\"'])\.\s+(?=[A-ZÄÖÜ])")
NUMBERED = re.compile(r"(?:^|\s)(\d)\.\s+(?=[A-ZÄÖÜ*])")


def read_body(text: str, meanings: list[str], lects: dict[str, str]):
    """The reflexes of one entry's body. In the first paragraph (up to the first " — ") a form
    without a gloss has the etymon's meaning; "2. Log. …" switches to the head's second
    meaning, and an etymon inside the body ("vöcitus „leer“. It. vuoto …") to its own."""
    paragraphs = re.split(r"\s[—–]\s", text)
    for number, paragraph in enumerate(paragraphs):
        if number:
            yield from reflexes(paragraph, lects, None)
            continue
        default = meanings[0] if meanings else None
        def after_language(m) -> bool:      # "pg. devesa „Weide“. …" is a form, not an etymon
            before = paragraph[:m.start()].split()
            return bool(before) and language(before[-1].lower(), lects) is not None
        cuts = sorted([(m.start(), m.end(), clean_gloss(m.group(3))) for m in SUBHEAD.finditer(paragraph)
                       if not after_language(m)]
                      + [(m.start(), m.end(), int(m.group(1))) for m in NUMBERED.finditer(paragraph)])
        position = 0
        for start, end, meaning in cuts:
            yield from reflexes(paragraph[position:start], lects, default)
            if isinstance(meaning, int):
                default = meanings[meaning - 1] if meaning <= len(meanings) else default
            else:
                default = meaning
            position = end
        yield from reflexes(paragraph[position:], lects, default)


def pos_of(gloss: str) -> str:
    return "noun" if gloss[:1].isupper() else ""


def main() -> None:
    lects = load_languages()
    lines = OCR.read_text(encoding="utf-8").splitlines()
    tables: dict[tuple[str, bool], set] = defaultdict(set)
    count = Counter()
    for number, head, body in entries(lines):
        count["entries"] += 1
        etymon, meanings, latin = read_head(head)
        text = drop_brackets(join(body).replace("\n", " "))
        for lect, old, form, gloss in read_body(text, meanings, lects):
            tables[(lect, old)].add((form, gloss, "de", pos_of(gloss), etymon if latin else ""))
    for (lect, old), rows in sorted(tables.items()):
        name = f"{NAME}-old.doubtful.tsv" if old else f"{NAME}.doubtful.tsv"
        folder = OUT / lect
        folder.mkdir(exist_ok=True)
        with (folder / name).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos", "latin_etymon"])
            writer.writerows(sorted(rows, key=lambda row: (row[0].lower(), row[1])))
        print(f"{lect}/{name}", len(rows), "rows,", len({row[0] for row in rows}), "headwords")
    print(count["entries"], "entries read")


if __name__ == "__main__":
    main()
