"""
vulgultra.phonology — IPA, repair, syllabify, orthography (grammar.tex).

Repair runs before scoring. Geminates and Latin sC onsets are legal.
Syllable count = vowel nuclei. Glides are consonants.
"""

from __future__ import annotations

import re
import functools
import shutil
import subprocess
import unicodedata
from typing import Optional

import epitran
import panphon
from panphon.featuretable import FeatureTable
from vulgultra.phonology_constants import (
    BACKEND_LEFTOVERS, BACKEND_NATIVE_LETTERS, BACKEND_RESPELL, BACKEND_TYPOS, ESPEAK_NOTATION,
    ESPEAK_VOICES, FRONT_VOWELS, GLIDE_ALONE, GLIDE_OF, HIATUS, IPA_TO_ORTHO, LANG_CODES, LECT_MERGES, ORTHO_TO_IPA,
    RESPELL, RHOTICS, RULES, RULES_AFTER, SEGMENT_MERGES, VOWEL_LETTERS, WRITTEN, WRITTEN_NASAL,
)

# ---------------------------------------------------------------------------
# Corpus-derived phone inventory
# ---------------------------------------------------------------------------

# These mutable sets are populated from IPA transcriptions of the forms in the
# active grid. They are working indexes, not a predefined Vulgultra inventory.
CONSONANTS: set[str] = set()
VOWELS: set[str] = set()
PHONEME_INVENTORY: set[str] = set()
ONSET2: set[str] = set()
OBSTRUENTS: set[str] = set()
S_LIKE: set[str] = set()
SONORANTS: set[str] = set()
LEGAL_SINGLE_CODAS: set[str] = CONSONANTS
LEGAL_CODAS: set[str] = CONSONANTS
VOWELS_EXPANDED: set[str] = set()

_FEATURES = FeatureTable()
_FEATURE_INDEX = {name: i for i, name in enumerate(_FEATURES.names)}


@functools.lru_cache(maxsize=None)
def _segment_features(segment: str) -> dict[str, str]:
    vector = _FEATURES.segment_to_vector(segment)
    if not vector:
        return {}
    return dict(zip(_FEATURES.names, vector))


def is_vowel(segment: str) -> bool:
    """Use PanPhon syllabicity/consonant features, not a hand-set phone list."""
    features = _segment_features(segment)
    return features.get("syl") == "+" and features.get("cons") == "-"


def is_consonant(segment: str) -> bool:
    features = _segment_features(segment)
    return features.get("cons") == "+" or not is_vowel(segment)


def _is_sonorant(segment: str) -> bool:
    return _segment_features(segment).get("son") == "+"


def _is_obstruent(segment: str) -> bool:
    features = _segment_features(segment)
    return features.get("cons") == "+" and features.get("son") == "-"


def _is_s_like(segment: str) -> bool:
    features = _segment_features(segment)
    return features.get("strid") == "+" and features.get("cont") == "+"


def _is_onset2(segment: str) -> bool:
    features = _segment_features(segment)
    return (
        segment in RHOTICS
        or (features.get("cons") == "-" and features.get("syl") == "-")
        or features.get("lat") == "+"
        or (features.get("son") == "+" and features.get("cont") == "+"
            and features.get("cor") == "+")
    )


def configure_inventory(segments: set[str] | list[str] | tuple[str, ...]) -> None:
    """Index the segments actually found in the active Romance grid."""
    observed = set(segments)
    vowels = {p for p in observed if is_vowel(p)}
    consonants = observed - vowels
    for target, values in (
        (PHONEME_INVENTORY, observed),
        (VOWELS, vowels),
        (CONSONANTS, consonants),
        (SONORANTS, {p for p in consonants if _is_sonorant(p)}),
        (OBSTRUENTS, {p for p in consonants if _is_obstruent(p)}),
        (S_LIKE, {p for p in consonants if _is_s_like(p)}),
        (ONSET2, {p for p in consonants if _is_onset2(p)}),
    ):
        target.clear()
        target.update(values)

# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# G2P engines (lazily initialized)
# ---------------------------------------------------------------------------

_g2p_cache: dict[str, epitran.Epitran] = {}

def _get_g2p(lang: str) -> epitran.Epitran:
    """Get or create an epitran G2P engine for a language."""
    if lang not in _g2p_cache:
        code = LANG_CODES.get(lang)
        if code is None:
            raise ValueError(f"Unsupported language: {lang}")
        _g2p_cache[lang] = epitran.Epitran(code)
    return _g2p_cache[lang]


@functools.cache
def _espeak() -> str | None:
    return shutil.which("espeak-ng")


def _espeak_ipa(text: str, voice: str) -> str | None:
    try:
        return subprocess.run([_espeak(), "-q", "--ipa", "-v", voice, "--", text],
                              capture_output=True, text=True, timeout=20).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _one_sound(reading: str) -> bool:
    letters = [ch for ch in unicodedata.normalize("NFD", reading)
               if ch not in "ˈˌː" and not unicodedata.combining(ch)]
    return len(letters) == 1


def _lone_letter(word: str, voice: str) -> str | None:
    """A one-letter word. Given a letter alone, espeak-ng may say the letter's
    name: Portuguese é comes back as *e agudo*, Aragonese y as *ye*, l as *ele*.
    In a phrase it reads the word. An unaccented one is a function word and is
    read before a carrier word, unstressed (Portuguese o is [u], e is [i]); an
    accented one is read alone first. A reading of more than one sound is a
    name, and is refused."""
    carried = _espeak_ipa(f"{word} tata", voice)
    in_phrase = carried.split(" ")[0] if carried and " " in carried else None
    alone = _espeak_ipa(word, voice)
    accented = unicodedata.normalize("NFD", word) != word
    for reading in ((alone, in_phrase) if accented else (in_phrase, alone)):
        if reading and _one_sound(reading):
            return reading
    return None


@functools.cache
def espeak_reading(word: str, lang: str) -> str | None:
    """The word as espeak-ng reads it, in the grid's notation; None if it cannot."""
    voice = ESPEAK_VOICES.get(lang)
    if not voice or not _espeak():
        return None
    spoken = _lone_letter(word, voice) if len(word) == 1 else _espeak_ipa(word, voice)
    # A word the voice takes for another language comes back as (en)…(fr).
    if not spoken or "(" in spoken or " " in spoken:
        return None
    ipa = unicodedata.normalize("NFD", spoken)
    for pattern, replacement in ESPEAK_NOTATION[voice]:
        ipa = re.sub(pattern, replacement, ipa)
    return ipa


@functools.cache
def _stressed_reading(word: str, lang: str) -> str | None:
    """espeak_reading with the voice's primary stress marks kept (ˈ, just before
    the stressed vowel); None if keeping them changes what a notation rule does."""
    voice = ESPEAK_VOICES.get(lang)
    if not voice or not _espeak() or len(word) == 1:
        return None
    spoken = _espeak_ipa(word, voice)
    if not spoken or "(" in spoken or " " in spoken:
        return None
    ipa = unicodedata.normalize("NFD", spoken)
    for pattern, replacement in ESPEAK_NOTATION[voice]:
        if pattern == r"[ˈˌː\-]":
            pattern = r"[ˌː\-]"
        ipa = re.sub(pattern, replacement, ipa)
    plain = espeak_reading(word, lang)
    return ipa if plain is not None and ipa.replace("ˈ", "") == plain else None


def stressed_segments(word: str, lang: str, pos: str = "") -> frozenset[int] | None:
    """Indices, in the segment sequence ``word_to_ipa`` then ``ipa_to_vulgultra``
    give, of the vowels the voice stresses; None if the word is not read by a
    voice (a rule reader or the backend), whose readings carry no stress."""
    word = unicodedata.normalize("NFC", word.lower().strip())
    reading = respelled(word, lang, pos)
    if "⟨" in reading or rule_reading(reading, lang) is not None:
        return None
    marked = _stressed_reading(reading, lang)
    if marked is None:
        return None
    out = set()
    for k, ch in enumerate(marked):
        if ch == "ˈ":
            out.add(len(ipa_to_vulgultra(marked[:k].replace("ˈ", ""), lang)))
    return frozenset(out)


def respelled(word: str, lang: str, pos: str = "") -> str:
    """The word with the lect's own spellings rewritten for its reader."""
    for written, reading in RESPELL.get(f"{lang}:{pos}", RESPELL.get(lang, ())):
        word = re.sub(written, reading, word)
    return word


_RULES = {lang: tuple((re.compile(pattern), sound) for pattern, sound in rules) for lang, rules in RULES.items()}


def rule_reading(word: str, lang: str) -> str | None:
    """The word read letter by letter with the lect's own rules; None if it has none."""
    rules = _RULES.get(lang)
    if rules is None:
        return None
    sounds: list[str] = []
    at = 0
    while at < len(word):
        for pattern, sound in rules:
            match = pattern.match(word, at)
            if match and match.end() > at:
                sounds.append(match.expand(sound))
                at = match.end()
                break
        else:
            sounds.append(word[at])  # a letter no rule knows is left, and rejected downstream
            at += 1
    ipa = "".join(sounds)
    for pattern, sound in RULES_AFTER.get(lang, ()):
        ipa = re.sub(pattern, sound, ipa)
    return unicodedata.normalize("NFD", ipa)


_KEPT_SOUND = re.compile("⟨([^⟩]*)⟩")
_HIATUS_VOWEL = {"í": "i", "ì": "i", "ï": "i", "ú": "u", "ù": "u"}
_VOWEL_LETTER = "[aeiouyàáâãäèéêëìíîïòóôõöùúûüăâ]"
_ACCENTED_HIATUS = re.compile(f"(?<={_VOWEL_LETTER})[íìïúù]|[íìïúù](?={_VOWEL_LETTER})")


def word_to_ipa(word: str, lang: str, pos: str = "") -> str:
    """Convert an orthographic word to IPA: by the lect's own rules, a voice, or the Epitran backend."""
    word = unicodedata.normalize("NFC", word.lower().strip())
    reading = respelled(word, lang, pos)
    spoken = rule_reading(reading, lang) or (None if "⟨" in reading else espeak_reading(reading, lang))
    if spoken is not None:
        return spoken
    for written, sound in BACKEND_RESPELL.get(LANG_CODES.get(lang, ""), ()):
        reading = re.sub(written, sound, reading)
    # An accented i or u next to a vowel is a syllable of its own (Asturian ríu,
    # día); a borrowed backend would make it a glide, so it is kept as a sound.
    reading = _ACCENTED_HIATUS.sub(lambda m: f"⟨{_HIATUS_VOWEL[m.group(0)]}⟩", reading)
    # A sound the respelling already gives stands in the word as a private
    # character while the backend reads the letters around it.
    sounds: list[str] = []

    def keep(match: re.Match[str]) -> str:
        sounds.append(match.group(1))
        return chr(0xE000 + len(sounds) - 1)

    ipa = _get_g2p(lang).transliterate(_KEPT_SOUND.sub(keep, reading))
    letters, native_table = BACKEND_NATIVE_LETTERS.get(lang, ("", lang))
    ipa = read_leftovers(ipa, native_table if any(ch in letters for ch in word) else lang)
    for i, sound in enumerate(sounds):
        ipa = ipa.replace(chr(0xE000 + i), unicodedata.normalize("NFD", sound))
    return ipa


def _leftover_reader(table: dict[str, str]) -> tuple[re.Pattern[str], dict[str, str]]:
    """One pass, longest first: a reading is never re-read as a leftover."""
    readings = {unicodedata.normalize("NFD", left): reading for left, reading in table.items()}
    longest_first = sorted(readings, key=len, reverse=True)
    return re.compile("|".join(map(re.escape, longest_first))), readings


_LEFTOVERS = {lang: _leftover_reader(table) for lang, table in BACKEND_LEFTOVERS.items()}


def read_leftovers(ipa: str, lang: str | None) -> str:
    """Finish what a borrowed backend left untranscribed for this lect."""
    ipa = unicodedata.normalize("NFD", ipa)
    if lang in _LEFTOVERS:
        pattern, readings = _LEFTOVERS[lang]
        ipa = pattern.sub(lambda match: readings[match.group()], ipa)
    for slip, fixed in BACKEND_TYPOS:
        ipa = ipa.replace(slip, fixed)
    return ipa


def unknown_segments(phoneme_seq: list[str]) -> list[str]:
    """Segments PanPhon has no features for: letters that are not IPA.

    A stray diacritic is reported with the letter it sits on.
    """
    unknown: list[str] = []
    for i, segment in enumerate(phoneme_seq):
        if _FEATURES.seg_known(segment):
            continue
        stray_mark = i > 0 and all(unicodedata.combining(ch) for ch in segment)
        unknown.append(phoneme_seq[i - 1] + segment if stray_mark else segment)
    return unknown


# ---------------------------------------------------------------------------
# IPA → Vulgultra phoneme sequence
# ---------------------------------------------------------------------------

# Regex for length mark
_LENGTH_RE = re.compile(r"ː")

# Stress marks to strip
_STRESS_RE = re.compile(r"[ˈˌ]")

# Syllable boundary
_SYLLABLE_BOUNDARY_RE = re.compile(r"[.\-]")


def _normalize_ipa(ipa: str) -> str:
    """Normalize IPA string before tokenization."""
    ipa = unicodedata.normalize("NFC", ipa)
    # Strip stress marks
    ipa = _STRESS_RE.sub("", ipa)
    # Strip syllable boundaries
    ipa = _SYLLABLE_BOUNDARY_RE.sub("", ipa)
    # Strip phonetic length; segment identity and quality remain intact.
    ipa = _LENGTH_RE.sub("", ipa)
    return ipa


def tokenize_ipa(ipa: str) -> list[str]:
    """
    Segment IPA with PanPhon's full IPA segment inventory. No Vulgultra
    phoneme list controls which source segments can enter the candidate pool.
    """
    return [segment for segment in _FEATURES.segs_safe(_normalize_ipa(ipa)) if segment.strip()]


def _decomposed(table: dict[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    return {unicodedata.normalize("NFD", segment): target for segment, target in table.items()}


_SEGMENT_MERGES = _decomposed(SEGMENT_MERGES)
_LECT_MERGES = {lang: _decomposed(table) for lang, table in LECT_MERGES.items()}


def adapt_to_vulgultra(ipa_tokens: list[str], lang: str | None = None) -> list[str]:
    """
    Apply the merges listed in grammar.tex §2.4 and nothing else. Every other
    segment stays as transcribed: there is no target inventory to collapse to.
    """
    merges = {**_SEGMENT_MERGES, **_LECT_MERGES.get(lang or "", {})}
    return [out for segment in ipa_tokens for out in merges.get(segment, (segment,))]


def overlay_spelling_contrasts(word: str, phonemes: list[str]) -> list[str]:
    """Keep /v/ when the source *spells* v.

    Spanish and Catalan G2P merge v→b (Iberian phonology). Vulgultra has both
    /b/ and /v/; inventory is not being minimized. Trust the letter.
    """
    import unicodedata
    letters = unicodedata.normalize("NFKD", word.lower())
    letters = [c for c in letters if c.isalpha() and c not in "h"]
    out = list(phonemes)
    li = 0
    for i, p in enumerate(out):
        if not is_consonant(p):
            continue
        while li < len(letters) and letters[li] in "aeiou":
            li += 1
        if li >= len(letters):
            break
        letter = letters[li]
        li += 1
        if p == "b" and letter == "v":
            out[i] = "v"
    return out


def ipa_to_vulgultra(ipa: str, lang: str | None = None) -> list[str]:
    """Full pipeline: raw IPA string → list of Vulgultra phonemes."""
    tokens = tokenize_ipa(ipa)
    return adapt_to_vulgultra(tokens, lang)


def word_to_vulgultra(word: str, lang: str) -> list[str]:
    """Convert orthographic word → Vulgultra phoneme sequence."""
    ipa = word_to_ipa(word, lang)
    return overlay_spelling_contrasts(word, ipa_to_vulgultra(ipa, lang))


# ---------------------------------------------------------------------------
# Phoneme extraction (replacement for broken set(list(word)))
# ---------------------------------------------------------------------------

def extract_phonemes(phoneme_seq: list[str]) -> set[str]:
    """Return every distinct segment carried by the candidate sequence."""
    return set(phoneme_seq)


# ---------------------------------------------------------------------------
# Syllable counting (IPA-based, not orthographic)
# ---------------------------------------------------------------------------

def count_syllables(phoneme_seq: list[str]) -> int:
    """
    Count syllables in a Vulgultra phoneme sequence.
    Each vowel nucleus = 1 syllable. Glides /j w/ are consonants, so
    /fwe/ and /aj/ are still 1σ.
    """
    return max(1, sum(1 for p in phoneme_seq if is_vowel(p)))


def last_syllable(phoneme_seq: list[str]) -> list[str]:
    """Final syllable only — used to force 1σ endings."""
    syls = syllabify(phoneme_seq)
    return syls[-1] if syls else list(phoneme_seq)


# ---------------------------------------------------------------------------
# Phonotactic validation (grammar.tex §2.2)
# ---------------------------------------------------------------------------

def legal_onset_cluster(c1: str, c2: str) -> bool:
    """Reverse-VL onsets: obstruent+liquid/glide, sonorant+glide, s/ʃ+C."""
    if _is_onset2(c2) and (_is_obstruent(c1) or _is_sonorant(c1) or _is_s_like(c1)):
        return True
    if _is_s_like(c1) and c1 != c2:
        return True
    return False


def _is_liquid(segment: str) -> bool:
    return segment in RHOTICS or _segment_features(segment).get("lat") == "+"


def _is_glide(segment: str) -> bool:
    features = _segment_features(segment)
    return features.get("cons") == "-" and features.get("syl") == "-" and features.get("son") == "+"


def legal_onset_triple(c1: str, c2: str, c3: str) -> bool:
    """s + a legal cluster (Latin stra), or obstruent + liquid + glide, which
    the daughters' diphthongs made: Spanish grueso, French trois and pluie,
    Romanian ploaie, Romansh plievgia. Without the second, only f passed
    (froid), by being s-like, and grueso was repaired to gerweso."""
    if _is_s_like(c1) and legal_onset_cluster(c2, c3):
        return True
    return _is_obstruent(c1) and _is_liquid(c2) and _is_glide(c3)


def legal_coda_cluster(c1: str, c2: str) -> bool:
    if _is_sonorant(c1):
        return True
    if _is_s_like(c1) and _is_obstruent(c2):
        return True
    return False


def syllabify(phoneme_seq: list[str]) -> list[list[str]]:
    """
    Maximal onset, with Latin sC onsets legal (reverse of Western prothesis).
    Returns list of syllables, each a list of phonemes.
    """
    if not phoneme_seq:
        return []

    vowel_positions = [i for i, p in enumerate(phoneme_seq) if is_vowel(p)]
    if not vowel_positions:
        return [phoneme_seq]

    syllables: list[list[str]] = []
    for si, vi in enumerate(vowel_positions):
        if si == 0:
            start = 0
        else:
            prev_vi = vowel_positions[si - 1]
            interlude_start = prev_vi + 1
            interlude_end = vi
            interlude = phoneme_seq[interlude_start:interlude_end]

            if len(interlude) == 0:
                start = vi
            elif len(interlude) == 1:
                start = interlude_start
            elif len(interlude) == 2:
                c1, c2 = interlude
                if legal_onset_cluster(c1, c2):
                    start = interlude_start
                else:
                    start = interlude_start + 1
                    syllables[-1].append(phoneme_seq[interlude_start])
            else:
                if len(interlude) >= 3 and legal_onset_triple(
                    interlude[-3], interlude[-2], interlude[-1]
                ):
                    start = interlude_end - 3
                    syllables[-1].extend(phoneme_seq[interlude_start:start])
                elif legal_onset_cluster(interlude[-2], interlude[-1]):
                    start = interlude_end - 2
                    syllables[-1].extend(phoneme_seq[interlude_start:start])
                else:
                    start = interlude_end - 1
                    syllables[-1].extend(phoneme_seq[interlude_start:start])

        end = vi + 1
        syllables.append(phoneme_seq[start:end])

    last_vi = vowel_positions[-1]
    trailing = phoneme_seq[last_vi + 1:]
    if trailing and syllables:
        syllables[-1].extend(trailing)

    return syllables


def _classify_phoneme(p: str) -> str:
    """Classify a phoneme as 'C' (consonant) or 'V' (vowel)."""
    if is_vowel(p):
        return "V"
    return "C"


def count_violations(phoneme_seq: list[str]) -> int:
    """
    Structural phonotactics after repair. Geminates are legal (Italo-Romance
    / Sardinian). Hiatus is repaired before scoring, not fined here.
    """
    violations = 0
    syls = syllabify(phoneme_seq)

    for syl in syls:
        cv = [_classify_phoneme(p) for p in syl]
        try:
            nuc_idx = cv.index("V")
        except ValueError:
            violations += 1
            continue

        onset = syl[:nuc_idx]
        coda = syl[nuc_idx + 1:]

        if len(coda) > 2:
            violations += len(coda) - 2
        if len(coda) == 2 and not legal_coda_cluster(coda[0], coda[1]):
            violations += 1

        if len(onset) > 3:
            violations += len(onset) - 3
        elif len(onset) == 3:
            if not legal_onset_triple(onset[0], onset[1], onset[2]):
                violations += 1
        elif len(onset) == 2:
            if not legal_onset_cluster(onset[0], onset[1]):
                violations += 1

    return violations


def repair(phoneme_seq: list[str], stressed: frozenset[int] | None = None,
           keep_high: frozenset[int] = frozenset()) -> list[str]:
    """Repair-or-keep. Prefer operations that do not add a syllable.

    Order (reverse Vulgar Latin, then shorten):
      1. i/u next to a vowel → glide: rising before a vowel (acqua /akkua/ →
         /akkwa/), falling after one (-ais /ais/ → /ajs/, -eu → /ew/)
      2. collapse identical vowels (cîine /t͡ʃiine/ → /t͡ʃine/)
      3. if still illegal, epenthesize /e/ in the leftover cluster
    Geminates are not degeminated.

    ``stressed``: where the reading comes from a voice, the indices of its
    stressed vowels (see ``stressed_segments``). A voice writes a diphthong
    with a glide already (bueno [bweno], acqua [akkwa]), so two vowels it
    leaves side by side are a hiatus, which is legal and is kept: Spanish
    fría [fɾi.a] and veo [be.o], Portuguese rua [ʁu.ɐ], Spanish leer [le.eɾ].
    Only an unstressed i or u still becomes a glide (Italian mai). With no
    voice (None), steps 1 and 2 apply as above, except that an i or u in
    ``keep_high`` (one the spelling accents: Galician día, Catalan raïm) stays
    a vowel, with nothing put between it and the next.
    """
    if any(not p for p in phoneme_seq):
        kept = [i for i, p in enumerate(phoneme_seq) if p]
        if stressed is not None:
            stressed = frozenset(kept.index(i) for i in stressed if i in kept)
        keep_high = frozenset(kept.index(i) for i in keep_high if i in kept)
    seq = [p for p in phoneme_seq if p]
    if not seq:
        return seq
    voiced = stressed is not None
    stressed = stressed or frozenset()

    # Glide formation + identical-vowel collapse (may reduce σ)
    out: list[str] = []
    i = 0
    while i < len(seq):
        a = seq[i]
        b = seq[i + 1] if i + 1 < len(seq) else None
        if b is not None and is_vowel(a) and is_vowel(b) and voiced:
            c = seq[i + 2] if i + 2 < len(seq) else None
            if a in {"i", "u"} and i not in stressed:
                out.append("j" if a == "i" else "w")  # rising: unstressed high vowel before a vowel
            elif b in {"i", "u"} and i + 1 not in stressed and (c is None or not is_vowel(c)):
                out.append(a)  # falling: the unstressed high vowel is the offglide
                out.append("j" if b == "i" else "w")
                i += 1
            else:
                out.append(a)  # hiatus, kept
            i += 1
            continue
        if b is not None and is_vowel(a) and is_vowel(b) and (i in keep_high or i + 1 in keep_high):
            out.append(a)  # an accented high vowel: hiatus, kept
            i += 1
            continue
        if b is not None and is_vowel(a) and is_vowel(b):
            if a == b:
                out.append(a)
                i += 2
                continue
            if a == "i":
                out.append("j")
                i += 1
                continue
            if a == "u":
                out.append("w")
                i += 1
                continue
            c = seq[i + 2] if i + 2 < len(seq) else None
            if b in {"i", "u"} and (c is None or not is_vowel(c)):
                # Falling diphthong: the high vowel is the offglide (ai, eu).
                out.append(a)
                out.append("j" if b == "i" else "w")
                i += 2
                continue
            out.append(a)
            if b not in {"i", "u"}:
                # Hiatus breaker; a high b becomes the next onset glide (aio → ajo).
                out.append("j")
            i += 1
            continue
        out.append(a)
        i += 1
    seq = out

    if count_violations(seq) == 0:
        return seq

    # A final obstruent + liquid takes its e after the cluster, where the
    # spelling and the sister lects have a vowel: French quatre [katʀ] > katʀe,
    # not kateʀ; cendre, sable; mordre and arbre, which no e inside mends.
    if (len(seq) >= 2 and _is_obstruent(seq[-2]) and _is_liquid(seq[-1])
            and count_violations(seq + ["e"]) < count_violations(seq)):
        seq = seq + ["e"]
        if count_violations(seq) == 0:
            return seq

    # Epenthesis /e/ at the first illegal cluster (adds σ; last resort)
    repaired: list[str] = []
    syls = syllabify(seq)
    changed = False
    for syl in syls:
        cv = [_classify_phoneme(p) for p in syl]
        try:
            nuc_idx = cv.index("V")
        except ValueError:
            repaired.extend(syl)
            continue
        onset = syl[:nuc_idx]
        nucleus = syl[nuc_idx]
        coda = syl[nuc_idx + 1:]
        if not changed and len(onset) >= 2 and (
            (len(onset) == 2 and not legal_onset_cluster(onset[0], onset[1]))
            or (len(onset) >= 3 and not (
                legal_onset_triple(onset[0], onset[1], onset[2])
                if len(onset) == 3 else False
            ))
        ):
            repaired.append(onset[0])
            repaired.append("e")
            repaired.extend(onset[1:])
            repaired.append(nucleus)
            repaired.extend(coda)
            changed = True
        elif not changed and len(coda) >= 2 and not legal_coda_cluster(coda[0], coda[1]):
            repaired.extend(onset)
            repaired.append(nucleus)
            repaired.append(coda[0])
            repaired.append("e")
            repaired.extend(coda[1:])
            changed = True
        else:
            repaired.extend(syl)
    return repaired if repaired else seq


def is_phonotactically_legal(phoneme_seq: list[str]) -> bool:
    """Check if a phoneme sequence is phonotactically legal."""
    return count_violations(phoneme_seq) == 0


# ---------------------------------------------------------------------------
# Orthographic rendering
# ---------------------------------------------------------------------------

# A word is spelled so that it can be read back sound for sound.
#
#   - A glide takes its vowel's letter, as the daughters write their diphthongs:
#     [w] is u and [j] is i (agua, eu, noi, xien).
#   - [j] between two vowels is y (oyes).
#   - i or u that is a vowel of its own beside another vowel takes an acute
#     (fría, país, oír), since bare it would be read as the glide.
#   - Two of i/u side by side, with no other vowel beside them: bare, the first
#     is the glide (nui is [nwi]); an acute on the first makes the second its
#     glide (múitu is [mujtu]); an acute on the second keeps them two vowels
#     (ruído, fluír).
#   - A glide with no vowel beside it keeps y or w, so that nothing is lost.

_VOWEL, _ACUTE, _HIGH, _OTHER = "V", "A", "H", "C"
# The longest run of i/u sounds whose marks are tried one way after another.
_LONGEST_RUN = 8


def _spelt_vowel(segment: str) -> bool:
    """Whether a sound is a vowel, by the letter its transcription starts with."""
    return unicodedata.normalize("NFD", segment)[:1] in VOWEL_LETTERS


def _kind(sound: str) -> str:
    """What a sound with a letter or brackets of its own is to its neighbours."""
    if sound in HIATUS:
        return _ACUTE
    return _VOWEL if sound not in GLIDE_ALONE and _spelt_vowel(sound) else _OTHER


def _glides(kinds: list[str]) -> list[bool]:
    """Which bare i/u of a spelling are glides."""
    n = len(kinds)

    def at(k: int) -> str:
        return kinds[k] if 0 <= k < n else _OTHER

    glide = [False] * n
    free: list[int] = []        # bare i/u with no vowel and no acute beside them
    for k in range(n):
        if kinds[k] != _HIGH:
            continue
        if _VOWEL in (at(k - 1), at(k + 1)):
            glide[k] = True                 # beside another vowel (agua, noi)
        elif at(k + 1) == _ACUTE:
            pass                            # before an acute: a vowel of its own (ruído)
        elif at(k - 1) == _ACUTE:
            glide[k] = True                 # after an acute: its glide (múitu)
        else:
            free.append(k)
    for k in free:                          # of a bare run, all but the last (nui)
        if k + 1 in free:
            glide[k] = True
    return glide


def spelling(phoneme_seq: list[str]) -> list[str]:
    """A word's letters, one text for each sound. A sound with no letter is
    its IPA in brackets."""
    seq = list(phoneme_seq)

    def vowel(k: int) -> bool:
        return 0 <= k < len(seq) and seq[k] not in GLIDE_ALONE and _spelt_vowel(seq[k])

    texts: list[str] = []
    kinds: list[str] = []
    for k, p in enumerate(seq):
        if p in GLIDE_ALONE and p == "j" and vowel(k - 1) and vowel(k + 1):
            texts.append(GLIDE_ALONE[p])
            kinds.append(_OTHER)
        elif p in GLIDE_ALONE or p in HIATUS:
            texts.append(IPA_TO_ORTHO[p])
            kinds.append(_HIGH)
        else:
            texts.append(IPA_TO_ORTHO[p] if p in IPA_TO_ORTHO else f"⟨{p}⟩")
            kinds.append(_kind(p))

    def mark(k: int) -> None:
        if seq[k] in HIATUS:
            texts[k], kinds[k] = HIATUS[seq[k]], _ACUTE
        else:
            texts[k], kinds[k] = GLIDE_ALONE[seq[k]], _OTHER

    # Each run of i/u sounds is read on its own, so each takes the fewest
    # marks that make it read right: acutes before y or w, the leftmost first.
    k = 0
    while k < len(seq):
        if kinds[k] != _HIGH:
            k += 1
            continue
        run = [k]
        while run[-1] + 1 < len(seq) and kinds[run[-1] + 1] == _HIGH:
            run.append(run[-1] + 1)
        k = run[-1] + 1
        if len(run) > _LONGEST_RUN:
            for m in run:
                mark(m)
            continue
        bare = [(texts[m], kinds[m]) for m in run]
        choices = sorted(range(1 << len(run)), key=lambda bits: (
            bin(bits).count("1"), sum(1 for b, m in enumerate(run) if bits >> b & 1 and seq[m] in GLIDE_ALONE), bits))
        for bits in choices:
            for b, m in enumerate(run):
                texts[m], kinds[m] = bare[b]
                if bits >> b & 1:
                    mark(m)
            read = _glides(kinds)
            if all(kinds[m] != _HIGH or read[m] == (seq[m] in GLIDE_ALONE) for m in run):
                break
    return texts


def to_orthography(phoneme_seq: list[str]) -> str:
    """A word as it is written. Mapped sounds take their letters, a glide its
    vowel's letter (agua); a sound without a spelling rule is visibly IPA."""
    return "".join(spelling(phoneme_seq))


def written(phoneme_seq: list[str]) -> str:
    """A word as Vulgultra writes it (the user's letters of 1 January 2027,
    ``WRITTEN``): sh, ch, j; c before a, o, u and qu before e and i (quest,
    qui), qu before a or o for kw (quate); ñ for n + y and ly for l + y (beña,
    reñ, filyo); a tilde on a nasal vowel. Glides and hiatus as
    ``spelling``. One way only: e and o stand for both the closed and the open
    vowel and r for every r, so a word does not read back from these letters;
    the code's own round trips use ``to_orthography``. Stress is not marked
    here: a sound sequence does not carry it."""
    seq = list(phoneme_seq)
    texts = spelling(seq)

    def vowel(k: int) -> bool:
        return 0 <= k < len(seq) and seq[k] not in GLIDE_ALONE and _spelt_vowel(seq[k])

    for k, p in enumerate(seq):
        nxt = seq[k + 1] if k + 1 < len(seq) else None
        nfd = unicodedata.normalize("NFD", p)
        if len(nfd) == 2 and nfd[1] == "\u0303" and nfd[0] in WRITTEN_NASAL:
            texts[k] = WRITTEN_NASAL[nfd[0]]
        elif p in WRITTEN:
            texts[k] = WRITTEN[p]
        elif p == "k":
            if nxt in FRONT_VOWELS:
                texts[k] = "qu"
            elif nxt == "w" and vowel(k + 2) and seq[k + 2] not in FRONT_VOWELS:
                texts[k] = "q"                  # the glide's own u follows: qua, quo
            else:
                texts[k] = "c"
        elif p in ("n", "l") and nxt == "j" and texts[k + 1]:
            texts[k], texts[k + 1] = ("ñ" if p == "n" else "ly"), ""     # also at the end: reñ, as beña
    return "".join(texts)


def _read(text: str) -> tuple[list[str], list[str]]:
    """A text's sounds, each bare i/u still a vowel, and what each one is
    (a vowel, a bare i/u, anything else)."""
    sounds: list[str] = []
    kinds: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == "⟨":
            end = text.find("⟩", i + 1)
            if end >= 0:
                segment = text[i + 1:end]
                if segment:
                    sounds.append(segment)
                    kinds.append(_kind(segment))
                i = end + 1
                continue
        ch = text[i].lower()
        if ch in HIATUS and text[i + 1:i + 2] == "\u0301":    # the acute as a mark of its own
            ch = HIATUS[ch]
            i += 1
        if ch in GLIDE_OF:
            sounds.append(ch)
            kinds.append(_HIGH)
        else:
            # Do not silently erase a segment when reading a future spelling.
            sounds.append(ORTHO_TO_IPA.get(ch, ch))
            kinds.append(_kind(sounds[-1]))     # the sound: the letter y is [j], í is [i]
        i += 1
    return sounds, kinds


def from_orthography(ortho: str) -> list[str]:
    """Read a word as it is written back into its sounds: the letters, the
    glides written i and u, and explicitly delimited IPA segments."""
    sounds, kinds = _read(ortho)
    for k, glide in enumerate(_glides(kinds)):
        if glide:
            sounds[k] = GLIDE_OF[sounds[k]]
    return sounds


def to_letters(phoneme_seq: list[str]) -> str:
    """Sounds in the notation of the code's own tables (``from_letters``): one
    letter a sound, a glide as y or w whatever stands beside it. It is also
    the order of a free choice among equal forms, which a change of spelling
    must not change."""
    return "".join(GLIDE_ALONE.get(p) or IPA_TO_ORTHO.get(p) or f"⟨{p}⟩" for p in phoneme_seq)


def from_letters(text: str) -> list[str]:
    """The notation of the code's own tables, not a spelling: one letter, one
    sound. i and u are always the vowels, and a glide is y or w (ais is
    [a i s] until ``repair`` makes it one syllable). A word as it is written
    is read by ``from_orthography``."""
    return _read(text)[0]


# ---------------------------------------------------------------------------
# Phonemic edit distance
# ---------------------------------------------------------------------------

def phonemic_edit_distance(seq1: list[str], seq2: list[str]) -> int:
    """Levenshtein edit distance over phoneme sequences."""
    m, n = len(seq1), len(seq2)
    dp = list(range(n + 1))
    for i in range(1, m + 1):
        prev = dp[0]
        dp[0] = i
        for jj in range(1, n + 1):
            temp = dp[jj]
            if seq1[i - 1] == seq2[jj - 1]:
                dp[jj] = prev
            else:
                dp[jj] = 1 + min(prev, dp[jj], dp[jj - 1])
            prev = temp
    return dp[n]
