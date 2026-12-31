"""Finds the best way to play a dice game, and plays it many times to show it.

You roll, then either keep the result or re-roll. You win the number you end
on, in dollars. Pick which version of the game to solve from the menu.

The best way to play is worked out exactly from the chance of each roll. The
simulated averages beside it come from playing the game, so they wobble a
little from run to run and are there to check the exact ones.

Run it with:  python3 reroll.py
"""

import random
from collections import Counter
from fractions import Fraction

# To add a game, copy a line and change it:
#   (name, number of dice added together, re-rolls allowed, cost per re-roll)
GAMES = [
    ("One die, one free re-roll", 1, 1, 0),
    ("One die, two free re-rolls", 1, 2, 0),
    ("One die, one re-roll that costs $1", 1, 1, 1),
    ("Two dice added up, one free re-roll of both", 2, 1, 0),
]

SIDES = 6
TRIALS = 100_000  # games played for each way of playing


def roll(dice):
    return sum(random.randint(1, SIDES) for _ in range(dice))


def chances(dice):
    """The exact chance of each total, as fractions so that ties are real ties."""
    ways = Counter({0: 1})
    for _ in range(dice):
        added = Counter()
        for total, count in ways.items():
            for side in range(1, SIDES + 1):
                added[total + side] += count
        ways = added
    return {total: Fraction(count, SIDES**dice) for total, count in ways.items()}


def play(rolls, cutoffs, cost):
    """Winnings from one game: re-roll while each roll is at or below its cutoff."""
    paid = 0
    for result, cutoff in zip(rolls, cutoffs):
        if result > cutoff:
            return result - paid
        paid += cost
    return rolls[len(cutoffs)] - paid


def solve(dice, rerolls, cost):
    """Return (simulated averages, exact averages, best cutoffs) for each roll
    you can re-roll. The exact averages alone decide which cutoffs are best."""
    odds = chances(dice)
    price = Fraction(str(cost))  # through str, so a cost of 0.10 is exactly 1/10

    # Every way of playing gets the same dice, so none wins by being luckier.
    games = [[roll(dice) for _ in range(rerolls + 1)] for _ in range(TRIALS)]

    # Work backwards: whether to re-roll now depends on how well you play later.
    steps = []
    later = []
    worth = sum(total * chance for total, chance in odds.items())  # of the next roll
    for _ in range(rerolls):
        simulated = {}
        exact = {}
        for cutoff in range(dice - 1, dice * SIDES + 1):
            cutoffs = [cutoff] + later
            simulated[cutoff] = sum(play(g, cutoffs, cost) for g in games) / TRIALS
            exact[cutoff] = sum(
                chance * (total if total > cutoff else worth - price)
                for total, chance in odds.items()
            )
        worth = max(exact.values())
        best = [c for c, average in exact.items() if average == worth]
        steps.insert(0, (simulated, exact, best))
        later.insert(0, best[0])
    return steps


def describe(cutoff, dice):
    if cutoff < dice:
        return "never re-roll"
    if cutoff == dice * SIDES:
        return "always re-roll"
    return f"re-roll on {cutoff} or less"


def choose_game():
    print("Which game are you playing?\n")
    for number, (name, *_) in enumerate(GAMES, 1):
        print(f"  {number}. {name}")
    while True:
        answer = input(f"\nType a number from 1 to {len(GAMES)}: ").strip()
        if answer in [str(n) for n in range(1, len(GAMES) + 1)]:
            return GAMES[int(answer) - 1]
        print("That isn't on the list.")


def main():
    name, dice, rerolls, cost = choose_game()
    steps = solve(dice, rerolls, cost)

    print(f"\n{name}")
    print(f"Average winnings for each way of playing, over {TRIALS:,} simulated")
    print("games and worked out exactly (the exact average decides which is best):")
    for number, (simulated, exact, best) in enumerate(steps, 1):
        heading = f"After roll {number}:"
        print(f"\n  {heading:<25}{'simulated':>10}{'exact':>9}")
        for cutoff in exact:
            marker = "  <-- best" if cutoff in best else ""
            played = f"${simulated[cutoff]:.3f}"
            worked_out = f"${float(exact[cutoff]):.3f}"
            print(f"    {describe(cutoff, dice):<23}{played:>10}{worked_out:>9}{marker}")

    print("\nBest way to play:")
    for number, (_, _, best) in enumerate(steps, 1):
        options = ", or ".join(describe(cutoff, dice) for cutoff in best)
        tie = " (equally good)" if len(best) > 1 else ""
        print(f"  After roll {number}: {options}{tie}")
    _, exact, best = steps[0]
    print(f"You win about ${float(exact[best[0]]):.2f} per game on average.")


if __name__ == "__main__":
    main()
