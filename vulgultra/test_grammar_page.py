"""The grammar page (scripts/build_grammar_page.py): every clause is reachable
from the top of the page, and what a clause says is decided or open is what
docs/decisions.md says, not a copy that can go stale."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_grammar_page as page  # noqa: E402


class Clauses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chapters = page.parse_clauses()
        cls.decisions = page.parse_decisions()
        cls.clauses = [c for chapter in cls.chapters for c in chapter.clauses]

    def test_every_decision_a_clause_cites_is_in_the_log(self):
        page.check_references(self.chapters, self.decisions)

    def test_an_open_clause_names_what_it_waits_on_and_a_decided_one_quotes_it(self):
        for c in self.clauses:
            with self.subTest(clause=c.id):
                if c.status == "decided":
                    self.assertTrue(c.listed("picked") or c.listed("said") or c.id == "decided")
                if c.listed("open"):
                    self.assertNotEqual(c.status, "decided")

    def test_every_open_decision_has_a_clause_or_is_only_about_sources(self):
        cited = {number for c in self.clauses for number in c.listed("open")}
        missing = set(self.decisions.open) - cited
        # how sources are gathered and paid for, and the word lists: not grammar
        self.assertEqual(missing, {"6.1", "6.5", "6.6"})

    def test_ids_are_unique_and_numbers_run_in_order(self):
        ids = [c.id for c in self.clauses]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([c.number for c in self.clauses], list(range(1, len(ids) + 1)))

    def test_links_between_clauses_lead_to_a_clause(self):
        ids = {c.id for c in self.clauses}
        for c in self.clauses:
            for target in re.findall(r"\]\(#([a-z0-9-]+)\)", "\n".join(c.body)):
                with self.subTest(clause=c.id, target=target):
                    self.assertIn(target, ids)

    def test_every_table_asked_for_exists(self):
        self.assertLessEqual(page.directives(self.chapters), set(page.TABLES))


class Log(unittest.TestCase):
    def test_a_decided_entry_is_read_whole_with_its_sub_entries(self):
        decisions = page.parse_decisions()
        case = decisions.find("noun case")
        self.assertEqual(case.date, "20 December 2026")
        self.assertTrue(case.top)
        self.assertIn("i dont want to restore cases bro", case.parts[0])
        self.assertTrue(any(isinstance(part, page.Picked) for part in case.parts))
        # a sub-entry carries the day it stands under
        self.assertEqual(decisions.find("hiatus is kept").date, "19 December 2026")

    def test_opening_words_must_name_one_entry(self):
        decisions = page.parse_decisions()
        with self.assertRaises(KeyError):
            decisions.find("the")                       # many entries
        with self.assertRaises(KeyError):
            decisions.find("no such decision")

    def test_an_open_decision_keeps_its_number_title_and_step(self):
        entry = page.parse_decisions().open["3.1"]
        self.assertEqual(entry["title"], "How a noun forms its plural")
        self.assertTrue(entry["step"].startswith("Step 3"))


class Page(unittest.TestCase):
    """The page itself, with the tables left empty: they need the build's data."""

    @classmethod
    def setUpClass(cls):
        cls.chapters = page.parse_clauses()
        tables = dict(page.TABLES)
        try:
            for name in tables:
                if page.TABLES[name] is not None:
                    page.TABLES[name] = lambda data, args: ""
            cls.html = page.render(cls.chapters, page.parse_decisions(), None)
        finally:
            page.TABLES.update(tables)

    def test_every_clause_is_listed_at_the_top_and_linked_once_there(self):
        index = self.html[self.html.index('<div class="index">'):self.html.index('<p class="empty"')]
        listed = re.findall(r'<a href="#([^"]+)"><span class="n">', index)
        self.assertEqual(listed, [c.id for chapter in self.chapters for c in chapter.clauses])

    def test_no_link_inside_the_page_is_broken_and_no_id_is_used_twice(self):
        ids = re.findall(r'(?<![-\w])id="([^"]+)"', self.html)
        self.assertEqual(len(ids), len(set(ids)))
        for target in set(re.findall(r'href="#([^"]+)"', self.html)):
            with self.subTest(target=target):
                self.assertIn(target, ids)

    def test_a_link_to_another_file_leads_to_a_file(self):
        folder = page.OUTPUT.parent
        for target in set(re.findall(r'href="([^"#]+)(?:#[^"]*)?"', self.html)):
            if re.match(r"[a-z]+:", target):
                continue
            with self.subTest(target=target):
                self.assertTrue((folder / target).resolve().exists())


if __name__ == "__main__":
    unittest.main()
