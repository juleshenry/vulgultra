#!/usr/bin/env python3
"""Put headwords read by eye (headword_tiles.py sheets) into a table.

    python3 apply_readings.py TABLE.tsv TILES.tsv READINGS.tsv [...] --out OUT.tsv [--lower]

READINGS: `sheet  n  word` rows, the word as printed on the sheet (letter for letter, every mark),
`?` where the cut shows no headword or cannot be read. Each row of TABLE takes the reading of its
headword (lower-cased with --lower, as the book's parser does); rows whose headword was read `?`
or not read at all are left out. Prints how many headwords the readings changed.
"""
import argparse, csv, unicodedata
p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
p.add_argument("table"); p.add_argument("tiles"); p.add_argument("readings", nargs="+")
p.add_argument("--out", required=True); p.add_argument("--lower", action="store_true")
p.add_argument("--capitalized", action="store_true", help="the book prints headwords with a capital: a reading in lower case or all capitals (a running head) is no headword")
a = p.parse_args()
def rows(path):
    with open(path, encoding="utf-8") as stream:
        return list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
slot = {(r["sheet"], r["n"]): r["headword"] for r in rows(a.tiles)}
read = {}
for path in a.readings:
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[0].strip().isdigit() and (parts[0].strip(), parts[1].strip()) in slot:
                word = unicodedata.normalize("NFC", parts[2].strip().rstrip(",.;:"))
                if a.capitalized and word != "?" and (not word[:1].isupper() or (word.isupper() and len(word) > 1)):
                    word = "?"

                read[slot[(parts[0].strip(), parts[1].strip())]] = word.lower() if a.lower else word
table = rows(a.table)
fields = list(table[0].keys()) if table else ["headword", "gloss", "gloss_lang", "pos"]
kept, seen = [], set()
for row in table:
    word = read.get(row["headword"])
    if not word or word == "?" or " " in word:
        continue
    row = dict(row, headword=word)
    key = tuple(row.values())
    if key not in seen:
        seen.add(key); kept.append(row)
with open(a.out, "w", encoding="utf-8", newline="") as stream:
    w = csv.DictWriter(stream, fieldnames=fields, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
    w.writeheader(); w.writerows(kept)
changed = sum(1 for k, v in read.items() if v != k and v != "?")
print(f"{a.out}: {len(kept)} rows, {len({r['headword'] for r in kept})} headwords; readings for {len(read)} of {len({r['headword'] for r in table})} headwords, {changed} changed, {sum(v == '?' for v in read.values())} unreadable")
