"""Small G2P boundary used by candidate preparation.

Keeping transcription here makes it clear that source evidence is converted
to IPA before repair and scoring; the public functions remain re-exported by
``phonology`` for existing scripts.
"""

from __future__ import annotations

import re
import unicodedata

from vulgultra.phonology import (
    ipa_to_vulgultra, is_vowel, overlay_spelling_contrasts, repair, stressed_segments, unknown_segments,
    word_to_ipa,
)


# Accents that mark a high vowel as a syllable of its own next to another
# vowel: Iberian í ú (día, río), Italian ì ù, Catalan, French, Occitan ï (raïm,
# naïf). Not ü, which marks a pronounced glide (Spanish pingüino).
_HIATUS_ACCENTS = {"í": "i", "ì": "i", "ï": "i", "ú": "u", "ù": "u"}


def accented_high_vowels(word: str, seq: list[str]) -> frozenset[int]:
    """Indices of the i/u in ``seq`` that the spelling accents next to a vowel.

    For readers that give no stress. The accented letters next to a vowel
    letter are matched, in order, with the i/u segments next to a vowel."""
    letters = unicodedata.normalize("NFC", word.lower())
    vowel_letters = set("aeiouyàáâãäèéêëìíîïòóôõöùúûüăâ")
    bases = [_HIATUS_ACCENTS[ch] for k, ch in enumerate(letters) if ch in _HIATUS_ACCENTS
             and ((k > 0 and letters[k - 1] in vowel_letters) or (k + 1 < len(letters) and letters[k + 1] in vowel_letters))]
    out: set[int] = set()
    for j, p in enumerate(seq):
        if not bases:
            break
        near = (j > 0 and is_vowel(seq[j - 1])) or (j + 1 < len(seq) and is_vowel(seq[j + 1]))
        if p == bases[0] and near:
            out.add(j)
            bases.pop(0)
    return frozenset(out)


# Portuguese and Mirandese say a final unstressed o as [u], which the voice
# writes like the offglide of pau or meu. The spelling tells them apart: a
# final o after a vowel is a syllable of its own (frio, rio, navio).
_REDUCED_FINAL_O = re.compile(r"[aeiouáéíóúâêôãõàè]os?$")


def reduced_final_o(word: str, lang: str, seq: list[str]) -> int | None:
    """Index of the final u that is a reduced o after a vowel, if any."""
    if lang not in ("pt", "mwl") or not _REDUCED_FINAL_O.search(unicodedata.normalize("NFC", word.lower())):
        return None
    for j in range(len(seq) - 1, 0, -1):
        if seq[j] == "u":
            return j if is_vowel(seq[j - 1]) else None
        if is_vowel(seq[j]):
            return None
    return None


# Portuguese writes the ending [ɐ̃w] of cantam, falam with m. The voice says no
# m there (unlike bom [boŋ]), but a nasal the word is written with is that
# consonant (docs/decisions.md, 19 December): cantam > kantam, as cantan.
_NASAL_DIPHTHONG = ("\u0250\u0303", "w")


def final_am(word: str, lang: str, seq: list[str]) -> list[str]:
    """``seq`` with a final [ɐ̃w] written -am read as a + m."""
    if lang != "pt" or not unicodedata.normalize("NFC", word.lower()).endswith("am"):
        return seq
    if tuple(unicodedata.normalize("NFD", p) for p in seq[-2:]) != _NASAL_DIPHTHONG:
        return seq
    return seq[:-2] + ["a", "m"]


def final_n(word: str, lang: str, seq: list[str]) -> list[str]:
    """``seq`` with the final nasal of a word written -n read as n. Mirandese
    is read by the Portuguese voice, whose final nasal is m because Portuguese
    writes one (bom); Mirandese writes pan, lion, bien."""
    if lang in ("pt", "mwl") and seq[-1:] == ["m"] and word.lower().endswith("n"):
        return seq[:-1] + ["n"]
    return seq


class UntranscribedError(ValueError):
    """The backend left letters that are not IPA; the form cannot compete."""

    def __init__(self, word: str, lang: str, ipa: str, leftovers: list[str]) -> None:
        super().__init__(f"{lang} {word!r} → {ipa!r}: untranscribed {' '.join(leftovers)}")
        self.word, self.lang, self.ipa, self.leftovers = word, lang, ipa, leftovers


def transcribe_and_repair(word: str, lang: str, pos: str = "") -> tuple[str, list[str]]:
    """Return source IPA and the repaired Vulgultra segment sequence."""
    ipa = word_to_ipa(word, lang, pos)
    seq = ipa_to_vulgultra(ipa, lang)
    leftovers = unknown_segments(seq)
    if leftovers:
        raise UntranscribedError(word, lang, ipa, leftovers)
    seq = final_n(word, lang, final_am(word, lang, overlay_spelling_contrasts(word, seq)))
    # Stress tells a hiatus from a diphthong; it is only needed where two vowels meet.
    pair = any(is_vowel(x) and is_vowel(y) for x, y in zip(seq, seq[1:]))
    stressed = stressed_segments(word, lang, pos) if pair else None
    keep = accented_high_vowels(word, seq) if pair and stressed is None else frozenset()
    reduced = reduced_final_o(word, lang, seq) if pair else None
    if reduced is not None:
        if stressed is not None:
            stressed = stressed | {reduced}
        else:
            keep = keep | {reduced}
    return ipa, repair(seq, stressed, keep)
