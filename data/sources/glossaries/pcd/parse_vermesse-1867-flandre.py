#!/usr/bin/env python3
"""Vermesse, Dictionnaire du patois de la Flandre française ou wallonne (1867) -> table.

L. Vermesse, Dictionnaire du patois de la Flandre française ou wallonne, Douai, 1867
(archive.org `dictionnairedupa00vermuoft`). The Picard of Lille and French Flanders.

Input: raw/dictionnairedupa00vermuoft_tesseract.txt (Tesseract 5 re-reading of the scan, by
reocr.py) and, as a second witness, raw/dictionnairedupa00vermuoft_djvu.txt (archive.org's own
OCR). Entries read `HEADWORD[, VARIANT | ou VARIANT], pos.—Gloss. Examples...`: headwords are
printed in capitals and are lower-cased here; a feminine ending (`ARS-E`, `ARTISIEN-NE`) is
dropped; each variant gets a row. Gloss = the text after the dash up to the first full stop,
cross-references "(Voir X.)" and etymologies (", du latin ...") removed. The djvu witness is
read but only as a check: it lacks whole pages, so a headword it does not have is kept when it
is made of letters only.

    python3 parse_vermesse-1867-flandre.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
CAPS = "A-ZÀÂÄÇÉÈÊËÎÏÔÖÙÛÜŒÆ"
HEAD = rf"([{CAPS}][{CAPS}'’\-]*(?:(?:\s*,\s*|\s+ou\s+|\s+OU\s+|\s+|\s*-\s*)[{CAPS}'’\-]+)*)"
LABEL = r"(?:s|v|adj|adv|subst|pr[ée]p|conj|interj|pron|loc|n|part)\.[a-zé. ]{0,18}?"


class Start:
    """`HEAD, pos.—Gloss`, `HEAD.—Gloss`, `HEAD. pos.—Gloss`, `HEAD, pos. Gloss`."""
    forms = [re.compile(rf"^{HEAD}\s*,\s*([^—–]{{0,30}}?)\s*[—–]+\s*(.*)$"),
             re.compile(rf"^{HEAD}\s*[.,]\s*({LABEL})?\s*[—–]+\s*(.*)$"),
             re.compile(rf"^{HEAD}\s*,\s*({LABEL})\s+([A-ZÀ-Ý].*)$")]

    def match(self, line: str):
        for form in self.forms:
            m = form.match(line)
            if m:
                return m
        return None


START = Start()
POS = [("noun", r"^(s\.|subst|nom)"), ("verb", r"^v\."), ("adj", r"^adj"), ("adv", r"^adv"),
       ("prep", r"^pr[ée]p"), ("conj", r"^conj"), ("intj", r"^interj"), ("pron", r"^pron"), ("phrase", r"^loc")]
FEM = re.compile(r"-(?:E|NE|SE|SSE|TE|LE|RE|ÈRE|IÈRE|EUSE|OUSE|ETTE|ESSE|ELLE|IENNE|ÉE|IE|UE)$")
PLACES = (r"Rouchi|Messin|Picard|Wallon|Montois|Environs|Enrons|En usage|Ancien|Vieux|V\. [Ff]ran|Lorrain|"
          r"Vosgien|Cambr|Lillois|Valenc|Douai|Artois|Normand|Flamand|Bourguignon|Champenois|par |fém|D'un usage")


def lines(path: Path) -> list[str]:
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if line.startswith("=== leaf") or "DICTIONNAIRE DU PATO" in line or "FLANDRE FRAN" in line:
            out.append("")
            continue
        out.append(line)
    return out


def djvu_heads() -> set[str]:
    heads = set()
    for line in (RAW / "dictionnairedupa00vermuoft_djvu.txt").read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(rf"^\s*([{CAPS}][{CAPS}'’\-]+(?:\s*(?:,|ou)\s*[{CAPS}'’\-]+)*)", line)
        if m:
            for word in re.split(r"\s*,\s*|\s+ou\s+", m.group(1)):
                heads.add(FEM.sub("", word.strip()).lower())
    return heads


def gloss_of(text: str) -> str:
    text = re.sub(r"\((?:Voy|Voir|V)\.?[^)]*\)", "", text)
    text = re.sub(r"^(?:Littér|Fig|Loc|Syn|Prov|Pop|Iron|Vx|Au fig)\.\s*", "", text)
    text = re.split(r"(?<=[a-zà-ÿ)\]])\.(?:\s|$)|\s[—–]\s|\s?\((?:[A-Z][a-zé]+|Voy|Voir)", text)[0]
    text = re.split(rf"[,;.]\s+(?:{PLACES})|\s(?:{PLACES})\s?:", text)[0]
    text = re.split(r",\s+(?:du|de l'|de l’|en)\s+(?:latin|lat\.|bas-latin|flamand|français|allemand|vieux|roman|anglais|celt)", text)[0]
    text = " ".join(text.split()).strip(" .,;:—–-«»‘'")
    if re.match(r"(?i)^(même signification|même sens|voir|v\.|voy|syn)", text):
        return ""
    return text


def entries():
    src = lines(RAW / "dictionnairedupa00vermuoft_tesseract.txt")
    i = 0
    while i < len(src):
        m = START.match(src[i])
        if not m or len(m.group(1)) < 2:
            i += 1
            continue
        head, pos, rest = m.group(1), m.group(2) or "", m.group(3)
        body = [rest]
        j = i + 1
        while j < len(src) and not START.match(src[j]):
            if not src[j]:
                # a page break inside a hyphenated word: go on to the next line of text
                if body[-1].endswith("-"):
                    k = j
                    while k < len(src) and not src[k]:
                        k += 1
                    if k < len(src) and not START.match(src[k]):
                        j = k
                        continue
                break
            body.append(src[j])
            j += 1
        text = " ".join(body)
        text = re.sub(r"(\w)- (\w)", r"\1\2", text)      # end-of-line hyphenation
        yield head, pos, text
        i = j


def main() -> None:
    known = djvu_heads()
    rows, seen, dropped = [], set(), 0
    for head, pos, text in entries():
        gloss = gloss_of(text)
        if not gloss or len(gloss) > 150:
            continue
        if gloss[:1].isupper() and gloss[1:2].islower():
            gloss = gloss[0].lower() + gloss[1:]
        tag = next((name for name, pattern in POS if re.match(pattern, pos.strip(), re.I)), "")
        for word in re.split(r"\s*,\s*|\s+ou\s+|\s+OU\s+", head):
            word = FEM.sub("", word.strip(" -'’"))
            word = unicodedata.normalize("NFC", word.lower())
            if len(word) < 2:
                continue
            if word not in known and not re.fullmatch(r"[a-zàâäçéèêëîïôöùûüœæ'’ -]+", word):
                dropped += 1
                continue
            if (word, gloss) not in seen:
                seen.add((word, gloss))
                rows.append((word, gloss, tag))
    name = "vermesse-1867-flandre.tsv"
    with (HERE / name).open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for word, gloss, tag in rows:
            out.write(f"{word}\t{gloss}\tfr\t{tag}\n")
    print(f"{name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords; {dropped} headwords dropped (not in the djvu witness, not letters only)")


if __name__ == "__main__":
    main()
