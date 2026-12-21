#!/usr/bin/env python3
"""The words the daughters' sound norms are measured on, transcribed.

The 213 test meanings are too few to say what a language sounds like, so the
sample is those plus every meaning of the Bible's word list that
``scripts/bible_slice.py`` can fill in at least half of the lects (forms two
sources or a strong route give; one row a meaning). It returns, for every lect
and meaning, the forms as sequences of sounds, read by the transcriber prep
uses (``vulgultra.g2p.transcribe_and_repair``).

The test meanings' forms were spelled by hand in one spelling a lect. The
pool's come from many dictionaries, so they are brought to that spelling first:

- ``RESPELL``: a source's letter for a sound the lect's own spelling writes
  otherwise (Cunia's Aromanian ã is ă, not a nasal; Pellizzer's Istriot ʃ is
  the voiced s; Venetian ł is l);
- a letter of a philologist's notation (ḱ, š, χ: Meyer-Lübke, DÉRom) that the
  lect's hand-spelled forms do not use: the form is left out;
- a form the transcriber refuses is tried again without its accents (dictionary
  stress marks: ruq *galínă*), then left out;
- ``SEGMENTS``: letters the transcriber lets through as if they were IPA, with their sound;
  a reading with any other such letter (``UNREAD``) counts as refused.

The voices (espeak-ng) read a lect's words in one run of the program, not one
run a word (the readings are the same), and readings are kept in
``data/experiments/sound_sample_cache.json`` until the transcriber changes.
"""

from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vulgultra.phonology_constants import ESPEAK_VOICES  # noqa: E402
from vulgultra.romance_swadesh import concepts as test_meanings  # noqa: E402

GRID = ROOT / "data" / "experiments" / "sound_sample_grid.json"
CACHE = ROOT / "data" / "experiments" / "sound_sample_cache.json"
POOL = ROOT / "data" / "bible" / "lexicon" / "forms"
READER = ("g2p.py", "phonology.py", "phonology_constants.py")
MIN_LECTS = 18

_BREVE = [("i\u032f", "i"), ("u\u032f", "u"), ("e\u032f", "e"), ("o\u032f", "o")]
_BALKAN = [("ľ", "lj"), ("ń", "nj"), ("ḑ", "dz"), ("ŭ$", ""), ("ĭ$", "")]
RESPELL: dict[str, list[tuple[str, str]]] = {
    "rup": [("ã", "ă"), *_BALKAN, *_BREVE],
    "ruq": [("ǫ", "o"), *_BALKAN, *_BREVE],
    "ruo": [("i\u032f", "j"), ("u\u032f", "u")],
    "dlm": _BREVE,
    "ist": [("[ʃſ]", "z")],
    "vec": [("[łƚļ]", "l"), ("đ", "d"), ("^ç", "s")],
    "lad": [("dh", "d"), ("ḥ", "h")],
    "rm": [("x", "ks"), ("ñ", "gn")],
    "fur": [("ñ", "gn")],
    "lmo": [("ñ", "gn")],
    "rgn": [("ṅ", "n"), ("ṡ", "ș"), ("ż", "ẓ")],
    "gsc": [("ẹ", "e")],
    "scn": [("ḍḍ", "dd"), ("^[’']", "")],
    "gallo": [("ë$", "e")],
    "nrf": [("[’']", "")],
}
SEGMENTS = {"ü": "y", "ö": "ø", "ä": "ɛ", "i̯": "j", "u̯": "w", "e̯": "j", "o̯": "w", "ĕ": "e", "e̥": "e"}
SEGMENTS = {unicodedata.normalize("NFD", k): v for k, v in SEGMENTS.items()}
UNREAD = {unicodedata.normalize("NFD", ch) for ch in ("ï", "ë", "ÿ", "ă", "ĭ", "ŭ", "q")}
RULES = "3"  # raise when _read changes: the cached readings are then made anew
# A letter of a phonetic notation, not of a spelling, unless the lect's own test forms use it.
NOTATION = set("ḱǵǧğšžčǯśźćđδθχŋəɔɛʒʃḍḫæœøǫọẹęłƚåḷṭṣṛ")
# An article or preposition written on: lʼêgalité, all’oppostu.
CLITIC = re.compile(r"^(?:l|d|s|all|dall|dell|nell|un|qu|c)[’']", re.I)
# What a dictionary puts on a vowel for stress, length or quality. The breve stays: ă is a letter;
# so do the circumflexes of the Balkan lects, whose â and î are letters too.
_MARKS = {"\u0300", "\u0301", "\u0302", "\u0304", "\u0308"}
_BALKAN_LECTS = {"ro", "rup", "ruq", "ruo"}


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def own_letters() -> dict[str, set[str]]:
    """The letters of each lect's hand-spelled test forms."""
    out: dict[str, set[str]] = collections.defaultdict(set)
    for row in test_meanings():
        for lang, form in row.items():
            if isinstance(form, str):
                out[lang].update(_nfc(form.lower()))
    return out


def lect_spelling(form: str, lang: str, letters: set[str]) -> str | None:
    """A pool form in the lect's own spelling; None if it is not a spelling of a word."""
    form = _nfc(form.strip().lower())
    if CLITIC.match(form) or not form or any(unicodedata.category(ch) == "Cc" for ch in form):
        return None
    for source, own in RESPELL.get(lang, ()):
        form = re.sub(source, own, form)
    if any(ch in NOTATION and ch not in letters for ch in form):
        return None
    if any(ch.isalpha() and "LATIN" not in unicodedata.name(ch, "LATIN") for ch in form):
        return None
    return form


def bare(form: str, lang: str) -> str:
    """The form without accents; ç, ş, ț, ă and the like stay."""
    marks = _MARKS - {"\u0302"} if lang in _BALKAN_LECTS else _MARKS
    return _nfc("".join(ch for ch in unicodedata.normalize("NFD", form) if ch not in marks))


def _voices_ahead(lang: str, words: list[tuple[str, str]]) -> None:
    """Have the lect's voice read all the words in one run; the transcriber then finds them read.
    If the voice does not give one line a word, each word is read on its own as before."""
    from vulgultra import phonology
    voice = ESPEAK_VOICES.get(lang)
    program = phonology._espeak()
    if not voice or not program:
        return
    one_by_one = phonology._espeak_ipa
    texts = list(dict.fromkeys(
        phonology.respelled(_nfc(w.lower().strip()), lang, pos)
        for form, pos in words for w in (form, bare(form, lang))))
    texts = [t for t in texts if len(t) > 1 and not re.search(r"[\s⟨]", t)]
    read = subprocess.run([program, "-q", "--ipa", "-v", voice, "--stdin"], input="\n\n".join(texts) + "\n",
                          capture_output=True, text=True, timeout=120).stdout
    lines = [line.strip() for line in read.split("\n") if line.strip()]
    ready = dict(zip(texts, lines)) if len(lines) == len(texts) else {}
    phonology._espeak_ipa = lambda text, v: ready.get(text) if v == voice and text in ready else one_by_one(text, v)


def _read(task: tuple[str, list[tuple[str, str]]]) -> list[tuple[str, list[str] | None]]:
    from vulgultra.g2p import transcribe_and_repair
    lang, words = task
    _voices_ahead(lang, words)
    out = []
    for form, pos in words:
        seq = None
        for attempt in dict.fromkeys((form, bare(form, lang))):
            try:
                read = transcribe_and_repair(attempt, lang, pos)[1]
                if UNREAD.isdisjoint(unicodedata.normalize("NFD", p) for p in read):
                    seq = read
                    break
            except Exception:
                continue
        out.append((f"{lang}|{pos}|{form}", list(seq) if seq else None))
    return out


def read_all(wanted: set[tuple[str, str, str]], jobs: int | None = None) -> dict[str, list[str] | None]:
    """(lect, part of speech, form) → sounds, from the cache where it has them."""
    stamp = hashlib.sha256(RULES.encode() + b"".join((ROOT / "vulgultra" / name).read_bytes()
                                                     for name in READER)).hexdigest()
    cache: dict[str, list[str] | None] = {}
    if CACHE.is_file():
        saved = json.loads(CACHE.read_text(encoding="utf-8"))
        cache = saved["readings"] if saved.get("reader") == stamp else {}
    todo: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    for lang, pos, form in sorted(wanted):
        if f"{lang}|{pos}|{form}" not in cache:
            todo[lang].append((form, pos))
    # Every task is one lect: the largest first, so no core is left with a big one at the end.
    tasks = sorted(todo.items(), key=lambda kv: (kv[0] not in ESPEAK_VOICES, -len(kv[1])))
    if tasks:
        print(f"Reading {sum(len(w) for _, w in tasks):,} forms aloud...", flush=True)
        with ProcessPoolExecutor(jobs or max(1, (os.cpu_count() or 4) - 1)) as pool:
            for done in pool.map(_read, tasks):
                cache.update(done)
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"reader": stamp, "readings": cache}, ensure_ascii=False), encoding="utf-8")
    return cache


def bible_rows(path: Path = GRID) -> list[dict]:
    """The Bible meanings, sliced anew when the pool is newer than the slice."""
    newest = max((p.stat().st_mtime for p in POOL.glob("*.tsv")), default=0)
    if not path.is_file() or path.stat().st_mtime < newest:
        script = ROOT / "scripts" / "bible_slice.py"
        if not newest or not script.is_file():
            raise SystemExit(f"{path} is missing, and {script.name} or {POOL} to make it from; "
                             "run scripts/bible_coverage.py first, or use --sample test")
        subprocess.run([sys.executable, str(script), "--top", "99999", "--min-lects", str(MIN_LECTS),
                        "--output", str(path)], check=True)
    return json.loads(path.read_text(encoding="utf-8"))["concepts"]


def load(langs: list[str], sample: str = "lexicon", jobs: int | None = None):
    """→ grid[meaning][lect] = sound sequences, words[meaning][lect] = their spellings, the ids of
    the test meanings, and how many pool forms each lect had left out."""
    letters = own_letters()
    cells: dict[str, dict[str, list[str]]] = {}
    pos_of: dict[str, str] = {}
    for row in test_meanings():
        pos_of[row["id"]] = row["pos"]
        cells[row["id"]] = {lang: [_nfc(row[lang].strip())] for lang in langs if row[lang].strip()}
    tests = set(cells)
    left_out: collections.Counter = collections.Counter()
    if sample == "lexicon":
        for row in bible_rows():
            pos_of[row["id"]] = row["pos"]
            cells[row["id"]] = {}
            for lang in langs:
                forms = [lect_spelling(f["form"], lang, letters[lang]) for f in row["forms"].get(lang, [])]
                left_out[lang] += forms.count(None)
                if any(forms):
                    cells[row["id"]][lang] = list(dict.fromkeys(f for f in forms if f))
    readings = read_all({(lang, pos_of[cid], form) for cid, row in cells.items()
                         for lang, forms in row.items() for form in forms}, jobs)
    grid: dict[str, dict[str, list[list[str]]]] = {}
    words: dict[str, dict[str, list[str]]] = {}
    for cid, row in cells.items():
        for lang, forms in row.items():
            seen: dict[tuple[str, ...], str] = {}
            for form in forms:
                seq = readings[f"{lang}|{pos_of[cid]}|{form}"]
                if seq is None:
                    left_out[lang] += 1
                    continue
                seen.setdefault(tuple(SEGMENTS.get(p, p) for p in seq), form)
            if seen:
                grid.setdefault(cid, {})[lang] = [list(s) for s in seen]
                words.setdefault(cid, {})[lang] = list(seen.values())
    return grid, words, tests, left_out
