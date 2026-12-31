"""Checks practice mode: its answers, its marking and what comes back when.

Run it with:  python3 -m unittest
"""

import contextlib
import io
import re
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

import practice
import reroll

NAMES = list(practice.QUESTIONS)


class PracticeTests(unittest.TestCase):
    def setUp(self):
        # Never touch the real progress file, and keep the simulations short.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "progress.json"
        for target, name, value in [
            (practice, "PROGRESS_FILE", self.file),
            (reroll, "TRIALS", 200),
        ]:
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def practise(self, *typed):
        """Type these lines into practice mode and return everything it prints."""
        printed = io.StringIO()
        with mock.patch("builtins.input", side_effect=[*typed, EOFError]):
            with contextlib.redirect_stdout(printed):
                practice.main()
        return printed.getvalue()

    def solution(self, name):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            practice.show_solution(name)
        return printed.getvalue()

    def test_every_game_on_the_menu_has_a_question(self):
        menu = [game[0] for games in reroll.GAMES.values() for game in games]
        self.assertEqual(sorted(menu), sorted(NAMES))

    def test_right_answers_match_the_solutions(self):
        for name, (_, parts) in practice.QUESTIONS.items():
            with self.subTest(game=name):
                solution = self.solution(name)
                start = "Best way to play:" if "Best way to play:\n" in solution else "Answer:"
                answer = solution.split(start)[1].split("Why:")[0].replace(",", "")
                numbers = [Fraction(n) for n in re.findall(r"\d+(?:/\d+|\.\d+)?", answer)]
                for _, right_answers, _ in parts:
                    for right in right_answers:
                        self.assertTrue(
                            any(abs(right - n) <= practice.CENT for n in numbers),
                            f"{right} is not in the solution: {answer}",
                        )

    def test_reads_numbers_however_they_are_written(self):
        for text, number in [
            ("4.25", Fraction(17, 4)), ("$4.25", Fraction(17, 4)),
            (" 17/4 ", Fraction(17, 4)), ("50%", Fraction(1, 2)), ("$1,773", 1773),
        ]:
            with self.subTest(text=text):
                self.assertEqual(practice.read_number(text), number)

    def test_rounding_to_the_cent_is_right_but_no_further_off(self):
        five_twelfths = [Fraction(5, 12)]
        for text, right in [("0.42", True), ("5/12", True), ("0.41", False), ("0.4", False)]:
            with self.subTest(text=text):
                answer = practice.read_number(text)
                self.assertEqual(
                    practice.is_right(answer, five_twelfths, practice.CENT), right)

    def test_solution_only_shows_after_answer_and_reasoning(self):
        self.assertNotIn("Why:", self.practise("11"))
        printed = self.practise("11", "each die averages 5.5")
        self.assertLess(printed.index("Score: 1 out of 1"), printed.index("Why:"))
        self.assertLess(printed.index("Why:"), printed.index("each die averages 5.5"))

    def test_asks_again_when_it_cannot_read_the_answer_or_reasoning_is_empty(self):
        printed = self.practise("eleven", "", "1/0", "11", " ", "both average 5.5")
        self.assertEqual(printed.count("Type a number, such as"), 3)
        self.assertEqual(printed.count("Write at least a few words"), 1)
        self.assertIn("Score: 1 out of 1", printed)

    def test_wrong_answer_comes_back_after_closing_the_program(self):
        self.practise("10", "a guess", "q")
        # A new run: the next three questions, then the first one again.
        self.assertEqual(practice.load_progress()["queue"][:4], NAMES[1:4] + NAMES[:1])
        printed = self.practise(
            "7.5", "a", "", "2", "b", "", "3", "4.25", "c", "", "11", "d", "q")
        self.assertIn("You have got 4 of 5 completely right so far", printed)
        self.assertEqual(practice.load_progress()["queue"][-1], NAMES[0])

    def test_one_wrong_part_brings_the_question_back(self):
        name = "One die, one free re-roll"
        practice.record({"queue": [name] + [n for n in NAMES if n != name],
                         "right": 0, "asked": 0}, was_right=False)
        self.practise("11", "a", "", "7.50", "b", "", "2", "c", "")
        printed = self.practise("3", "4", "averages")
        self.assertIn("Score: 1 out of 2", printed)
        queue = practice.load_progress()["queue"]
        self.assertEqual(queue.index(name), practice.COMES_BACK_AFTER)

    def test_stopping_before_answering_changes_nothing(self):
        self.practise("11")
        self.assertFalse(self.file.exists())
        self.assertEqual(practice.load_progress()["queue"], NAMES)

    def test_progress_survives_games_being_added_and_removed(self):
        self.file.write_text(
            '{"queue": ["A game since removed", "%s"], "right": 1, "asked": 2}' % NAMES[5])
        queue = practice.load_progress()["queue"]
        self.assertEqual(queue[0], NAMES[5])
        self.assertEqual(sorted(queue), sorted(NAMES))


if __name__ == "__main__":
    unittest.main()
