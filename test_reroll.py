"""Checks each game's best strategy and average winnings against the exact answer.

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
    (1, "One die, one free re-roll", 1, 1, 0),
    (2, "One die, two free re-rolls", 1, 2, 0),
    (3, "One die, one re-roll that costs $1", 1, 1, 1),
    (4, "Two dice added up, one free re-roll of both", 2, 1, 0),
]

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


def program_answer(menu_number):
    """Play one game through the menu and read the answer it prints."""
    printed = io.StringIO()
    with mock.patch("builtins.input", return_value=str(menu_number)):
        with contextlib.redirect_stdout(printed):
            reroll.main()
    answer = printed.getvalue().split("Best way to play:")[1]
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
                random.seed(1)  # the same dice every run
                best, average = program_answer(menu_number)
                exact_best, exact_average = exact_answer(dice, rerolls, cost)
                self.assertEqual(best, exact_best)
                self.assertAlmostEqual(average, float(exact_average), delta=TOLERANCE)


if __name__ == "__main__":
    unittest.main()
