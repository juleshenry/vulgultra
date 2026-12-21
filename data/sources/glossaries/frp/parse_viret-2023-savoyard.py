#!/usr/bin/env python3
"""Viret, Dictionnaire français-savoyard, 10th ed. 2023 -> headword-gloss table.

Source: Roger Viret, *Dikchonéro fransé-savoyâ / Dictionnaire français-savoyard*,
10e édition revue et augmentée, 25 septembre 2023, 3,981 pages, born-digital PDF
from https://www.arpitania.eu/aca/documents/Dictionnaire_Viret_Francais_Savoyard.pdf
saved as raw/viret-2023_dictionnaire-francais-savoyard.pdf; raw/viret-2023_layout.txt
is `pdftotext -layout` of it (rebuilt from the PDF if missing).

The book is French -> Savoyard. An article starts at the left margin with the French
headword in capitals and its part of speech (`ABAISSER vt., baisser ... : abâché (Gtt*
GPR), abâchê (Mpl*), ABÉSÎ (Alb* 001, Ann* 003) ; ...`); every Savoyard form is followed
by the localities (in parentheses) where it was heard. Sub-articles `A1)) gloss : forms`
give senses and phrases. Rows here:

* main article: one row per Savoyard form, gloss = the French headword in lower case
  (`ACHARNER (S')` -> `s'acharner`), pos = the article's part of speech;
* sub-article with ` : `: one row per Savoyard form of at most five words, gloss = the
  French text before the colon (leading `v.,`/`expr.,` labels removed), pos empty.

Dropped: examples (`@`, `*`), notes, etymologies, conjugations (`-- ...`, `R.`, `C.`,
`E.`, `=>`, `D.`, `N.`), feminine endings (`-na`, `/a`), forms with `~` or `//` (the
book's notation for combined alternatives), first names and place names (pos pf, pm,
np). Forms printed in capitals (the Albanais reference form) are lower-cased.

    python3 parse_viret-2023-savoyard.py
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
PDF = RAW / "viret-2023_dictionnaire-francais-savoyard.pdf"
TXT = RAW / "viret-2023_layout.txt"
OUT = HERE / "viret-2023-savoyard.tsv"

CAPS = "A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒÆŸ"
HEAD_RE = re.compile(
    rf"^(?P<head>[{CAPS}][{CAPS}'’ \-]*?)(?P<paren> \([^)]*\))?\s+(?P<pos>(?:[a-zé]{{1,7}}\.\s*)+)(?P<rest>.*)$"
)
PAGE_RE = re.compile(r"^\s*Français - Savoyard\s+\d+\s*$")
SUB_RE = re.compile(r"^\s*[A-Z]\d+[a-z]?\)\)\s*(?P<body>.*)$")
SKIP_ITEM = re.compile(r"^(?:\*?R\.|E\.|=>|= >|D\.|C\.|N\.|V\.|S\.|--|@|\*\s|Voir\b|fl\.|ex\.)")
POS_TOKEN = re.compile(r"^(?:[a-zé]{1,7}\.|\d+|[A-Z]\.)$")
LABEL_RE = re.compile(r"^(?:(?:[a-zé]{1,7}\.|fig\.|expr\.|v\.|n\.|adj\.|pp\.)\s*,?\s*)+")
BAD_FORM = re.compile(r"[0-9=>:@~;{}\[\]|]|//|\.\.\.|…")


def text_lines():
    if not TXT.exists():
        subprocess.run(["pdftotext", "-layout", str(PDF), str(TXT)], check=True)
    lines = TXT.read_text(encoding="utf-8").replace("\f", "").split("\n")
    # articles start after the bibliography, at the first "À prép." line
    start = next(i for i, line in enumerate(lines) if line.startswith("À prép."))
    return lines[start:]


def articles():
    """Yield (headline-match, [main text], [sub texts]) per article."""
    head, main, subs, cur = None, [], [], None
    after_number = False  # homographs: a bare "1", "2" line, then the article, indented
    for line in text_lines():
        if PAGE_RE.match(line) or not line.strip():
            continue
        if re.fullmatch(r"\s*\d+\s*", line):
            after_number = True
            continue
        indented_ok = after_number and line.startswith(" ")
        after_number = False
        if (not line.startswith(" ") or indented_ok) and (m := HEAD_RE.match(line.lstrip())):
            if head:
                yield head, " ".join(main), [" ".join(s) for s in subs]
            head, main, subs, cur = m, [m.group("rest")], [], "main"
            continue
        if head is None:
            continue
        stripped = line.strip()
        if (sm := SUB_RE.match(line)):
            subs.append([sm.group("body")])
            cur = "sub"
        elif stripped.startswith("--") or re.match(r"^- ?(?:PR|PP|IM|IP|SP|FU|CO|PS|IND|ST)\b|^- [A-ZÀÉÈ]", stripped):
            cur = "skip"
        elif cur == "main":
            main.append(stripped)
        elif cur == "sub":
            subs[-1].append(stripped)
    if head:
        yield head, " ".join(main), [" ".join(s) for s in subs]


def split_depth0(text: str, seps: tuple[str, ...]):
    """Split at any of seps, outside () and []."""
    parts, depth, buf, i = [], 0, [], 0
    while i < len(text):
        ch = text[i]
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if depth == 0:
            hit = next((s for s in seps if text.startswith(s, i)), None)
            if hit:
                parts.append("".join(buf))
                buf = []
                i += len(hit)
                continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return parts


def clean_form(item: str) -> list[str]:
    item = item.strip()
    # text before the first locality parenthesis or bracketed French gloss
    item = re.split(r"[(\[]", item, maxsplit=1)[0].strip()
    out = []
    for form in re.split(r"\s+ou\s+", item):
        tokens = form.split()
        while tokens and POS_TOKEN.match(tokens[-1]):
            tokens.pop()
        while tokens and tokens[0] in {"*", "msf.", "ou"}:
            tokens.pop(0)
        form = " ".join(tokens).strip(" ,.;!?*")
        if not form or form[0] in "-/" or BAD_FORM.search(form):
            continue
        if not re.search(r"[a-zà-ÿœæ]", form.lower()):
            continue
        letters = [c for c in form if c.isalpha()]
        if letters and all(c.isupper() for c in letters):
            form = form.lower()
        if any(c.isupper() for c in form[1:]):  # stray caps: sigla, names
            continue
        if form[0].isupper() or any(t.endswith(".") for t in form.split()):
            continue
        if re.search(r"\b(?:et|ou|dc|dv)\b", form) and len(form.split()) <= 3 and "et" in form.split():
            continue
        out.append(form)
    return out


def forms_of(text: str) -> list[str]:
    forms = []
    for segment in split_depth0(text, (" ; ", " | ", " || ", "||", " - ")):
        segment = segment.strip()
        for item in split_depth0(segment, (", ", " / ")):
            item = item.strip()
            if not item:
                continue
            if SKIP_ITEM.match(item):
                break
            forms.extend(clean_form(item))
    return forms


def head_gloss(m) -> str:
    head = m.group("head").strip()
    paren = (m.group("paren") or "").strip()
    gloss = head.lower()
    if paren in {"(S')", "(S’)"}:
        gloss = "s'" + gloss
    elif paren == "(SE)":
        gloss = "se " + gloss
    elif paren and paren.upper() == paren:
        gloss = f"{gloss} {paren.lower()}"
    return gloss


def main() -> None:
    rows, seen = [], set()

    def add(head, gloss, pos):
        head = unicodedata.normalize("NFC", head.replace("’", "'"))
        gloss = unicodedata.normalize("NFC", " ".join(gloss.split()))
        if len(head.split()) > 5 or not gloss or (head, gloss) in seen:
            return
        seen.add((head, gloss))
        rows.append((head, gloss, "fr", pos))

    for m, main_text, subs in articles():
        pos = m.group("pos").split()[0].rstrip(".")
        if pos in {"pf", "pm", "np", "fl"}:
            continue
        gloss = head_gloss(m)
        rest = main_text.strip()
        # "ABAISSER vt., baisser ... : forms" / "ABATS nmpl. : forms"
        if rest.startswith(",") or rest.startswith(":") or rest.startswith("(") or rest.startswith(";"):
            colon = rest.find(" : ") if not rest.startswith(":") else 0
            prefix = rest[:colon] if colon >= 0 else ""
            if colon >= 0 and "*" not in prefix and not re.search(r"\(\d{3}", prefix):
                rest = rest[colon + (1 if rest.startswith(":") else 3):]
            else:
                continue
        for form in forms_of(rest):
            add(form, gloss, pos)
        for sub in subs:
            if " : " not in sub:
                continue
            sgloss, sforms = sub.split(" : ", 1)
            if "@" in sgloss or "*" in sgloss or "=>" in sgloss:
                continue
            sgloss = LABEL_RE.sub("", sgloss.strip()).strip(" ,;")
            if not sgloss or len(sgloss) > 120 or sgloss[0] in "(/|=" or sgloss[0].isupper() or re.search(r"\bd2?[cv]\.", sgloss):
                continue
            for form in forms_of(sforms):
                add(form, sgloss, "")

    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            out.write("\t".join(row) + "\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
