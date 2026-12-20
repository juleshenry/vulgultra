"""How a word is written, and that it reads back sound for sound. A glide
takes its vowel's letter, as the daughters write their diphthongs. The user,
19 December 2026: "agua should not be agwa"; 20 December: "dipthongs over 'y'
is best"."""

import itertools
import unittest

from vulgultra.phonology import from_letters, from_orthography, is_vowel, spelling, to_orthography
from vulgultra.phonology_constants import GLIDE_ALONE, IPA_TO_ORTHO, VOWEL_LETTERS

# The same words as the Rust build's test (vulgultra-cli/src/lib.rs): the two spellers must agree.
WORDS = [
    ("a ɡ w a", "agua"), ("e w", "eu"), ("ʃ j e n", "xien"), ("a w a", "aua"), ("n o j", "noi"),
    ("n w i", "nui"), ("o j e s", "oyes"), ("e s w i j e", "esuiye"), ("f r i a", "fría"),
    ("o i r", "oír"), ("d i a", "día"), ("p a i s", "país"), ("m u j t u", "múitu"), ("s o l", "sol"),
    ("k ã w", "k⟨ã⟩u"), ("l u p j", "lupy"), ("j", "y"), ("w", "w"), ("i", "i"), ("u i", "uí"),
    ("i j", "íi"), ("a j u t o", "ayuto"), ("j o", "io"), ("i o", "ío"), ("k w a t r o", "kuatro"),
    ("p ɛ j", "p⟨ɛ⟩i"), ("a u", "aú"), ("i a", "ía"), ("j a", "ia"), ("a i s", "aís"), ("a j s", "ais"),
    ("r u i d o", "ruído"), ("f l u i r", "fluír"), ("f r i u", "friú"), ("v i w", "víu"), ("p j u", "piu"),
    ("a i u", "aíú"), ("v i u v a", "viúva"),
]


class Written(unittest.TestCase):
    def test_a_glide_is_written_with_its_vowels_letter(self):
        for sounds, written in WORDS:
            with self.subTest(sounds=sounds):
                self.assertEqual(to_orthography(sounds.split()), written)

    def test_w_is_only_for_a_glide_with_no_vowel_beside_it(self):
        for sounds, written in WORDS:
            seq = sounds.split()
            beside_a_vowel = all(any(0 <= k + d < len(seq) and seq[k + d] not in GLIDE_ALONE and is_vowel(seq[k + d])
                                     for d in (-1, 1))
                                 for k, p in enumerate(seq) if p == "w")
            if beside_a_vowel:
                self.assertNotIn("w", written, sounds)
        self.assertEqual((IPA_TO_ORTHO["w"], IPA_TO_ORTHO["j"]), ("u", "i"))

    def test_one_text_for_each_sound(self):
        self.assertEqual(spelling(["m", "u", "j", "t", "u"]), ["m", "ú", "i", "t", "u"])

    def test_no_word_takes_two_acutes_for_two_vowels(self):
        # two of i/u as two vowels: one acute, on the second (Portuguese ruído, viúva)
        for sounds, written in (("r u i d o", "ruído"), ("v i u v a", "viúva"), ("l u i s", "luís")):
            self.assertEqual(to_orthography(sounds.split()), written)


class ReadBack(unittest.TestCase):
    def test_every_word_reads_back_as_its_sounds(self):
        for sounds, written in WORDS:
            with self.subTest(written=written):
                self.assertEqual(from_orthography(written), sounds.split())

    def test_every_sequence_of_sounds_reads_back_as_itself(self):
        alphabet = ["a", "i", "u", "j", "w", "t", "ã", "y", "ɥ"]
        for size in range(1, 5):
            for seq in itertools.product(alphabet, repeat=size):
                self.assertEqual(from_orthography(to_orthography(list(seq))), list(seq))

    def test_the_old_spelling_is_still_read(self):
        self.assertEqual(from_orthography("agwa"), ["a", "ɡ", "w", "a"])
        self.assertEqual(from_orthography("yo"), ["j", "o"])
        self.assertEqual(from_orthography("AGUA"), ["a", "ɡ", "w", "a"])
        self.assertEqual(from_orthography("fri\u0301a"), ["f", "r", "i", "a"])    # the acute as a mark of its own

    def test_the_tables_notation_is_one_letter_one_sound(self):
        self.assertEqual(from_letters("ais"), ["a", "i", "s"])
        self.assertEqual(from_letters("ays"), ["a", "j", "s"])
        self.assertEqual(from_orthography("ais"), ["a", "j", "s"])

    def test_a_vowel_is_told_by_its_first_letter(self):
        for sound in ("a", "ɛ", "ɔ", "ə", "y", "ø", "œ", "ɑ̃", "ɐ"):
            self.assertTrue(is_vowel(sound) and sound[0] in VOWEL_LETTERS, sound)
        for sound in ("j", "w", "ɥ", "t", "ʃ", "ɲ"):
            self.assertFalse(sound[0] in VOWEL_LETTERS, sound)


if __name__ == "__main__":
    unittest.main()
