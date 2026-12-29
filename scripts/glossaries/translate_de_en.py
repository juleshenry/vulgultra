#!/usr/bin/env python3
"""English glosses for every glossary table glossed in German, by machine translation.

    .venv/bin/python3 -I scripts/glossaries/translate_de_en.py [LECT ...]          the tables, from the cache
    PYTHON_WITH_CTRANSLATE2 -I scripts/glossaries/translate_de_en.py --machine     fill the cache first

The cache, data/sources/translations/de-en.argos.tsv (german, frame, english), holds one machine
translation per German gloss: the Argos Translate German-English model 1.3 (an OPUS-MT transformer,
data/sources/argos/translate-de_en-1_3.argosmodel, pinned in sources.toml), run locally with CTranslate2
(pip install ctranslate2 sentencepiece), beam 4. --machine translates the glosses not in the cache yet.

A gloss of one word is put in a frame so the model reads it as the part of speech it is (Ding,
data/sources/ding/de-en.txt.gz, says which: {vt} {vi} {vr} a verb, {adj} an adjective, {m} {f} {n} {pl} a noun
and its gender; the table's own pos column decides first where it says verb or adj), and the frame is
taken off the English again:
    verb       "Wir wollen gehen."  -> "We want to go."  -> to go          (bare, a verb comes out a noun: Going)
    adjective  "sehr feucht"        -> "Very wet"        -> wet            (bare: Moisture)
    noun       "die Lache (Tümpel)" -> "the pool"        -> pool           (bare: Lagmires)
A bracketed note in the gloss goes into the frame with it, as context. Longer glosses go in bare. Where
the English does not keep the frame's words, the whole English is kept.

Writes, beside each table, {table}.de-en.tsv (headword, gloss, gloss_lang en, pos, and latin_etymon if the
table has one): the same work, so the coverage count names it as the German table and counts the two as
one witness. The count's route for them is "machine": a form only a translated gloss gives is kept when
it has the shape of the Latin word's family, and is firm only when some other source's own gloss gives it. Tables set aside (.doubtful, -old. ...) are skipped. The .de-en tables are rebuilt by this
command (sources.toml [[derived]]); the cache is kept in git.
"""
from __future__ import annotations

import csv
import gzip
import re
import sys
import tempfile
import time
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARIES = ROOT / "data" / "sources" / "glossaries"
DING = ROOT / "data" / "sources" / "ding" / "de-en.txt.gz"
MODEL = ROOT / "data" / "sources" / "argos" / "translate-de_en-1_3.argosmodel"
CACHE = ROOT / "data" / "sources" / "translations" / "de-en.argos.tsv"
SKIP = (".doubtful", ".de-en.", "-old.", "-charters.", ".ladin-dolomitan.", ".micura-de-ru.", ".ipa.", ".asjpcode.")
ARTICLE = {"m": "der", "f": "die", "n": "das", "pl": "die"}
FRAMES = {   # frame name → (German around the gloss, English to take off)
    "verb": ("Wir wollen {}.", r"^we (?:want|wish|would like) to (.+?)\.?$", "to {}"),
    "adj": ("sehr {}", r"^(?:very|really|extremely|much|highly|greatly|quite|so) (.+?)\.?$", "{}"),
    "der": ("der {}", r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "die": ("die {}", r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "das": ("das {}", r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "": ("{}", r"^(.+?)\.?$", "{}"),
}


def ding_classes() -> dict[str, set[str]]:
    """German word → the classes Ding gives it: verb, adj, adv, m, f, n, pl."""
    found: dict[str, set[str]] = defaultdict(set)
    with gzip.open(DING, "rt", encoding="utf-8") as stream:
        for line in stream:
            if line.startswith("#") or " :: " not in line:
                continue
            german = line.split(" :: ", 1)[0]
            for part in german.split("|"):
                for word in part.split(";"):
                    match = re.match(r"\s*([^{}\[\]()]+?)\s*\{([^{}]+)\}", word)
                    if not match:
                        continue
                    head, label = match.group(1).strip(), match.group(2).strip()
                    if " " in head and not head.startswith("sich "):
                        continue
                    kind = {"vt": "verb", "vi": "verb", "vr": "verb", "v": "verb", "adj": "adj", "adv": "adv",
                            "m": "m", "f": "f", "n": "n", "pl": "pl"}.get(label)
                    if kind:
                        found[head].add(kind)
    return found


def frame_of(gloss: str, pos: str, classes: dict[str, set[str]]) -> str:
    core = re.sub(r"\([^()]*\)", " ", gloss).strip()
    core = re.sub(r"\s+", " ", core)
    if not core or re.search(r"[,;/]", core):
        return ""
    words = core.split()
    if len(words) == 2 and words[0] == "sich" and words[1].islower():
        return "verb"
    if len(words) != 1:
        return ""
    word = words[0]
    kinds = classes.get(word, set())
    if word[:1].isupper():
        genders = [ARTICLE[k] for k in ("m", "f", "n", "pl") if k in kinds]
        return genders[0] if genders else ""
    if pos == "verb" or "verb" in kinds and pos not in ("adj", "adv", "noun") or not kinds and re.search(r"[^aeiouäöü](?:e|el|er)n$", word) and pos in ("", "verb"):
        return "verb"
    if pos == "adj" or "adj" in kinds:   # Ding marks most adjectives {adj} and {adv} both
        return "adj"
    return ""


def unframe(english: str, frame: str) -> str:
    _, pattern, shape = FRAMES[frame]
    english = english.strip()
    match = re.match(pattern, english, re.I)
    text = shape.format(match.group(1)) if match else english.rstrip(".")
    if text[:1].isupper() and text[1:2].islower():
        text = text[0].lower() + text[1:]
    return text.strip()


def tidy(english: str, frame: str) -> str:
    """The cache's English as a gloss: what is left of a frame (a cache line written before unframe knew
    "much ...") taken off, and the end's punctuation."""
    english = english.strip().rstrip(",;:.!?").strip()
    if frame == "adj":
        english = re.sub(r"^(?:very|really|extremely|much|highly|greatly|quite|so) ", "", english, flags=re.I)
    if frame == "verb" and re.match(r"^we\b", english, re.I):
        return ""   # the model kept the frame and made no verb of it (fürio! → we want forio!)
    return english


def german_tables(lects: list[str]):
    for lect in lects:
        for path in sorted((GLOSSARIES / lect).glob("*.tsv")):
            if any(mark in path.name for mark in SKIP):
                continue
            with path.open(encoding="utf-8") as stream:
                reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
                fields = reader.fieldnames or []
                if "gloss_lang" not in fields:
                    continue
                rows = [row for row in reader if row.get("gloss_lang") == "de" and (row.get("gloss") or "").strip()]
            if rows:
                yield lect, path, fields, rows


def read_cache() -> dict[tuple[str, str], str]:
    if not CACHE.is_file():
        return {}
    cache = {}
    with CACHE.open(encoding="utf-8") as stream:
        next(stream)
        for line in stream:
            german, frame, english = line.rstrip("\n").split("\t")
            cache[german, frame] = english
    return cache


def machine(wanted: list[tuple[str, str]], cache: dict[tuple[str, str], str]) -> None:
    import ctranslate2
    import sentencepiece

    missing = sorted({key for key in wanted if key not in cache}, key=lambda key: len(key[0]))
    print(f"{len(missing)} glosses to translate")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    new = not CACHE.is_file()
    with tempfile.TemporaryDirectory() as folder, CACHE.open("a", encoding="utf-8") as out:
        if new:
            out.write("german\tframe\tenglish\n")
        with zipfile.ZipFile(MODEL) as archive:
            archive.extractall(folder)
        base = next(Path(folder).glob("translate-de_en-*"))
        pieces = sentencepiece.SentencePieceProcessor(model_file=str(base / "sentencepiece.model"))
        translator = ctranslate2.Translator(str(base / "model"), device="cpu", inter_threads=4, intra_threads=2)
        started, done = time.time(), 0
        for start in range(0, len(missing), 2048):
            batch = missing[start:start + 2048]
            framed = [FRAMES[frame][0].format(german) for german, frame in batch]
            results = translator.translate_batch([pieces.encode(text, out_type=str) for text in framed], beam_size=4,
                                                 max_batch_size=64, max_decoding_length=48)
            for (german, frame), result in zip(batch, results):
                english = unframe(pieces.decode(result.hypotheses[0]), frame).replace("\t", " ")
                cache[german, frame] = english
                out.write(f"{german}\t{frame}\t{english}\n")
            out.flush()
            done += len(batch)
            rate = done / (time.time() - started)
            print(f"  {done}/{len(missing)}, {rate:.0f} a second, {(len(missing) - done) / rate / 60:.0f} min left", flush=True)


def main() -> None:
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    lects = args or sorted(path.name for path in GLOSSARIES.iterdir() if path.is_dir())
    classes = ding_classes()
    tables = list(german_tables(lects))
    keyed = [[(row["gloss"].strip(), frame_of(row["gloss"].strip(), row.get("pos") or "", classes)) for row in rows]
             for _, _, _, rows in tables]
    cache = read_cache()
    if "--machine" in sys.argv:
        machine([key for keys in keyed for key in keys if len(key[0].split()) <= 8], cache)
    for (lect, path, fields, rows), keys in zip(tables, keyed):
        out = path.with_name(path.stem + ".de-en.tsv")
        columns = ["headword", "gloss", "gloss_lang", "pos"] + (["latin_etymon"] if "latin_etymon" in fields else [])
        written = 0
        with out.open("w", encoding="utf-8", newline="") as stream:
            stream.write("\t".join(columns) + "\n")
            for row, key in zip(rows, keys):
                english = tidy(cache.get(key, ""), key[1])
                if not english or english.lower() == key[0].lower():
                    continue
                values = [row["headword"], english, "en", row.get("pos") or ""]
                if "latin_etymon" in fields:
                    values.append(row.get("latin_etymon") or "")
                stream.write("\t".join(value.replace("\t", " ") for value in values) + "\n")
                written += 1
        print(f"{lect}/{out.name}: {written} of {len(rows)} German glosses in English")


if __name__ == "__main__":
    main()
