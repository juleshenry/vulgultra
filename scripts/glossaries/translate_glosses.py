#!/usr/bin/env python3
"""English glosses for the glossary tables glossed in a language that few Latin words have keys in, by
machine translation.

    .venv/bin/python3 -I scripts/glossaries/translate_glosses.py LANG [LECT ...]             the tables, from the cache
    PYTHON_WITH_CTRANSLATE2 -I scripts/glossaries/translate_glosses.py LANG --machine         fill the cache first
    .venv/bin/python3 -I scripts/glossaries/translate_glosses.py LANG --prune                 drop what no table uses

LANG is a gloss language below. A gloss is matched against a Latin word's senses in its own language, and
every Bible word has English senses but far fewer in German or Croatian: so the glosses are put into
English, once, and kept in a cache, data/sources/translations/{LANG}-en.{engine}.tsv (source, frame,
english), one machine translation per gloss. The models run locally with CTranslate2 (pip install
ctranslate2 sentencepiece); beam 4. --machine translates what is not in the cache yet.

    de  Argos Translate German-English 1.3 (an OPUS-MT transformer), data/sources/argos/translate-de_en-1_3.argosmodel
    hr  OPUS-MT Serbo-Croatian-English, transformer-big (Tatoeba Challenge, 2022-02-25), as Helsinki-NLP
        publishes it on Hugging Face: data/sources/opus-mt/opus-mt-tc-big-sh-en/
    it  OPUS-MT Italian-English, transformer-big (the same series), as the Marian zip OPUS-MT publishes:
        data/sources/opus-mt/ita-eng-opusTCv20210807+bt_transformer-big_2022-02-25.zip (Hugging Face's port of
        this one translates nothing: its vocabulary does not match its weights)
    fr  OPUS-MT French-English, transformer-big (Tatoeba Challenge, opusTCv20210807+bt, 2022-03-09), the Marian zip
    es  OPUS-MT Spanish-English (Tatoeba Challenge, opus+bt, 2021-04-30), the Marian zip
    pt  OPUS-MT Portuguese-English (Tatoeba Challenge, opus+bt, 2021-04-30), the Marian zip
    ca  OPUS-MT Catalan-English (Tatoeba Challenge, opus+bt, 2021-04-30), the Marian zip
    tr  OPUS-MT Turkish-English (Tatoeba Challenge, opus+bt, 2021-04-30), the Marian zip; a verb goes in as
        "gitmek istiyoruz." ("We want to go.")
    ro  OPUS-MT Romanian-English (Tatoeba Challenge opus+bt, 2021-04-30), the Marian zip:
        data/sources/opus-mt/ron-eng-opus+bt-2021-04-30.zip (the Romance-English one read semn "sin", veste
        "jacket", pepene verde "green pepper")
An OPUS-MT model is made a CTranslate2 model once (int8): the Hugging Face one into its ct2/ folder, which
needs pip install transformers torch; the zip into ita-eng-ct2/, which needs numpy and pyyaml.

A gloss of one word is put in a frame so the model reads it as the part of speech it is, and the frame is
taken off the English again:
    verb       "Wir wollen gehen."  -> "We want to go."  -> to go          (bare, a verb comes out a noun: Going)
    adjective  "sehr feucht"        -> "Very wet"        -> wet            (bare: Moisture)
    noun       "die Lache (Tümpel)" -> "the pool"        -> pool           (bare: Lagmires)
German: Ding (data/sources/ding/de-en.txt.gz) says which: {vt} {vi} {vr} a verb, {adj} an adjective, {m} {f}
{n} {pl} a noun and its gender; the table's own pos column decides first where it says verb or adj; the
whole gloss goes in. Romanian: a verb's gloss has its own particle ("a bate") and goes in bare, an
adjective in "foarte X". Croatian and Italian: the table's pos column decides ("Želimo pokazati.", "Vogliamo
andare." for a verb, "vrlo X", "molto X" for an adjective), and each comma's part goes in alone, the
English joined again with "; ". A bracketed note
goes into the frame with its word, as context. Longer glosses go in bare. Where the English does not keep
the frame's words, the whole English is kept.

Writes, beside each table, {table}.{LANG}-en.tsv (headword, gloss, gloss_lang en, pos, and latin_etymon if
the table has one): the same work, so the coverage count names it as the table it was made from and counts
the two as one witness. Its route there is "machine": a form only a translated gloss gives is kept when it
has the shape of the Latin word's family, and is firm only when some other source's own gloss gives it.
Tables set aside (.doubtful, -old. ...) are skipped. The {LANG}-en tables are rebuilt by this command
(sources.toml [[derived]]); the caches are kept in git.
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
SOURCES = ROOT / "data" / "sources"
DING = SOURCES / "ding" / "de-en.txt.gz"
SKIP = re.compile(r"\.doubtful|\.[a-z]{2,3}-en\.|-old\.|-charters\.|\.ladin-dolomitan\.|\.micura-de-ru\.|\.ipa\.|\.asjpcode\.")
ARTICLE = {"m": "der", "f": "die", "n": "das", "pl": "die"}
UNFRAME = {   # frame name → (English to take off, what is kept)
    "verb": (r"^we (?:want|wish|would like) to (.+?)\.?$", "to {}"),
    "adj": (r"^(?:very|really|extremely|much|highly|greatly|quite|so) (.+?)\.?$", "{}"),
    "der": (r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "die": (r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "das": (r"^(?:the|a|an) (.+?)\.?$", "{}"),
    "": (r"^(.+?)\.?$", "{}"),
}
LANGS = {
    "de": {"model": SOURCES / "argos" / "translate-de_en-1_3.argosmodel", "engine": "argos", "split": False,
           "frames": {"verb": "Wir wollen {}.", "adj": "sehr {}", "der": "der {}", "die": "die {}", "das": "das {}",
                      "": "{}"}},
    "hr": {"model": SOURCES / "opus-mt" / "opus-mt-tc-big-sh-en", "ct2": SOURCES / "opus-mt" / "opus-mt-tc-big-sh-en" / "ct2",
           "engine": "opus-mt", "split": True,
           "frames": {"verb": "Želimo {}.", "adj": "vrlo {}", "": "{}"}},
    "it": {"model": SOURCES / "opus-mt" / "ita-eng-opusTCv20210807+bt_transformer-big_2022-02-25.zip",
           "ct2": SOURCES / "opus-mt" / "ita-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "Vogliamo {}.", "adj": "molto {}", "": "{}"}},
    "fr": {"model": SOURCES / "opus-mt" / "fra-eng-opusTCv20210807+bt_transformer-big_2022-03-09.zip",
           "ct2": SOURCES / "opus-mt" / "fra-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "Nous voulons {}.", "adj": "très {}", "": "{}"}},
    "pt": {"model": SOURCES / "opus-mt" / "por-eng-opus+bt-2021-04-30.zip",
           "ct2": SOURCES / "opus-mt" / "por-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "Queremos {}.", "adj": "muito {}", "": "{}"}},
    "ca": {"model": SOURCES / "opus-mt" / "cat-eng-opus+bt-2021-04-30.zip",
           "ct2": SOURCES / "opus-mt" / "cat-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "Volem {}.", "adj": "molt {}", "": "{}"}},
    "tr": {"model": SOURCES / "opus-mt" / "tur-eng-opus+bt-2021-04-30.zip",
           "ct2": SOURCES / "opus-mt" / "tur-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "{} istiyoruz.", "adj": "çok {}", "": "{}"}},
    "es": {"model": SOURCES / "opus-mt" / "spa-eng-opus+bt-2021-04-30.zip",
           "ct2": SOURCES / "opus-mt" / "spa-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"verb": "Queremos {}.", "adj": "muy {}", "": "{}"}},
    "ro": {"model": SOURCES / "opus-mt" / "ron-eng-opus+bt-2021-04-30.zip",
           "ct2": SOURCES / "opus-mt" / "ron-eng-ct2", "engine": "opus-mt", "split": True,
           "frames": {"adj": "foarte {}", "": "{}"}},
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


def german_frame(gloss: str, pos: str, classes: dict[str, set[str]]) -> str:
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


INFINITIVE = {   # an infinitive's ending where the table says verb; where it says nothing
    "it": (r"(?:are|ere|ire|rre|arsi|ersi|irsi|rsi)$", r"(?:are|ire|arsi|ersi|irsi)$"),
    "fr": (r"(?:er|ir|re|oir)$", r"^(?:s')?.{2,}(?:er|ir|oir)$"),
    "es": (r"(?:ar|er|ir|arse|erse|irse|ír|írse)$", r"(?:ar|ir|arse|erse|irse|ír|írse)$"),
    "pt": (r"(?:ar|er|ir|or|ar-se|er-se|ir-se)$", r"(?:ar|ir|ar-se|er-se|ir-se)$"),
    "ca": (r"(?:ar|er|re|ir|ar-se|re's|ir-se)$", r"(?:ar|ir|ar-se|ir-se)$"),
    "tr": (r"(?:mak|mek)$", r"(?:mak|mek)$"),
}


def part_frame(language: str, part: str, pos: str) -> str:
    """The frame of one comma's part of a gloss cut at its commas: the table's pos says, and the
    infinitive's ending must agree (a table without pos: the ending alone, Italian -are -ire -rsi). A noun
    put in a verb's frame by its ending comes out a noun again ("Vogliamo mare." -> "We want sea.")."""
    core = re.sub(r"\s+", " ", re.sub(r"\([^()]*\)", " ", part)).strip()
    words = core.split()
    pos = ("verb" if re.match(r"(?:verb|v\b|v\.|vb|vt|vi|vr)", pos, re.I) else
           "adj" if re.match(r"(?:adj|agg|a\.|ag\.)", pos, re.I) else pos.strip())
    if language == "ro":   # a verb is glossed with its own particle, "a bate", and goes in bare
        return "adj" if pos == "adj" and len(words) == 1 else ""
    if language == "hr":
        if pos == "verb" and (len(words) == 1 or len(words) == 2 and words[1] == "se") and re.search(r"(?:ti|ći)$", words[0]):
            return "verb"
    else:
        if language == "fr" and len(words) == 2 and words[0] == "se":   # se laver
            words = words[1:]
        with_pos, alone = INFINITIVE[language]
        if len(words) == 1 and (pos == "verb" and re.search(with_pos, words[0]) or not pos and re.search(alone, words[0])):
            return "verb"
    if pos == "adj" and len(words) == 1:
        return "adj"
    return ""


def framed(language: str, source: str, frame: str) -> str:
    if language == "hr" and frame == "verb" and re.search(r"(?:ti|ći) se\b", source):
        return "Želimo se " + re.sub(r" se\b", "", source, count=1) + "."   # the clitic comes second
    if language == "fr" and frame == "verb" and re.match(r"s(?:e |')", source):
        return "Nous voulons nous " + re.sub(r"^s(?:e |')", "", source) + "."   # se laver: nous laver
    return LANGS[language]["frames"][frame].format(source)


def unframe(english: str, frame: str) -> str:
    pattern, shape = UNFRAME[frame]
    english = english.strip()
    match = re.match(pattern, english, re.I)
    if not match and frame == "verb":   # the word was no verb after all: "Vogliamo mare." -> "We want sea."
        match, shape = re.match(r"^we (?:want|wish|would like) (?:the |a |an )?(.+?)\.?$", english, re.I), "{}"
    text = shape.format(match.group(1)) if match else english.rstrip(".")
    if text[:1].isupper() and text[1:2].islower():
        text = text[0].lower() + text[1:]
    return text.strip()


def tidy(english: str, frame: str) -> str:
    """The cache's English as a gloss: what is left of a frame (a cache line written before unframe knew
    "much ...") taken off, and the end's punctuation."""
    english = english.strip().rstrip(",;:.!?").strip()
    if "⁇" in english:   # a letter the model does not know: nothing to read
        return ""
    if frame == "adj":
        english = re.sub(r"^(?:very|really|extremely|much|highly|greatly|quite|so) ", "", english, flags=re.I)
    if frame == "verb" and re.match(r"^we\b", english, re.I):
        return ""   # the model kept the frame and made no verb of it (fürio! → we want forio!)
    if frame == "verb":   # a reflexive's "se", "sich" put into English: to free ourselves
        english = re.sub(r"\s+(?:ourselves|each other)\b", "", english)
    return english


def parts(gloss: str) -> list[str]:
    """A gloss cut at its commas and semicolons, a bracket kept whole: "velika lokva (lokvetina), lokva"."""
    found, depth, current = [], 0, ""
    for char in gloss:
        depth += (char == "(") - (char == ")")
        if char in ",;" and depth <= 0:
            found.append(current.strip())
            current = ""
        else:
            current += char
    found.append(current.strip())
    return [part for part in found if part]


STRESS = str.maketrans("àèéìíòóùúâêîôû", "aeeiioouuaeiou")


def unstressed(part: str) -> str:
    """An Italian gloss with the stress marks old dictionaries print inside a word taken off (lùrido,
    elemòsina: lurido, elemosina); the model knows only the final accent of the standard (città, però)."""
    return re.sub(r"\w+", lambda word: word.group(0)[:-1].translate(STRESS) + word.group(0)[-1], part)


def lowered(part: str) -> str:
    """A capital that only starts the gloss off (Pellizzer: "Rovere", "Minaccioso") put down: the models
    read a lone capitalised word as a name."""
    return part[0].lower() + part[1:] if part[:1].isupper() and part[1:2].islower() else part


def tables_in(language: str, lects: list[str]):
    for lect in lects:
        for path in sorted((GLOSSARIES / lect).glob("*.tsv")):
            if SKIP.search(path.name):
                continue
            with path.open(encoding="utf-8") as stream:
                reader = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)
                fields = reader.fieldnames or []
                if "gloss_lang" not in fields:
                    continue
                rows = [row for row in reader if row.get("gloss_lang") == language and (row.get("gloss") or "").strip()]
            if rows:
                yield lect, path, fields, rows


def cache_path(language: str) -> Path:
    return SOURCES / "translations" / f"{language}-en.{LANGS[language]['engine']}.tsv"


def read_cache(language: str) -> dict[tuple[str, str], str]:
    path = cache_path(language)
    if not path.is_file():
        return {}
    cache = {}
    with path.open(encoding="utf-8") as stream:
        next(stream)
        for line in stream:
            source, frame, english = line.rstrip("\n").split("\t")
            cache[source, frame] = english
    return cache


def load(language: str, folder: str):
    """The model, ready: (translator, encode, decode)."""
    import ctranslate2
    import sentencepiece

    setting = LANGS[language]
    if setting["engine"] == "argos":
        with zipfile.ZipFile(setting["model"]) as archive:
            archive.extractall(folder)
        base = next(path.parent for path in Path(folder).rglob("sentencepiece.model"))
        pieces = sentencepiece.SentencePieceProcessor(model_file=str(base / "sentencepiece.model"))
        translator = ctranslate2.Translator(str(base / "model"), device="cpu", inter_threads=4, intra_threads=2)
        return translator, lambda text: pieces.encode(text, out_type=str), lambda tokens: pieces.decode(tokens)
    base, ct2 = setting["model"], setting["ct2"]
    if not (ct2 / "model.bin").is_file() and base.suffix == ".zip":   # Marian's own weights, as OPUS-MT zips them
        from ctranslate2.converters import OpusMTConverter
        with zipfile.ZipFile(base) as archive:
            archive.extractall(folder)
        OpusMTConverter(folder).convert(str(ct2), quantization="int8")
        for name in ("source.spm", "target.spm"):
            (ct2 / name).write_bytes((Path(folder) / name).read_bytes())
    elif not (ct2 / "model.bin").is_file():   # a Marian model as Helsinki-NLP gives it on Hugging Face
        from ctranslate2.converters import TransformersConverter
        TransformersConverter(str(base)).convert(str(ct2), quantization="int8")
    pieces = ct2 if (ct2 / "source.spm").is_file() else base
    source = sentencepiece.SentencePieceProcessor(model_file=str(pieces / "source.spm"))
    target = sentencepiece.SentencePieceProcessor(model_file=str(pieces / "target.spm"))
    translator = ctranslate2.Translator(str(ct2), device="cpu", inter_threads=4, intra_threads=2)
    return (translator, lambda text: source.encode(text, out_type=str) + ["</s>"],
            lambda tokens: target.decode([token for token in tokens if token != "</s>"]))


def machine(language: str, wanted: list[tuple[str, str]], cache: dict[tuple[str, str], str]) -> None:
    missing = sorted({key for key in wanted if key not in cache}, key=lambda key: len(key[0]))
    print(f"{len(missing)} glosses to translate")
    path = cache_path(language)
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.is_file()
    with tempfile.TemporaryDirectory() as folder, path.open("a", encoding="utf-8") as out:
        if new:
            out.write(("german" if language == "de" else "source") + "\tframe\tenglish\n")
        translator, encode, decode = load(language, folder)
        started, done = time.time(), 0
        for start in range(0, len(missing), 2048):
            batch = missing[start:start + 2048]
            texts = [framed(language, source, frame) for source, frame in batch]
            results = translator.translate_batch([encode(text) for text in texts], beam_size=4,
                                                 max_batch_size=64, max_decoding_length=48)
            for (source, frame), result in zip(batch, results):
                english = unframe(decode(result.hypotheses[0]), frame).replace("\t", " ")
                cache[source, frame] = english
                out.write(f"{source}\t{frame}\t{english}\n")
            out.flush()
            done += len(batch)
            rate = done / (time.time() - started)
            print(f"  {done}/{len(missing)}, {rate:.0f} a second, {(len(missing) - done) / rate / 60:.0f} min left", flush=True)


def main() -> None:
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if not args or args[0] not in LANGS:
        sys.exit(f"usage: translate_glosses.py {{{','.join(LANGS)}}} [LECT ...] [--machine]")
    language, lects = args[0], args[1:] or sorted(path.name for path in GLOSSARIES.iterdir() if path.is_dir())
    classes = ding_classes() if language == "de" else {}
    tables = list(tables_in(language, lects))

    def keys_of(row: dict[str, str]) -> list[tuple[str, str]]:
        gloss, pos = row["gloss"].strip(), row.get("pos") or ""
        if not LANGS[language]["split"]:
            return [(gloss, german_frame(gloss, pos, classes))]
        cut = [lowered(part) for part in parts(gloss)]
        if language == "it":
            cut = [unstressed(part) for part in cut]
        return [(part, part_frame(language, part, pos)) for part in cut]

    keyed = [[keys_of(row) for row in rows] for _, _, _, rows in tables]
    cache = read_cache(language)
    if "--prune" in sys.argv:   # keep only the lines the tables use now (a gloss since reworded, or unstressed)
        if args[1:]:
            sys.exit("--prune reads every lect's tables: give no lect")
        used = {key for keys in keyed for row_keys in keys for key in row_keys}
        kept = {key: english for key, english in cache.items() if key in used}
        path = cache_path(language)
        with path.open(encoding="utf-8") as stream:
            header = stream.readline()
        with path.open("w", encoding="utf-8") as out:
            out.write(header)
            out.writelines(f"{source}\t{frame}\t{english}\n" for (source, frame), english in kept.items())
        print(f"{path.name}: {len(cache) - len(kept)} of {len(cache)} lines dropped")
        cache = kept
    if "--machine" in sys.argv:
        machine(language, [key for keys in keyed for row_keys in keys for key in row_keys
                           if len(key[0].split()) <= 8], cache)
    for (lect, path, fields, rows), keys in zip(tables, keyed):
        out = path.with_name(f"{path.stem}.{language}-en.tsv")
        columns = ["headword", "gloss", "gloss_lang", "pos"] + (["latin_etymon"] if "latin_etymon" in fields else [])
        written = 0
        with out.open("w", encoding="utf-8", newline="") as stream:
            stream.write("\t".join(columns) + "\n")
            for row, row_keys in zip(rows, keys):
                english = [tidy(cache.get(key, ""), key[1]) for key in row_keys]
                english = list(dict.fromkeys(text for text, key in zip(english, row_keys)
                                             if text and text.lower() != key[0].lower()))
                if not english:
                    continue
                values = [row["headword"], "; ".join(english), "en", row.get("pos") or ""]
                if "latin_etymon" in fields:
                    values.append(row.get("latin_etymon") or "")
                stream.write("\t".join(value.replace("\t", " ") for value in values) + "\n")
                written += 1
        print(f"{lect}/{out.name}: {written} of {len(rows)} glosses in English")


if __name__ == "__main__":
    main()
