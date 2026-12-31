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


def play(menu_number, *answers):
    """Play one game through the menu and return everything it prints.

    The answers are for the questions it asks about your own roll. It then gets
    an empty one, which finishes."""
    random.seed(1)  # the same dice every run
    printed = io.StringIO()
    with mock.patch("builtins.input", side_effect=[str(menu_number), *answers, ""]):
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
        check = printed.split("Check: ")[1].split("Safe or aggressive?")[0]
        check = check.replace(",", "")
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


def risk_table(printed):
    """Read the comparison: {label: (average, swing, low chance, high chance)}."""
    rows = re.findall(
        r"^  (\w.*?) +\$([\d,.]+) +\$([\d,.]+) +([\d.]+)% +([\d.]+)%$", printed, re.M)
    return {
        label: tuple(float(n.replace(",", "")) for n in numbers)
        for label, *numbers in rows
    }


def summary(outcomes, low, high):
    """What a table row should say, given (winnings, chance) pairs."""
    average = sum(won * chance for won, chance in outcomes)
    variance = sum((won - average) ** 2 * chance for won, chance in outcomes)
    return (
        average,
        variance**0.5,
        100 * sum(chance for won, chance in outcomes if won <= low),
        100 * sum(chance for won, chance in outcomes if won >= high),
    )


class RiskTests(unittest.TestCase):
    def assert_row(self, row, expected):
        for shown, exact in zip(row, expected, strict=True):
            self.assertAlmostEqual(shown, exact, delta=0.0501)
        self.assertAlmostEqual(row[0], expected[0], delta=0.00501)
        self.assertAlmostEqual(row[1], expected[1], delta=0.00501)

    def test_reroll_games(self):
        for menu_number, name, dice, rerolls, cost in GAMES:
            with self.subTest(game=name):
                low, high = {1: (2, 5), 2: (5, 9)}[dice]
                rolls = [sum(f) for f in product(range(1, 7), repeat=dice)]
                totals = sorted(set(rolls))
                chance = {t: rolls.count(t) / len(rolls) for t in totals}
                # Every way of playing there is: any set of totals to keep each time.
                keeps = [
                    {t for t, keep in zip(totals, chosen) if keep}
                    for chosen in product([True, False], repeat=len(totals))
                ]
                every = []
                for plan in product(keeps, repeat=rerolls):
                    outcomes, reached, paid = [], 1, 0
                    for keep in [*plan, totals]:
                        outcomes += [(t - paid, reached * chance[t]) for t in keep]
                        reached *= sum(chance[t] for t in totals if t not in keep)
                        paid += cost
                    every.append(summary(outcomes, low, high))
                table = risk_table(play(menu_number))
                safe = next(row for label, row in table.items() if "Safe" in label)
                best = next(r for label, r in table.items() if "est average" in label)
                self.assert_row(safe, min(every, key=lambda r: (round(r[2], 6), -r[0])))
                self.assert_row(
                    table["Aggressive"],
                    max(every, key=lambda r: (round(r[3], 6), r[0])))
                self.assertAlmostEqual(best[0], max(r[0] for r in every), delta=0.00501)

    def test_endless_rerolls(self):
        rows = {}
        for lowest in range(1, 7):
            again = (lowest - 1) / 6
            rows[lowest] = summary(
                [(face - paid, again**paid / 6)
                 for paid in range(300) for face in range(lowest, 7)], 2, 5)
        self.assertEqual(min(rows, key=lambda n: rows[n][2]), 3)
        self.assertEqual(max(rows, key=lambda n: rows[n][3]), 5)
        table = risk_table(play(6))
        self.assert_row(table["Safe and best average"], rows[3])
        self.assert_row(table["Also best average"], rows[4])
        self.assert_row(table["Aggressive"], rows[5])

    def test_freeze(self):
        rows = {}
        for lowest in range(1, 21):
            again = (lowest - 1) / 20
            outcomes = [
                (face * (100 - rolls), again ** (rolls - 1) / 20)
                for rolls in range(1, 99) for face in range(lowest, 21)
            ]
            # Down to the last round, so take whatever the 99th roll gives.
            outcomes += [(face, again**98 / 20) for face in range(1, 21)]
            rows[lowest] = summary(outcomes, 1500, 1900)
        self.assertEqual(min(rows, key=lambda n: rows[n][2]), 17)
        self.assertEqual(max(rows, key=lambda n: rows[n][3]), 20)
        table = risk_table(play(11))
        self.assert_row(table["Safe"], rows[17])
        self.assert_row(table["Aggressive"], rows[20])
        self.assertGreater(table["Best average"][0], max(r[0] for r in rows.values()))


class AdviceTests(unittest.TestCase):
    def check(self, menu_number, stop, go, cases):
        """Compare the advice, and what each choice is worth, with the exact ones.

        cases is a list of (answers, worth of stopping, worth of going on)."""
        answers = [str(answer) for case in cases for answer in case[0]]
        _, *advice = play(menu_number, *answers).split("\nAdvice: ")
        for (answers, keep, again), printed in zip(cases, advice, strict=True):
            with self.subTest(menu_number=menu_number, answers=answers):
                if abs(keep - again) < 1e-9:
                    expected = f"{stop} or {go}"
                else:
                    expected = stop if keep > again else go
                self.assertEqual(printed.split(".")[0], expected)
                for choice, worth in [(stop, keep), (go, again)]:
                    shown = re.search(
                        rf"^  {choice.capitalize()} +(?:about )?\$([\d,.]+)",
                        printed, re.M)[1]
                    self.assertAlmostEqual(
                        float(shown.replace(",", "")), worth, delta=0.00501)

    def test_reroll_games(self):
        for menu_number, _, dice, rerolls, cost in GAMES:
            cases = []
            for left in range(1, rerolls + 1):
                again = float(exact_answer(dice, left - 1, cost)[1] - cost)
                for total in range(dice, dice * 6 + 1):
                    answers = [total, left] if rerolls > 1 else [total]
                    cases.append((answers, total, again))
            self.check(menu_number, "keep it", "re-roll", cases)

    def test_no_rerolls_left(self):
        self.assertIn("Advice: keep it. You have no re-rolls left", play(8, "1", "0"))

    def test_endless_rerolls(self):
        self.check(6, "keep it", "re-roll", [([n], n, 3) for n in range(1, 7)])

    def test_freeze(self):
        rolling = {1: 0.0}
        for left in range(2, 101):
            rolling[left] = sum(
                max(n * (left - 1), rolling[left - 1]) for n in range(1, 21)) / 20
        self.check(11, "freeze", "roll again", [
            ([number, left], number * left, rolling[left])
            for left in [1, 2, 3, 10, 50, 99] for number in range(1, 21)
        ])

    def test_risk_and_styles(self):
        printed = " ".join(play(4, "3").split())
        self.assertIn("more 50.0% of the time, the same 16.7% and less 33.3%", printed)
        self.assertIn("Safe play would keep it. Aggressive play would re-roll.", printed)

    def test_game_functions_never_ask_for_input(self):
        for games in reroll.GAMES.values():
            for name, play_game, *rules in games:
                with self.subTest(game=name):
                    with mock.patch("builtins.input", side_effect=AssertionError):
                        with contextlib.redirect_stdout(io.StringIO()):
                            play_game(*rules)

    def test_asks_again_until_it_gets_a_possible_roll(self):
        printed = play(4, "7", "three", "6")
        self.assertEqual(printed.count("That isn't one of the choices."), 2)
        self.assertIn("Advice: keep it.", printed)

    def test_stops_when_input_ends(self):
        with mock.patch("builtins.input", side_effect=["4", EOFError]):
            with contextlib.redirect_stdout(io.StringIO()):
                reroll.main()


if __name__ == "__main__":
    unittest.main()
