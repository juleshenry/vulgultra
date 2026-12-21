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

    def test_every_open_decision_has_a_clause_unless_the_log_marks_it_settled(self):
        cited = {number for c in self.clauses for number in c.listed("open")}
        settled = {number for number, entry in self.decisions.open.items() if entry["settled"]}
        self.assertEqual(set(self.decisions.open) - cited, settled)
        self.assertFalse(cited & settled)
        # 6.5 is closed by a sentence of its own; 2.1 only has its noun half settled
        self.assertIn("6.5", settled)
        self.assertNotIn("2.1", settled)

    def test_every_undecided_clause_says_what_it_asks_and_no_decided_one_does(self):
        for chapter in self.chapters:
            for c in chapter.clauses:
                with self.subTest(clause=c.id):
                    if c.status == "decided":
                        self.assertEqual(c.asks(), [])
                    elif c.status in page.UNDECIDED and chapter.part != page.LISTS_ONLY:
                        self.assertTrue(c.asks())
                    for question, today in c.asks():
                        self.assertTrue(question.endswith((".", "?")), question)
                        self.assertTrue(today, question)

    def test_the_waiting_list_numbers_every_question_once_in_page_order(self):
        listed = page.waiting(self.chapters)
        self.assertEqual([n for n, *_ in listed], list(range(1, len(listed) + 1)))
        self.assertEqual(len(listed), sum(len(c.asks()) for c in self.clauses))
        self.assertEqual([c.number for _, _, c, _, _ in listed], sorted(c.number for _, _, c, _, _ in listed))
        text = page.waiting_text(self.chapters)
        self.assertEqual(len(re.findall(r"(?m)^\d+\. ", text)), len(listed))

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


class OrderOfTheDecisions(unittest.TestCase):
    """What must be settled before what: an order that can be followed."""

    @classmethod
    def setUpClass(cls):
        cls.chapters = page.parse_clauses()
        cls.order = page.order_of(cls.chapters)

    @staticmethod
    def clause(cid, stage, after="", status="open"):
        meta = {"status": status, "stage": stage, "ask": "Which? | None."}
        if after:
            meta["after"] = after
        return page.Clause(cid, cid, meta, [])

    def chapter(self, *clauses):
        return [page.Chapter("ch-x", "X", "", [], list(clauses))]

    def test_every_clause_that_asks_has_a_stage_and_no_decided_one_does(self):
        for chapter in self.chapters:
            for c in chapter.clauses:
                with self.subTest(clause=c.id):
                    if c.asks():
                        self.assertIn(c.stage, page.STAGES)
                    if c.status == "decided":
                        self.assertEqual(c.stage, "")

    def test_the_rules_hold_up_every_pick_and_nothing_waits_on_the_last_box(self):
        picks = {c.id for c in self.order.staged if c.stage in page.AFTER_THE_RULES}
        for c in self.order.staged:
            if c.stage == "rules":
                self.assertLessEqual(picks, self.order.holds[c.id], c.id)
            if c.stage == "anytime":
                held = {self.order.staged[i].stage for i, o in enumerate(self.order.staged) if o.id in self.order.holds[c.id]}
                self.assertLessEqual(held, {"anytime"}, c.id)

    def test_the_lexicon_waits_on_the_endings_and_on_the_small_words(self):
        above = {o.id for o, _ in self.order.said["word-list"]}
        self.assertLessEqual({"plural", "adjective-forms", "verb-endings"}, above)      # counted in a root's length
        self.assertLessEqual({"definite-article", "prepositions", "personal-pronouns", "to-be", "cardinals"}, above)
        self.assertEqual(self.order.holds["word-list"], set())

    def test_which_sets_can_be_worked_on_alone(self):
        outside = lambda name: {c.id for c in self.order.outside(name)}
        self.assertEqual(outside("small words"), set())
        self.assertEqual(outside("verbs"), set())
        # the numerals reach outside only for the forms that agree
        self.assertEqual(outside("numerals"), {"gender", "adjective-forms"})
        self.assertIn("cardinals", {o.id for o, _ in self.order.said["indefinite-article"]})

    def test_an_order_that_cannot_be_followed_is_refused(self):
        a, b = self.clause("a", "sets", "b | x"), self.clause("b", "sets", "a | x")
        with self.assertRaisesRegex(ValueError, "circle"):
            page.order_of(self.chapter(a, b))
        with self.assertRaisesRegex(ValueError, "later stage"):
            page.order_of(self.chapter(self.clause("a", "shapes", "b | x"), self.clause("b", "sets")))
        with self.assertRaisesRegex(ValueError, "nothing waits on"):
            page.order_of(self.chapter(self.clause("a", "sets", "b | x"), self.clause("b", "anytime")))
        with self.assertRaises(KeyError):
            page.order_of(self.chapter(self.clause("a", "sets", "nowhere | x")))
        with self.assertRaisesRegex(ValueError, "stage"):
            page.order_of(self.chapter(page.Clause("a", "a", {"status": "open", "ask": "Which? | None."}, [])))


class InterlinguaOutline(unittest.TestCase):
    """The page is modelled on the Interlingua grammar: none of that grammar's
    numbered clauses may be left without a clause here, or a stated reason."""

    @classmethod
    def setUpClass(cls):
        cls.chapters = page.parse_clauses()
        cls.ia = page.parse_interlingua()

    def test_its_numbers_run_from_1_to_167_and_each_has_a_summary(self):
        self.assertEqual(self.ia.numbers, list(range(1, 168)))
        self.assertEqual(sorted(self.ia.gist), self.ia.numbers)
        self.assertTrue(all(self.ia.gist.values()))

    def test_every_one_is_answered_by_a_clause_here_or_its_section_says_why_not(self):
        page.check_interlingua(self.chapters, self.ia)

    def test_a_number_nobody_cites_and_no_note_explains_is_refused(self):
        bare = [page.Chapter("ch-x", "X", "", [], [page.Clause("x", "X", {"status": "none", "ia": "1-14"}, [])])]
        with self.assertRaises(KeyError) as caught:
            page.check_interlingua(bare, self.ia)
        self.assertIn("§16", str(caught.exception))        # §15 has a note; §16 has neither
        self.assertNotIn("§15,", str(caught.exception))
        with self.assertRaises(KeyError):
            page.check_interlingua([page.Chapter("ch-x", "X", "", [], [
                page.Clause("x", "X", {"status": "none", "ia": "168"}, [])])], self.ia)

    def test_ranges_are_read_and_written(self):
        clause = page.Clause("x", "X", {"ia": "25-28; 30"}, [])
        self.assertEqual(clause.interlingua(), [25, 26, 27, 28, 30])
        self.assertEqual(page.spans([30, 25, 26, 27, 28]), "25–28, 30")
        with self.assertRaises(ValueError):
            page.Clause("x", "X", {"ia": "28-25"}, []).interlingua()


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

    def test_each_question_is_on_its_clause_and_in_the_one_list(self):
        asked = page.waiting(self.chapters)
        self.assertEqual(self.html.count('<p class="ask">'), len(asked))
        listing = self.html[self.html.index('<ul class="decisions waiting">'):]
        listing = listing[:listing.index("</ul>")]
        self.assertEqual(len(re.findall(r"<li data-status=", listing)), len(asked))
        self.assertIn(f">{len(asked)} questions are waiting on you<", self.html)

    def test_each_interlingua_clause_has_a_row_that_leads_to_a_clause_here(self):
        ia = page.parse_interlingua()
        table = self.html[self.html.index('<table class="concord">'):]
        table = table[:table.index("</table>")]
        rows = re.findall(r'<tr id="ia(\d+)">(.*?)</tr>', table)
        self.assertEqual([int(n) for n, _ in rows], ia.numbers)
        for number, row in rows:
            with self.subTest(interlingua=number):
                self.assertNotIn("no clause", row)
                if not ia.section(int(number)).note:
                    self.assertRegex(row, r'<a class="ref" href="#[a-z0-9-]+">')

    def test_the_picture_of_the_order_shows_each_clause_still_to_settle_once(self):
        flow = self.html[self.html.index('<div class="flow">'):]
        flow = flow[:flow.index("</section></div>")]
        shown = re.findall(r'<li><span class="dot [^>]*></span><a href="#([a-z0-9-]+)">', flow)
        staged = [c.id for c in page.order_of(self.chapters).staged]
        self.assertEqual(sorted(shown), sorted(staged))
        self.assertEqual(flow.count('<section class="stage'), len(page.STAGES))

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
