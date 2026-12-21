#!/usr/bin/env python3
"""A. Ferreira and J. P. Cardona Ferreira, Dicionário de Mirandês-Português, letter M
("Edição 0.1 – Fevereiro de 2004", 35 pages, PDF made from Word) -> ferreira-2004-dicionario-m.tsv.

Source: raw/ferreira-dicionario/dicionariomirandes.pdf, from
https://www.radiocb.com/main/ficheiros/pdf/dicionariomirandes.pdf, read with pdftotext (its
reading order follows the two columns). An entry is

    macaco2 s.m. 1. Boneco. SIN. caramono. 2. Desenho de criança: l garoto inda nun sabe
    ler, mas a fazer macacos nun hai quien le ganhe. 3. Macaco, instrumento mecânico ...
    machadar, smachadar v. Bater ...
    machatada vd. machadada.

Headword: each form before the part of speech, the homograph number and a feminine ending
(", -eira") dropped. Gloss: each
numbered sense up to the colon that opens its example and before "SIN.", "ANT.", "Zoo.",
"m.q." notes, and without a "+-se" (reflexive use) mark or a leading "pl." / "ind." label; a
phrase run on after the definition ("Mago. ls trés reis magos os três reis magos", it begins
in lower case) is cut off; Portuguese, gloss_lang pt. "vd. X" (see X) takes the senses of X when X is
an M entry; a reference to another letter is left out. Set
phrases with "~" after a sense are not read. The justified lines that pdftotext breaks one
word to a line ("macánico2 / adj. / 1 / Mecânico,") are joined first.

    python3 parse_ferreira-2004-dicionario-m.py
"""
from __future__ import annotations

import re
import subprocess
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
PDF = HERE / "raw" / "ferreira-dicionario" / "dicionariomirandes.pdf"
POS = {"s.m.": "noun", "s.f.": "noun", "s.": "noun", "s.m. e s.f.": "noun", "adj.": "adj", "v.": "verb",
       "adv.": "adv", "interj.": "intj", "pron.": "pron", "num.": "num", "prep.": "prep", "conj.": "conj",
       "art.": "det", "loc.": "phrase", "loc.adv.": "adv", "loc. adv.": "adv", "adj.m.": "adj", "adj.f.": "adj",
       "adj.m. e f.": "adj", "vd.": ""}
POS_RE = "|".join(re.escape(tag) for tag in sorted(POS, key=len, reverse=True))
LETTERS = "a-zçãõáéíóúâêôàüñ’'"
START = re.compile(rf"^(?P<heads>[{LETTERS}][{LETTERS}\- ]*?\d?(?:,\s*[{LETTERS}][{LETTERS}\- ]*?\d?)*)"
                   rf"(?:,\s*-[{LETTERS}]+)?\s+"                     # feminine ending: "mexedor1, -eira adj."
                   rf"(?P<pos>{POS_RE})(?=\s|$)(?P<rest>.*)$")
NOTES = re.compile(r"\s(?:SIN|ANT|Zoo|Bot|m\.q|m\.us|Fig|fig|Lit|Pop)\..*$")


def lines() -> list[str]:
    raw = subprocess.run(["pdftotext", str(PDF), "-"], capture_output=True, check=True).stdout.decode("utf-8")
    out: list[str] = []
    for line in raw.split("\n"):
        line = unicodedata.normalize("NFC", line.strip())
        if not line or line.startswith("Dicionário de Mirandês-Português") or line.startswith("Edição 0.1"):
            continue
        if line == "mM" or re.fullmatch(r"\d+", line) and out and re.search(r"(?:adj|s\.[mf]?|v)\.$", out[-1]):
            if re.fullmatch(r"\d+", line):
                out[-1] += f" {line}."          # "adj. / 1 / Mecânico," : the sense number lost its dot
            continue
        if re.fullmatch(r"\d+", line):
            continue                            # page number
        if out and len(line.split()) == 1 and len(out[-1].split()) <= 2 and not START.match(out[-1]):
            out[-1] += " " + line               # a justified line broken one word to a line
            continue
        out.append(line)
    return out


def senses(rest: str) -> list[str]:
    found = []
    for part in re.split(r"(?:^|\s)\d+\.\s", " " + rest):
        part = part.split(":")[0]                                    # an example follows the colon
        if "~" in part:                                              # a set phrase: "... dar na ~ ..."
            part = part[:part.index("~")]
            part = part[:part.rindex(". ") + 1] if ". " in part else ""
        part = NOTES.sub("", part).strip()
        part = re.sub(r"^\+-se\s+", "", part)                           # "+-se Andar depressa" (reflexive)
        part = re.sub(r"^\([^)]*\)\s*", "", part).strip(" .;,")         # "(apóc. de malo)"
        part = re.sub(r"^(?:pl|ind|sing|fam|pop|ant)\.\s+", "", part)       # a usage label
        part = re.split(r"\.\s+(?=[a-zçãõáéíóú])", part)[0]              # "Mago. ls trés reis magos ..."
        if part and re.search(r"[A-Za-zÀ-ÿ]", part) and "~" not in part:
            found.append(part)
    return found


def main() -> None:
    entries: list[list[str]] = []
    for line in lines():
        if START.match(line):
            entries.append([line])
        elif entries:
            entries[-1].append(line)
    parsed: list[tuple[list[str], list[str], str, str]] = []   # heads, glosses, pos, cross-reference
    by_head: dict[str, tuple[list[str], str]] = {}
    for entry in entries:
        match = START.match(" ".join(entry))
        heads = [re.sub(r"\d$", "", head.strip()) for head in match["heads"].split(",") if head.strip()]
        rest = match["rest"].strip()
        if match["pos"] == "vd.":
            parsed.append((heads, [], "", re.sub(r"\d$", "", rest.split(".")[0].strip())))
            continue
        glosses, pos = senses(rest), POS[match["pos"]]
        parsed.append((heads, glosses, pos, ""))
        for head in heads:
            old = by_head.get(head, ([], pos))
            by_head[head] = (old[0] + glosses, old[1])
    rows, seen, unresolved = [], set(), 0
    for heads, glosses, pos, target in parsed:
        if target:
            glosses, pos = by_head.get(target, ([], ""))
            unresolved += not glosses
        for head in heads:
            for gloss in glosses:
                if (head, gloss) not in seen:
                    seen.add((head, gloss))
                    rows.append((head, gloss, "pt", pos))
    with (HERE / "ferreira-2004-dicionario-m.tsv").open("w", encoding="utf-8", newline="") as stream:
        stream.write("headword\tgloss\tgloss_lang\tpos\n")
        for row in rows:
            stream.write("\t".join(row) + "\n")
    print(len(entries), "entries,", len(rows), "rows,", len({row[0] for row in rows}), "headwords;",
          unresolved, "cross-references to another letter left out")


if __name__ == "__main__":
    main()
