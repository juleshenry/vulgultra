"""Hiatus is kept, and a Portuguese nasal before a consonant is a consonant.

Two transcription faults fixed on 19 December 2026:

- repair() turned every i/u next to a vowel into a glide and put j between
  other vowels, so Spanish fría (two syllables) came out as one, frya, and veo
  as veyo. A voice marks stress and writes diphthongs with glides already, so
  where it reads the word a hiatus is kept; elsewhere an accented í/ú keeps it.
- The Portuguese notation dropped the nasal consonant the voice says before a
  consonant: grande [ɡɾɐ̃ŋdɨ] came out as ɡɾɐ̃dɨ, one sound shorter than Spanish
  grande; and at the end, bom [boŋ] as bõ. A nasal written n or m is that
  consonant (m before p, b, and at the end) after the plain vowel; only where
  Portuguese writes a tilde is it a vowel of its own (cão, mãe, irmã).
"""

from __future__ import annotations

import shutil
import unittest

from vulgultra.g2p import transcribe_and_repair
from vulgultra.phonology import count_syllables, repair

VOICE = shutil.which("espeak-ng") is not None


class Hiatus(unittest.TestCase):
    @unittest.skipUnless(VOICE, "espeak-ng is not installed")
    def test_a_voiced_hiatus_is_kept(self) -> None:
        for lang, word, seq in (
            ("es", "fría", "f ɾ i a"), ("es", "día", "d i a"), ("es", "país", "p a i s"),
            ("es", "veo", "v e o"), ("es", "leer", "l e e ɾ"), ("es", "caer", "k a e ɾ"),
            ("pt", "rua", "ʁ u a"), ("pt", "dia", "d i a"), ("it", "mio", "m i o"),
            ("it", "paura", "p a u r a"), ("fr", "pays", "p ɛ i"),
            ("pt", "frio", "f ɾ i u"), ("pt", "rio", "ʁ i u"),
        ):
            with self.subTest(lang=lang, word=word):
                self.assertEqual(transcribe_and_repair(word, lang)[1], seq.split())

    @unittest.skipUnless(VOICE, "espeak-ng is not installed")
    def test_a_voiced_diphthong_is_still_one_syllable(self) -> None:
        for lang, word, sigma in (
            ("es", "bueno", 2), ("es", "aire", 2), ("es", "rey", 1), ("it", "mai", 1),
            ("it", "piede", 2), ("it", "acqua", 2), ("pt", "pai", 1), ("pt", "água", 2),
            ("pt", "pau", 1), ("pt", "meu", 1), ("pt", "meio", 2),
        ):
            with self.subTest(lang=lang, word=word):
                self.assertEqual(count_syllables(transcribe_and_repair(word, lang)[1]), sigma)

    def test_an_accent_keeps_a_hiatus_where_no_voice_reads(self) -> None:
        for lang, word, sigma in (("gl", "día", 2), ("gl", "río", 2), ("ast", "ríu", 2),
                                  ("ast", "día", 2), ("ext", "frío", 2), ("ast", "bueno", 2)):
            with self.subTest(lang=lang, word=word):
                self.assertEqual(count_syllables(transcribe_and_repair(word, lang)[1]), sigma)

    def test_with_no_stress_repair_is_unchanged(self) -> None:
        self.assertEqual(repair(list("aio")), list("ajo"))
        self.assertEqual(repair(list("akua")), list("akwa"))

    def test_a_stressed_high_vowel_is_not_a_glide(self) -> None:
        self.assertEqual(repair(["f", "ɾ", "i", "a"], frozenset({2})), ["f", "ɾ", "i", "a"])
        self.assertEqual(repair(["m", "a", "i"], frozenset({1})), ["m", "a", "j"])
        self.assertEqual(repair(["b", "e", "o"], frozenset({1})), ["b", "e", "o"])


@unittest.skipUnless(VOICE, "espeak-ng is not installed")
class PortugueseNasals(unittest.TestCase):
    def test_a_nasal_before_a_consonant_is_a_consonant(self) -> None:
        for word, seq in (
            ("grande", "ɡ ɾ a n d ɨ"), ("cantar", "k a n t a ɾ"), ("tempo", "t e m p u"),
            ("mundo", "m u n d u"), ("pensar", "p e n s a ɾ"), ("cinco", "s i n k u"),
            ("campo", "k a m p u"), ("ano", "a n u"),
        ):
            with self.subTest(word=word):
                self.assertEqual(transcribe_and_repair(word, "pt")[1], seq.split())

    def test_a_final_nasal_written_m_is_m(self) -> None:
        for word, seq in (("bom", "b o m"), ("um", "u m"), ("homem", "o m e m"), ("sim", "s i m"),
                          ("muito", "m u j t u")):
            with self.subTest(word=word):
                self.assertEqual(transcribe_and_repair(word, "pt")[1], seq.split())

    def test_a_final_nasal_written_n_is_n(self) -> None:
        for lang, word, seq in (("mwl", "pan", "p a n"), ("mwl", "lion", "l j o n"), ("mwl", "fum", "f u m"),
                                ("pt", "hífen", "i f e n")):
            with self.subTest(lang=lang, word=word):
                self.assertEqual(transcribe_and_repair(word, lang)[1], seq.split())

    def test_a_verb_ending_written_am_is_am(self) -> None:
        for word, seq in (("cantam", "k a n t a m"), ("nadam", "n a d a m"), ("comem", "k o m e m")):
            with self.subTest(word=word):
                self.assertEqual(transcribe_and_repair(word, "pt")[1], seq.split())

    def test_only_a_written_tilde_is_a_nasal_vowel(self) -> None:
        for word, seq in (("cão", "k ɐ̃ w"), ("mãe", "m ɐ̃ j"), ("irmã", "i ɾ m ɐ̃"), ("cães", "k ɐ̃ j ʃ"), ("não", "n ɐ̃ w")):
            with self.subTest(word=word):
                got = [unicodedata_nfc(p) for p in transcribe_and_repair(word, "pt")[1]]
                self.assertEqual(got, [unicodedata_nfc(p) for p in seq.split()])


def unicodedata_nfc(s: str) -> str:
    import unicodedata

    return unicodedata.normalize("NFC", s)


if __name__ == "__main__":
    unittest.main()
