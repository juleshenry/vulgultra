#!/usr/bin/env python3
"""Haigneré, Le patois boulonnais, vol. 2: the glossary (1903) -> table.

D. Haigneré, Le patois boulonnais comparé avec les patois du nord de la France. Vocabulaire,
vol. 2, Boulogne-sur-Mer, 1903 (archive.org `lepatoisboulonna02haig`). The Picard of the
Boulonnais. Vol. 1 (`lepatoisboulonna01haig`) is the introduction, phonology and grammar,
with no glossary, and is not parsed.

Input: raw/lepatoisboulonna02haig_tesseract.txt (Tesseract 5 re-reading by reocr.py).
Entries are printed in lower case, `headword[, feminine | ou variant] [(pr. ...)], pos., gloss.
Examples (Gr., 128).` An entry starts a line, after a line that closes a sentence or a blank
line, and has a part-of-speech label after its first comma. Gloss = the text after the
label up to the first full stop; references "(Gr., ...)" are removed. Entries without a
label ("vrayment ou vrayement (pr. vrai-iement), vraiment.") are read when the gloss is a
single short phrase. Cross-references ("wachinguer. V. Waschinguer.") are skipped.

    python3 parse_haignere-1903-boulonnais.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "lepatoisboulonna02haig_tesseract.txt"
LOW = "a-zàâäçéèêëîïôöùûüœæ"
WORD = rf"[{LOW}][{LOW}'’\-]*(?: [{LOW}'’\-]+){{0,3}}"
HEAD = rf"({WORD}(?:,\s[{LOW}'’\-]{{1,12}})?(?:\sou\s{WORD})*(?:\s\((?:pr|prononcez)\.[^)]*\))?)"
LABEL = (r"((?:[sSvV]|adj|adv|loc|interj|int|pr[ée]p|conj|pron|subst|part|art|n|num)\s?[.,](?:\s?[a-zA-ZÎîïÏMm]{1,4}\s?\.)*"
         r"(?:\s(?:et|ou)\s(?:[a-zA-ZÎî]{1,5}\.\s?)+)?)")
START = re.compile(rf"^{HEAD},\s*{LABEL}\s*(?:[,—–-]+\s*(.*)|$)")
BARE = re.compile(rf"^{HEAD},\s*([{LOW}][^.]{{1,60}})\.\s*(.*)$")
POS = [("noun", r"^(s|subst|n)\b"), ("verb", r"^v\b"), ("adj", r"^adj"), ("adv", r"^adv"), ("prep", r"^pr[ée]p"),
       ("conj", r"^conj"), ("intj", r"^int"), ("pron", r"^pron"), ("phrase", r"^loc"), ("num", r"^num")]


def pos_of(label: str) -> str:
    label = label.strip().lower()
    return next((name for name, pattern in POS if re.match(pattern, label)), "")


def source_lines() -> list[str]:
    out = []
    for line in RAW.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("=== leaf") or re.fullmatch(r"[—–-]?\s*\d+\s*[—–-]?", line):
            out.append("")
            continue
        out.append(line)
    return out


def entries():
    src = source_lines()
    prev = ""
    i = 0
    while i < len(src):
        line = src[i]
        opens = not prev or prev.endswith((".", ")", "]", "»", "!", "?"))
        m = START.match(line) if opens else None
        bare = None if m or not opens else BARE.match(line)
        if not m and not bare:
            prev = line
            i += 1
            continue
        body = [(m.group(3) or "") if m else bare.group(2) + "."]
        j = i + 1
        while j < len(src) and src[j]:
            if src[j - 1].endswith((".", ")")) and START.match(src[j]):
                break
            body.append(src[j])
            j += 1
        text = re.sub(r"(\w)- (\w)", r"\1\2", " ".join(body))
        yield m.group(1) if m else bare.group(1), (m.group(2) if m else ""), text, bool(m)
        prev = src[j - 1]
        i = j


SAME = re.compile(r"(?i)^(?:au sens français|comme en français|même sens qu'en français|mot français|"
                  r"au sens académique|même signification qu'en français)\b")


def gloss_of(text: str, head: str = "") -> str:
    text = re.sub(r"\((?:Gr|Gr\.|ir)[^)]*\)", "", text)
    text = re.split(r"(?<=[{0})\]])\.(?:\s|$)|\s\.(?:\s|$)|\s[—–]\s|\.\s*[—–]".format(LOW), text)[0]
    text = re.split(r"\s(?:Voy|Voir|V)\.\s", text)[0]
    text = re.split(r"\s?\((?![^()]*\))", text)[0]             # an unclosed bracket: a note cut by the full stop
    text = re.sub(r"\s?\([^()]*\)", "", text)                   # bracketed notes
    text = re.split(r",\s(?=[A-ZÀ-Ý])", text)[0]                # ", Ches commis, les employés": an example
    text = " ".join(text.split()).strip(" .,;:—–-")
    if SAME.match(text):
        return head
    if re.match(r"(?i)^(v\.|voy|voir|même sens|variante|adj|adv|s\.|v\.|prononcez|pr\.|diminutif du précédent)\b", text) or re.search(r"[\[\]|{}ﬂﬁ]|\d", text):
        return ""
    return text


def heads_of(head: str) -> list[str]:
    head = re.sub(r"\s\((?:pr|prononcez)\.[^)]*\)", "", head)
    out = []
    first, *rest = re.split(r",\s", head, maxsplit=1)
    for word in re.split(r"\sou\s", first):
        out.append(word)
    if rest:
        other = rest[0]
        # "vrai, vraïe": a second full form; "vrimeux, èse": a feminine ending only
        if len(other) >= len(first) - 2 and other[:2] == first[:2]:
            out.extend(re.split(r"\sou\s", other))        # "ragréer, ragréier ou ragréyer"
    return [w.strip(" -'’") for w in out if len(w.strip(" -'’")) >= 2]


def main() -> None:
    rows, seen = [], set()
    for head, label, text, labelled in entries():
        words = heads_of(head)
        gloss = gloss_of(text, words[0] if words else "")
        if not gloss or len(gloss) > 150 or (not labelled and (len(gloss.split()) > 6 or "," in head)):
            continue
        if re.search(r",\s(?:adj|adv|s|m|f|pron|v|n|e)\.?$", gloss) or re.match(r"^(?:e|s|ante|et|ète|èse)\b", gloss):
            continue                                  # a label or an ending read as the gloss
        if "français" in gloss and (not labelled or gloss != words[0]) or len(gloss) < 3 or "lettre" in gloss:
            continue
        parts = gloss.split(", ")
        masc_fem = "," in head and " ou " not in head
        pairs = list(zip(words, parts)) if masc_fem and 1 < len(words) == len(parts) else [(w, gloss) for w in words]
        for word, gloss in pairs:                     # "dije-huit, dije-neuf | dix-huit, dix-neuf"
            word = unicodedata.normalize("NFC", word)
            key = (word, gloss)
            if key not in seen:
                seen.add(key)
                rows.append((word, unicodedata.normalize("NFC", gloss), pos_of(label)))
    name = "haignere-1903-boulonnais.tsv"
    with (HERE / name).open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            out.write(f"{row[0]}\t{row[1]}\tfr\t{row[2]}\n")
    print(f"{name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
