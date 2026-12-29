#!/usr/bin/env python3
"""Two Picard word lists that are web pages (PicardIA names them but has not filled them), fetched
28 December 2026:

  tiot-2003-chti-laplouve.tsv   the Ch'ti dictionary of laplouve.free.fr/Dictionnaire/ (one page a letter,
                                raw/laplouve/a.htm .. z.htm): the same work as the *Tiot diqchionnaire chti*
                                PDF (tiot-2003-chti.tsv), grown by about 160 words; named so that the coverage
                                count takes the two for one source. "Head (pos.) : meaning", or the meaning
                                on the next line, numbered "1. ..."; examples, "Syn" and "Exp" lines left out.
  bauduin-waxin-quievy.tsv      F. Bauduin and J. Waxin, the glossary of Quiévy (Nord) in *Quiévy, quatre cent
                                mille ans d'histoire*, http://quievy.free.fr/glossaire.htm (raw/quievy/):
                                "- head : meaning".
Glosses in French.

    .venv/bin/python3 -I parse_picard-web-2026.py
"""
from __future__ import annotations

import csv
import html
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
POS = {"v": "verb", "n.m": "noun", "n.f": "noun", "n.m.pl": "noun", "n.f.pl": "noun", "n": "noun", "adj": "adj",
       "adv": "adv", "prép": "prep", "conj": "conj", "interj": "intj", "pron": "pron"}


def lines_of(path: Path) -> list[str]:
    text = html.unescape(path.read_text(encoding="latin-1")).replace("\x92", "'").replace("’", "'")
    text = re.sub(r"<br\s*/?>|</p>|</tr>|</td>|</li>|</div>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]


def word_like(head: str) -> bool:
    return 2 <= len(re.sub(r"[^a-zà-ÿœ]", "", head.lower())) and len(head.split()) <= 3 and not re.search(r"\d", head)


def laplouve() -> list[tuple[str, str, str]]:
    rows = []
    for page in sorted((HERE / "raw" / "laplouve").glob("[a-z].htm")):
        lines = lines_of(page)
        for number, line in enumerate(lines):
            match = re.match(r"^(?:(?P<head>[A-ZÀ-Ý][^():]{0,40}?)\s*)?\((?P<pos>[a-zé. ]{1,14})\)\s*:\s*(?P<gloss>.*)$", line)
            if not match:
                continue
            head = match.group("head") or (lines[number - 1] if number else "")
            pos = POS.get(match.group("pos").replace(" ", "").rstrip("."), "")
            gloss = match.group("gloss").strip()
            if not gloss or re.fullmatch(r"1\.?", gloss):
                gloss = lines[number + 1] if number + 1 < len(lines) else ""
            gloss = re.sub(r"^\d+\.\s*", "", gloss).split(" Syn")[0].split(" Exp")[0]
            if head.startswith("("):
                continue
            for form in re.split(r"\s+ou\s+|\s*,\s*", re.sub(r"\[[^\[\]]*\]", "", head)):
                form = form.strip(" .").lower()
                if word_like(form):
                    for sense in re.split(r"\s*[;,]\s*", re.sub(r"\([^()]*\)", "", gloss)):
                        sense = sense.strip(" .")
                        if sense and len(sense.split()) <= 8:
                            rows.append((form, sense, pos))
    return rows


def quievy() -> list[tuple[str, str, str]]:
    rows = []
    text = " ".join(lines_of(HERE / "raw" / "quievy" / "glossaire.htm"))
    for chunk in re.split(r"\s-\s", text):
        if " : " not in chunk:
            continue
        head, gloss = chunk.split(" : ", 1)
        head = re.sub(r"^(?:eul'|l'|s'n|s'|un-ne|un|eune|eun'|in|ch'|les|des|el|de l'|de la|du|d'l')\s*", "", head.strip(),
                      flags=re.I).strip(" .")
        gloss = re.split(r"\s+[A-Z]\s*$|\s{2,}", gloss)[0]
        if word_like(head) and head.islower():
            for sense in re.split(r"\s*[;,]\s*", re.sub(r"\([^()]*\)", "", gloss)):
                sense = sense.strip(" .")
                if sense and len(sense.split()) <= 8 and not re.search(r"\b[A-Z]$", sense):
                    rows.append((head, sense, ""))
    return rows


def main() -> None:
    for name, build in (("tiot-2003-chti-laplouve", laplouve), ("bauduin-waxin-quievy", quievy)):
        rows = list(dict.fromkeys((h, g, p) for h, g, p in build() if h.lower() != g.lower()))
        with (HERE / f"{name}.tsv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writerow(["headword", "gloss", "gloss_lang", "pos"])
            for head, gloss, pos in rows:
                writer.writerow([head, gloss, "fr", pos])
        print(f"pcd/{name}.tsv: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
