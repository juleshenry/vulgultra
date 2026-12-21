#!/usr/bin/env python3
"""Stich 2001, "Inventaire des variantes dialectales" -> headword-gloss table.

Source: Dominique Stich, *Francoprovençal : proposition d'une orthographe
supra-dialectale standardisée*, thèse, Université Paris V, 2001,
https://www.arpitania.eu/aca/documents/These_Stich_2001.pdf (also pinned in
data/sources/sources.toml as data/sources/pdf/stich_2001_these_francoprovencal.pdf).
raw/stich-2001_these.txt is `pdftotext -layout` of that PDF (a copy of
data/sources/pdf/stich_2001_these_francoprovencal.txt).

The inventory (thesis pp. 285 ff.) gives, for about 130 words, the ORB spelling, a French
translation ("traduction : ...") and then one line per locality:
`Région :  [Localité :]  forme(s) dialectale(s)   forme(s) ORB`. Rows here: each dialect form
(third column) with the French translation as gloss. The ORB column and the ORB headword
are not used (a normalised spelling, not an attestation). Not used either: the grammatical
part (conjugations, from `chanto` on) and proper names; the Bourgogne lines (partly oïl);
everything from the `Français :` line down (French, Old French, Occitan, Piedmontese
cognates); forms the author marks `=` (regional French); forms with a person number
(`acheton 6`); endings and stems (`-unta`, `stât-`); forms with `~` or capitals
(the PDF's phonetic symbols, not read by pdftotext). Optional letters in parentheses are dropped (`adrâ(ta)` -> `adrâ`);
`m.`/`f.`/`adv.`/`pp.` labels are removed.

    python3 parse_stich-2001-inventaire.py
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
TXT = HERE / "raw" / "stich-2001_these.txt"
OUT = HERE / "stich-2001-inventaire.tsv"

SKIP_REGIONS = ("Bourgogne", "Précisions")
LABELS = re.compile(r"(?<![\w'’])[a-z]{1,6}\.(?=\s|$)")  # m. f. pl. adv. ppfpl. ...


def blocks(lines):
    """Yield (gloss, [locality lines]) for each lexical entry."""
    starts = [i for i, l in enumerate(lines) if re.match(r"^traduction\s*:", l)]
    for k, i in enumerate(starts):
        head = lines[i - 2].strip() if i >= 2 else ""
        if not lines[i - 1].strip().startswith("{"):
            continue  # not an inventory entry
        if head.split(",")[0].split()[0] in {"chanto"}:
            return
        gloss = re.sub(r"\s+", " ", lines[i].split(":", 1)[1]).strip()
        end = starts[k + 1] - 2 if k + 1 < len(starts) else len(lines)
        body = []
        for line in lines[i + 1:end]:
            if re.match(r"^\s*Français\s*:?", line) and "Français" in line[:15]:
                break
            body.append(line)
        yield gloss, body


def forms_in(cell: str):
    cell = cell.strip()
    for part in re.split(r"\s*[/;,]\s*", cell):
        part = LABELS.sub("", part).strip(" .")
        if part[:1] in "-–" or part[-1:] in "-–" or "~" in part or any(c.isupper() for c in part):
            continue  # endings, stems, unreadable or encoded phonetic symbols
        part = re.sub(r"\([^)]*\)", "", part).strip(" .-")
        part = " ".join(part.split())
        if not part or "=" in part or re.search(r"\d", part):
            continue
        if not re.search(r"[a-zà-ÿþðšžœæø]", part) or len(part.split()) > 3:
            continue
        if part[0] in "-–" or "(" in part or ")" in part:
            continue
        if len(part) == 1 and part not in "aàâeéèêiîoôuùûüyæœø":
            continue
        yield part


def main():
    lines = TXT.read_text(encoding="utf-8").replace("\f", "").split("\n")
    rows, seen = [], set()
    region = ""
    for gloss, body in blocks(lines):
        if gloss.lower().startswith("traduction en français"):
            continue
        for line in body:
            if not line.strip() or re.fullmatch(r"\s*\d+\s*", line) or ":" not in line:
                continue
            if line.lstrip().startswith("étymon"):
                continue
            cuts = list(re.finditer(r":(?=\s)", line))  # not the length mark in `vwé:pa`
            if not cuts:
                continue
            label, rest = line[:cuts[-1].start()], line[cuts[-1].end():]
            if not line.startswith(" "):
                region = label.split(":")[0].strip()
            if region.startswith(SKIP_REGIONS):
                continue
            cols = re.split(r"\s{2,}", rest.strip())
            if len(cols) < 2:
                continue  # no ORB column: not a locality line
            for form in forms_in(cols[0]):
                form = unicodedata.normalize("NFC", form)
                if (form, gloss) not in seen:
                    seen.add((form, gloss))
                    rows.append((form, gloss))
    with OUT.open("w", encoding="utf-8") as out:
        out.write("headword\tgloss\tgloss_lang\tpos\n")
        for form, gloss in rows:
            out.write(f"{form}\t{gloss}\tfr\t\n")
    print(f"{OUT.name}: {len(rows)} rows, {len({r[0] for r in rows})} headwords")


if __name__ == "__main__":
    main()
