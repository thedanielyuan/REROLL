"""Checks the answer the program prints for each game against the exact answer.

Run it with:  python3 -m unittest
"""

import contextlib
import io
import random
import re
import unittest
from fractions import Fraction
from itertools import product
from unittest import mock

import reroll

# The rules are repeated here, not read from reroll.py, so a mistake there shows up.
# (number on the menu, name, dice added together, re-rolls allowed, cost per re-roll)
GAMES = [
    (4, "One die, one free re-roll", 1, 1, 0),
    (8, "One die, two free re-rolls", 1, 2, 0),
    (9, "One die, one re-roll that costs $1", 1, 1, 1),
    (10, "Two dice added up, one free re-roll of both", 2, 1, 0),
]
MENU_SIZES = {"Easy": 4, "Medium": 6, "Hard": 1}

# The averages come from random games, so they are never exactly right. Five cents
# is over seven times the typical error, so a correct answer won't miss by chance.
TOLERANCE = 0.05


def exact_answer(dice, rerolls, cost):
    """Return the best cutoffs after each roll, and the average winnings, exactly."""
    totals = [sum(faces) for faces in product(range(1, 7), repeat=dice)]
    average = Fraction(sum(totals), len(totals))  # with no re-rolls left
    best = []
    for _ in range(rerolls):
        # Re-roll any total worth less than re-rolling. If one is worth exactly the
        # same, re-rolling it or keeping it are equally good.
        rerolling = average - cost
        below = max(t for t in totals if t < rerolling)
        ties = {t for t in totals if t == rerolling}
        best.insert(0, {below} | ties)
        average = sum(max(t, rerolling) for t in totals) / len(totals)
    return best, average


def play(menu_number):
    """Play one game through the menu and return everything it prints."""
    random.seed(1)  # the same dice every run
    printed = io.StringIO()
    with mock.patch("builtins.input", return_value=str(menu_number)):
        with contextlib.redirect_stdout(printed):
            reroll.main()
    return printed.getvalue()


def program_answer(menu_number):
    """Read a re-roll game's answer: its best cutoffs and average winnings."""
    answer = play(menu_number).split("Best way to play:")[1].split("Why:")[0]
    best = [
        {int(cutoff) for cutoff in re.findall(r"re-roll on (\d+) or less", line)}
        for line in re.findall(r"After roll \d+: (.*)", answer)
    ]
    average = float(re.search(r"You win about \$(\d+\.\d+)", answer)[1])
    return best, average


class GameTests(unittest.TestCase):
    def test_games_match_exact_answers(self):
        for menu_number, name, dice, rerolls, cost in GAMES:
            with self.subTest(game=name):
                best, average = program_answer(menu_number)
                exact_best, exact_average = exact_answer(dice, rerolls, cost)
                self.assertEqual(best, exact_best)
                self.assertAlmostEqual(average, float(exact_average), delta=TOLERANCE)

    def test_menu_sections(self):
        # The menu ends where the chosen game's name appears on a line of its own.
        menu = play(1).split("\nTwo 10-sided dice")[0]
        sizes = {}
        for line in menu.splitlines():
            if line in MENU_SIZES:
                level = line
            elif re.match(r" +\d+\. ", line):
                sizes[level] = sizes.get(level, 0) + 1
        self.assertEqual(sizes, MENU_SIZES)

    def test_every_game_gives_reasons(self):
        for menu_number in range(1, sum(MENU_SIZES.values()) + 1):
            with self.subTest(menu_number=menu_number):
                reasons = play(menu_number).split("Why:")[1]
                self.assertIn("1. ", reasons)
                self.assertIn("2. ", reasons)


class QuestionTests(unittest.TestCase):
    def check(self, menu_number, answer, simulated, tolerance):
        """Compare the printed answer, and the number its simulation came to."""
        printed = " ".join(play(menu_number).split())  # undo the line wrapping
        self.assertIn(f"Answer: {answer}", printed)
        check = printed.split("Check: ")[1].replace(",", "")
        numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", check)]
        self.assertAlmostEqual(numbers[-1], simulated, delta=tolerance)
        return printed

    def test_two_ten_sided_dice(self):
        totals = [a + b for a, b in product(range(1, 11), repeat=2)]
        self.assertEqual(sum(totals) / len(totals), 11)
        self.check(1, "11.", 11, 0.1)

    def test_three_four_sided_dice(self):
        totals = [sum(faces) for faces in product(range(1, 5), repeat=3)]
        self.assertEqual(sum(totals) / len(totals), 7.5)
        self.check(2, "$7.50.", 7.5, TOLERANCE)

    def test_first_head(self):
        average = sum(n * 0.5**n for n in range(1, 200))
        self.assertAlmostEqual(average, 2)
        self.check(3, "2 flips.", 2, TOLERANCE)

    def test_higher_die(self):
        wins = sum(a > b for a, b in product(range(1, 7), repeat=2))
        self.assertEqual(Fraction(wins, 36), Fraction(5, 12))
        self.check(5, "about $0.42 (exactly 5/12 of a dollar)", 5 / 12, 0.02)

    def test_endless_rerolls(self):
        worth = 0.0  # repeat "keep it or pay $1 to go again" until it settles
        for _ in range(1000):
            worth = sum(max(face, worth - 1) for face in range(1, 7)) / 6
        self.assertAlmostEqual(worth, 4)  # so a 3 is worth the same as re-rolling
        self.check(6, "$4.00. Best way to play: stop on 3 to 6, or stop on 4 to 6 "
                      "(equally good).", worth, TOLERANCE)

    def test_seventh_flip(self):
        # Every match starting with heads that is level after six flips.
        level = [
            flips for flips in product("HT", repeat=7)
            if flips[0] == "H" and flips[:6].count("H") == 3
        ]
        tails = sum(flips[6] == "T" for flips in level)
        self.assertEqual(Fraction(tails, len(level)), Fraction(1, 2))
        printed = self.check(7, "1/2, or 50%.", 50, 2)
        # Without knowing about the seventh flip: 4 or more tails in the next six.
        unknown = sum(f.count("T") >= 4 for f in product("HT", repeat=6))
        self.assertIn(f"chance {unknown}/64", printed)

    def test_freeze(self):
        # best[left] is the worth of holding each number with that many rounds left.
        best = {0: [0.0] * 21}
        lowest = {}
        for left in range(1, 101):
            rolling = sum(best[left - 1][1:]) / 20
            best[left] = [max(number * left, rolling) for number in range(21)]
            lowest[left] = min(n for n in range(1, 21) if n * left >= rolling)
        worth = best[100][0]  # you start with no number
        printed = self.check(
            11, f"Freeze as soon as you have {lowest[100]} or more. "
                f"That earns about ${worth:,.0f} a game.", worth, 5)
        for left in range(2, 100):
            if lowest[left] != lowest[left + 1]:
                self.assertIn(f"{lowest[left]} with {left} left", printed)


if __name__ == "__main__":
    unittest.main()
