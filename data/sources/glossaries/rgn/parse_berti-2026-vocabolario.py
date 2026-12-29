#!/usr/bin/env python3
"""Enrico Berti, *Vocabolario* / *Enciclopedia Romagnola* (Italian → Romagnol of Imola, Faenza, Lugo,
Ravenna and Forlì), the current edition the Istituto Friedrich Schürr distributes
(https://www.dialettoromagnolo.it/), as Gianluca Scarpellini's digital edition embeds it in one page:
raw/berti_vocabolario/berti-vocabolario-romagnolo.html (pinned in sources.toml).

The page holds two tables as JSON:
    EMBEDDED_FWD  24,999 Italian lemmas, each with its text as pieces marked "rom" (Romagnol) or "it":
                  the first Romagnol piece is the translation ("ammobigliare": "(a)mubigliêr -"), the
                  pieces after it are examples and their Italian; an Italian qualifier in brackets may
                  come first ("arzillo": "(di aspetto ancora florido ...)", then "ṣvélt, arzĕl, ...").
    EMBEDDED_INV  17,084 Romagnol forms, each with the Italian lemmas it translates ("capurêl": caporale).
Output rows: Romagnol headword, Italian gloss: every form of a lemma's translation (split at "," and
";", the closing dash dropped, letters Berti puts in brackets taken both ways: sôrt(a) → sôrt, sôrta; a bracketed other ending,
premavéra (-vira), is left out),
and every pair of the reverse table not already given. Berti's letters are kept (ê ã ẽ õ ĕ ŏ ë ṣ ẓ ǵ).
The Italian lemmas lose the accents Berti prints inside a word to show the stress (utopìa → utopia);
a final accent is Italian spelling and stays (città). Forms longer than three words (examples the
reverse table lets in) and pieces with other punctuation are left out.

    .venv/bin/python3 parse_berti-2026-vocabolario.py
"""
from __future__ import annotations

import csv
import itertools
import json
import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "raw" / "berti_vocabolario" / "berti-vocabolario-romagnolo.html"
OUT = HERE / "berti-2026-vocabolario.tsv"


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def embedded(page: str, name: str) -> list[dict]:
    start = page.index(f"const {name} = ") + len(f"const {name} = ")
    return json.JSONDecoder().raw_decode(page, start)[0]


def italian(lemma: str) -> str:
    """The lemma without the stress accents printed inside a word; empty if it is not a plain lemma."""
    lemma = nfc(lemma.strip(" -–"))
    if not lemma or re.search(r"[^\w' -]", lemma) or len(lemma.split()) > 3:
        return ""
    words = []
    for word in lemma.split():
        body, last = word[:-1], word[-1:]
        body = "".join(ch for ch in unicodedata.normalize("NFD", body) if ch not in "\u0300\u0301")
        words.append(nfc(body) + last)
    return " ".join(words)


def spellings(piece: str) -> list[str]:
    """The forms one piece of a translation stands for: (a)mubigliêr → amubigliêr, mubigliêr."""
    piece = nfc(re.split(r"\s[-–]\s", piece.strip())[0].strip(" -–!?.").strip())   # the dash ends a translation
    if not piece or len(piece.split()) > 3 or re.search(r"[^\w'’()\s-]", piece) or re.search(r"\d", piece):
        return []
    piece = re.sub(r"\s*\(-[^()]*\)", "", piece)   # premavéra (-vira): another ending, not optional letters
    parts = re.split(r"\(([^()]*)\)", piece)
    if len(parts) > 7:
        return []
    found = []
    for choice in itertools.product((False, True), repeat=len(parts) // 2):
        text = "".join(part if i % 2 == 0 else (part if choice[i // 2] else "") for i, part in enumerate(parts))
        text = re.sub(r"\s+", " ", text).strip(" -'")
        if text and "(" not in text and ")" not in text and text not in found:
            found.append(text)
    return found


def translation(corpo: list[dict]) -> str:
    """The first Romagnol piece, when it is the translation: first, or after a bracketed qualifier."""
    if corpo and corpo[0]["tipo"] == "rom":
        return corpo[0]["testo"]
    if len(corpo) > 1 and corpo[0]["tipo"] == "it" and corpo[0]["testo"].lstrip().startswith("(") \
            and corpo[1]["tipo"] == "rom":
        return corpo[1]["testo"]
    return ""


def main() -> None:
    page = PAGE.read_text(encoding="utf-8")
    rows: dict[tuple[str, str], None] = {}
    for entry in embedded(page, "EMBEDDED_FWD"):
        gloss = italian(entry["lemma"])
        if not gloss:
            continue
        for piece in re.split(r"[;,]", translation(entry["corpo"])):
            for form in spellings(piece):
                rows[form, gloss] = None
    for entry in embedded(page, "EMBEDDED_INV"):
        for lemma in entry["it"]:
            gloss = italian(lemma)
            for form in spellings(entry["forma"]) if gloss else ():
                rows[form, gloss] = None
    with OUT.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
        for form, gloss in rows:
            writer.writerow([form, gloss, "it", ""])
    heads = {form for form, _ in rows}
    print(f"rgn/{OUT.name}: {len(rows)} rows, {len(heads)} headwords")


if __name__ == "__main__":
    main()
