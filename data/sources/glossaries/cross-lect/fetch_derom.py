#!/usr/bin/env python3
"""Fetch every article of the DÉRom (Dictionnaire Étymologique Roman, ATILF, Nancy) as the site serves it.

The site (http://stella.atilf.fr/scripts/DERom.exe) opens a session, lists the
reconstructed etyma letter by letter (`LISTE_EXHAUSTIVE;NOMENCLATURE=1;PAGE=A`) and
shows each article at `ADMBASE_ENTRY;ENTRY=…`. The letter pages are saved as
`raw/scrape-derom/list-{letter}.html`, the articles as `raw/scrape-derom/articles/{entry}.html`,
untouched (ISO-8859-1, as served). One request at a time, a second apart; what is on
disk is not fetched again. The 45 articles kept only as PDF (Mertens's thesis) are
not fetched.

    python3 data/sources/glossaries/cross-lect/fetch_derom.py
"""

from __future__ import annotations

import http.cookiejar
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw" / "scrape-derom"
BASE = "http://stella.atilf.fr/scripts/DERom.exe"
AGENT = "vulgultra-research/0.1 (noncommercial lexical sourcing)"
LETTERS = [chr(c) for c in range(ord("A"), ord("Z") + 1)] + ["*", "1-9"]

opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def get(query: str) -> bytes:
    request = urllib.request.Request(f"{BASE}?{query}", headers={"User-Agent": AGENT})
    with opener.open(request, timeout=60) as response:
        data = response.read()
    time.sleep(1.0)
    return data


def main() -> None:
    (RAW / "articles").mkdir(parents=True, exist_ok=True)
    first = get("INIT_SESSION;ISIS=isis_DERom.txt;CRITERE=PRESENTATION;MENU=menu_base;OUVRIR_MENU=1;"
                "ONGLET=DERomConsultation;OO1=1;OO2=1;OO3=0;LANGUE=FR").decode("latin-1")
    session = re.search(r";s=(s[0-9a-f]+);", first).group(1)
    entries: list[str] = []
    for letter in LETTERS:
        path = RAW / f"list-{letter.replace('*', 'star')}.html"
        if not path.exists():
            path.write_bytes(get(f"LISTE_EXHAUSTIVE;NOMENCLATURE=1;PAGE={urllib.parse.quote(letter)};MENU=menu_base;"
                                 f"OUVRIR_MENU=MENU_CONSULTATION;BALISE=SSignifiant;ONGLET=DERomConsultation;OO1=2;"
                                 f"s={session};ISIS=isis_DERom.txt;LANGUE=FR"))
        for entry in re.findall(r"ADMBASE_ENTRY;ENTRY=([^;\"']+);", path.read_text(encoding="latin-1")):
            if entry not in entries:
                entries.append(entry)
    print(len(entries), "articles listed", flush=True)
    for entry in entries:
        name = urllib.parse.unquote(entry, encoding="latin-1").replace("/", "_").replace("'", "ˈ")
        path = RAW / "articles" / f"{name}.html"
        if path.exists():
            continue
        path.write_bytes(get(f"ADMBASE_ENTRY;ENTRY={entry};FERMER;DEFILEMENT=1;MENU=menu_vide;ISIS=isis_DERom.txt;"
                             f"OUVRIR_MENU=2;ONGLET=DERomConsultation;OO1=2;s={session};LANGUE=FR;"))
    print("done", flush=True)


if __name__ == "__main__":
    main()
