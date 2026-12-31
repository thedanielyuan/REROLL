"""Finds the best way to play a dice game, by playing it many times.

The game: roll one die. Keep it, or re-roll once and take the second roll.
You win the number you end on, in dollars.

Run it with:  python3 reroll.py
"""

import random

SIDES = 6
GAMES = 100_000  # games played per rule


def play(cutoff):
    """Play one game, re-rolling if the first roll is `cutoff` or less."""
    roll = random.randint(1, SIDES)
    if roll <= cutoff:
        roll = random.randint(1, SIDES)
    return roll


def average_winnings(cutoff):
    return sum(play(cutoff) for _ in range(GAMES)) / GAMES


def describe(cutoff):
    if cutoff == 0:
        return "never re-roll"
    if cutoff == SIDES:
        return "always re-roll"
    return f"re-roll on {cutoff} or less"


def main():
    results = {cutoff: average_winnings(cutoff) for cutoff in range(SIDES + 1)}
    best = max(results, key=results.get)

    print(f"Average winnings over {GAMES:,} games per rule:\n")
    for cutoff, average in results.items():
        marker = "  <-- best" if cutoff == best else ""
        print(f"  {describe(cutoff):<22} ${average:.2f}{marker}")

    print(f"\nBest way to play: {describe(best)}.")
    print(f"You win about ${results[best]:.2f} per game on average.")


if __name__ == "__main__":
    main()
