"""Finds the best way to play a dice game, by playing it many times.

You roll, then either keep the result or re-roll. You win the number you end
on, in dollars. Pick which version of the game to solve from the menu.

Run it with:  python3 reroll.py
"""

import random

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
TIE = 0.015  # averages closer than this (in dollars) count as equally good


def roll(dice):
    return sum(random.randint(1, SIDES) for _ in range(dice))


def play(rolls, cutoffs, cost):
    """Winnings from one game: re-roll while each roll is at or below its cutoff."""
    paid = 0
    for result, cutoff in zip(rolls, cutoffs):
        if result > cutoff:
            return result - paid
        paid += cost
    return rolls[len(cutoffs)] - paid


def solve(dice, rerolls, cost):
    """Return one (averages, best cutoffs) pair for each roll you can re-roll."""
    # Every way of playing gets the same dice, so none wins by being luckier.
    games = [[roll(dice) for _ in range(rerolls + 1)] for _ in range(TRIALS)]

    # Work backwards: whether to re-roll now depends on how well you play later.
    steps = []
    later = []
    for _ in range(rerolls):
        averages = {}
        for cutoff in range(dice - 1, dice * SIDES + 1):
            cutoffs = [cutoff] + later
            averages[cutoff] = sum(play(g, cutoffs, cost) for g in games) / TRIALS
        top = max(averages.values())
        best = [c for c, average in averages.items() if top - average < TIE]
        steps.insert(0, (averages, best))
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
    print(f"Average winnings over {TRIALS:,} games for each way of playing:")
    for number, (averages, best) in enumerate(steps, 1):
        print(f"\n  After roll {number}:")
        for cutoff, average in averages.items():
            marker = "  <-- best" if cutoff in best else ""
            print(f"    {describe(cutoff, dice):<23} ${average:.2f}{marker}")

    print("\nBest way to play:")
    for number, (_, best) in enumerate(steps, 1):
        options = ", or ".join(describe(cutoff, dice) for cutoff in best)
        tie = " (equally good)" if len(best) > 1 else ""
        print(f"  After roll {number}: {options}{tie}")
    averages, best = steps[0]
    print(f"You win about ${averages[best[0]]:.2f} per game on average.")


if __name__ == "__main__":
    main()
