"""The sound norms' sample: pool spellings brought to the lect's own, one vote a meaning."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import sound_norms  # noqa: E402
import sound_sample  # noqa: E402


class SoundSampleTest(unittest.TestCase):
    def test_lect_spelling(self):
        letters = sound_sample.own_letters()
        for lang, form, own in (
            ("rup", "cãsã", "căsă"),        # Cunia's ã is ă, not a nasal vowel
            ("ist", "caʃa", "caza"),        # Pellizzer's ʃ is the voiced s
            ("vec", "cołina", "colina"),
            ("nrf", "r'fuser", "rfuser"),   # the mark of a lost e
            ("fur", "ḱavra", None),         # a philologist's notation
            ("ruo", "čudę", "čudę"),        # the same letters, but the lect's own spelling
            ("fr", "l'église", None),       # an article written on
            ("lad", "אביר", None),
        ):
            with self.subTest(form=form):
                self.assertEqual(sound_sample.lect_spelling(form, lang, letters[lang]), own)

    def test_stress_marks_go_and_unread_letters_are_refused(self):
        readings = dict(sound_sample._read(("ruq", [("galínă", "noun"), ("š", "noun")])))
        self.assertEqual(readings["ruq|noun|galínă"], ["ɡ", "a", "l", "i", "n", "ə"])
        self.assertIsNone(readings["ruq|noun|š"])

    def test_a_meaning_has_one_vote_however_many_forms(self):
        grid = {"one": {"es": [["a"], ["b"]]}, "two": {"es": [["a"]]}}
        counts, occurs, meanings = sound_norms.measure(grid, ["es"])
        self.assertEqual(counts["es"], {"a": 1.5, "b": 0.5})
        self.assertEqual((occurs["es"]["b"], meanings["es"]), (0.5, 2))


if __name__ == "__main__":
    unittest.main()
