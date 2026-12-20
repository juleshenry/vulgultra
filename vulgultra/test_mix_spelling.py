"""The letters of the two-lect pages (scripts/two_lect_mix.py): a glide is
written with its vowel's letter, as the lects write it. The user, 19 December
2026: "agua should not be agwa"."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from two_lect_mix import INFLECTED, show, spell  # noqa: E402


class Glides(unittest.TestCase):
    def test_a_glide_is_written_u_or_i(self):
        for seq, text in ((["a", "ɡ", "w", "a"], "agua"), (["e", "w"], "eu"), (["ʃ", "j", "e", "n"], "xien"),
                          (["a", "w", "a"], "aua"), (["n", "o", "j"], "noi"), (["n", "w", "i"], "nui")):
            self.assertEqual(spell(seq), text)

    def test_after_a_tilde_vowel_it_is_portuguese_o_or_e(self):
        self.assertEqual(spell(["k", "ã", "w"]), "kão")
        self.assertEqual(spell(["m", "ã", "j"]), "mãe")

    def test_between_two_vowels_y_stays(self):
        self.assertEqual(spell(["o", "j", "e", "s"]), "oyes")
        self.assertEqual(spell(["e", "s", "w", "i", "j", "e"]), "esuiye")

    def test_a_vowel_of_its_own_beside_another_takes_an_acute(self):
        for seq, text in ((["f", "ɾ", "i", "a"], "fría"), (["o", "i", "ɾ"], "oír"), (["d", "i", "a"], "día"),
                          (["p", "a", "i", "s"], "país"), (["m", "u", "j", "t", "u"], "múitu")):
            self.assertEqual(spell(seq), text)
        self.assertEqual(spell(["s", "o", "l"]), "sol")

    def test_the_lexicons_spelling_is_respelled(self):
        self.assertEqual(show("agwa"), "agua")
        self.assertEqual(show("mu⟨x⟩e⟨ɾ⟩"), "muher")
        self.assertEqual(show("kãw"), "kão")


class OwnForms(unittest.TestCase):
    def test_no_listed_form_is_a_case_form(self):
        # each lect's own word, never a root with an ending for its role
        self.assertEqual(INFLECTED["es"]["frío"]["f"], "fría")
        self.assertEqual(INFLECTED["pt"]["comer"]["3sg"], "come")
        for lang, words in INFLECTED.items():
            self.assertEqual(len(words), 10, lang)


if __name__ == "__main__":
    unittest.main()
