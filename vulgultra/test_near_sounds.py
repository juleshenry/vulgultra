"""Near misses: words one property of one sound apart."""

import json
import unittest
from pathlib import Path

from vulgultra.near_sounds import ONE_APART, PROPERTY, near_misses, one_apart

NORMS = Path(__file__).resolve().parents[1] / "data" / "sound_norms.json"


class NearSoundsTest(unittest.TestCase):
    def test_one_property_is_near_and_two_are_not(self):
        self.assertTrue(one_apart("p", "b") and one_apart("b", "p"))
        self.assertFalse(one_apart("p", "d"))      # voice and place
        self.assertFalse(one_apart("s", "a"))
        self.assertFalse(one_apart("p", "p"))

    def test_no_pair_is_listed_under_two_properties(self):
        self.assertEqual(len(PROPERTY), sum(len(pairs.split()) for pairs in ONE_APART.values()))

    @unittest.skipUnless(NORMS.is_file(), "needs data/sound_norms.json")
    def test_every_kept_sound_but_the_glides_has_a_near_one(self):
        kept = set(json.loads(NORMS.read_text(encoding="utf-8"))["consensus"])
        self.assertEqual(kept - {s for pair in PROPERTY for s in pair}, {"j", "w"})

    def test_words_differing_in_one_sound_by_one_property(self):
        words = {"luna": "lun", "lumen": "lum", "sol": "sol", "soror": "sor", "durus": "dur", "du": "du", "lupus": "lup"}
        self.assertEqual(near_misses({w: tuple(s) for w, s in words.items()}), {("lumen", "luna"), ("sol", "soror")})


if __name__ == "__main__":
    unittest.main()
