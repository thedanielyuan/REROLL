"""Practice mode: answer each game yourself before you see the solution.

You type your answers and your reasoning. The program marks the answers, then
shows the solution so you can compare your reasoning with it.

The questions wait in a queue. One you get right goes to the back. One you get
wrong comes back after a few others. The queue is saved after every question, so
it carries on where you left off.

Run it with:  python3 practice.py
"""

import json
import textwrap
from fractions import Fraction
from pathlib import Path

import reroll

PROGRESS_FILE = Path(__file__).with_name("practice_progress.json")
COMES_BACK_AFTER = 3  # how many other questions come before one you got wrong
CENT = Fraction(1, 200)  # half a cent either way, so rounding to a cent is fine

WORTH = "What is the game worth on average, in dollars?"

# For each game on the menu in reroll.py: the question, then its parts. A part is
#   (what to ask, the right answers, how far off you can be)
# A part has two right answers when both are equally good.
QUESTIONS = {
    "Two 10-sided dice: what total do you expect?": (
        "You roll two 10-sided dice.",
        [("What total do you expect on average?", [11], 0)],
    ),
    "Three 4-sided dice: a fair price for the total": (
        "You roll three 4-sided dice and win the total, in dollars.",
        [("What is a fair price to play, in dollars?", [Fraction(15, 2)], 0)],
    ),
    "Coin flips until your first head": (
        "You flip a coin until you see your first head.",
        [("How many flips does it take on average?", [2], 0)],
    ),
    "One die, one free re-roll": (
        "You roll one die and win the number, in dollars. You can re-roll once for "
        "free, but then you must keep the new number.",
        [
            ("Re-roll on what number or less?", [3], 0),
            (WORTH, [Fraction(17, 4)], CENT),
        ],
    ),
    "Win $1 if your die beats your opponent's": (
        "You and an opponent each roll a 6-sided die. You win $1 only if yours is "
        "higher, so a tie wins nothing.",
        [(WORTH, [Fraction(5, 12)], CENT)],
    ),
    "One die, as many re-rolls as you like at $1 each": (
        "You roll one die and win the number you end on, in dollars. You can re-roll "
        "as often as you like, but every re-roll costs $1.",
        [
            ("What is the lowest number you should stop on?", [3, 4], 0),
            (WORTH, [4], CENT),
        ],
    ),
    "First to four coin flips, decided on the seventh": (
        "You flip a coin until either heads or tails has come up four times. The "
        "first flip is heads, and you are told that it takes all seven flips.",
        [("What is the chance that tails wins?", [Fraction(1, 2)], CENT)],
    ),
    "One die, two free re-rolls": (
        "You roll one die and win the number you end on, in dollars. You can re-roll "
        "up to twice for free.",
        [
            ("After the first roll, re-roll on what number or less?", [4], 0),
            ("After the second roll, re-roll on what number or less?", [3], 0),
            (WORTH, [Fraction(14, 3)], CENT),
        ],
    ),
    "One die, one re-roll that costs $1": (
        "You roll one die and win the number you end on, in dollars. You can re-roll "
        "once, but it costs $1.",
        [
            ("Re-roll on what number or less?", [2], 0),
            (WORTH, [Fraction(23, 6)], CENT),
        ],
    ),
    "Two dice added up, one free re-roll of both": (
        "You roll two dice and win the total, in dollars. You can re-roll once for "
        "free, but you must re-roll both dice.",
        [
            ("Re-roll on what total or less?", [6, 7], 0),
            (WORTH, [Fraction(287, 36)], CENT),
        ],
    ),
    "100 rounds with a 20-sided die: when to freeze": (
        "There are 100 rounds with a 20-sided die. Each round, you either roll again, "
        "which earns nothing that round, or freeze your current number and earn it, "
        "in dollars, for that round and every round left.",
        [
            ("At the start, what is the lowest number you should freeze?", [18], 0),
            ("Roughly what is the game worth, in dollars? Within $30 is right.",
             [1773], 30),
        ],
    ),
}


# --- Answers ---


def read_number(text):
    """Turn "4.25", "$4.25", "17/4", "50%" or "1,773" into an exact fraction."""
    text = text.strip().replace("$", "").replace(",", "")
    if text.endswith("%"):
        return Fraction(text[:-1]) / 100
    return Fraction(text)


def ask_number(prompt):
    while True:
        try:
            return read_number(input(f"{prompt} "))
        except (ValueError, ZeroDivisionError):
            print("Type a number, such as 4.25, 17/4 or 50%.")


def ask_reasoning():
    while True:
        reasoning = input("How did you get there? ").strip()
        if reasoning:
            return reasoning
        print("Write at least a few words, as you would say it in an interview.")


def is_right(answer, right_answers, allowed):
    return any(abs(answer - right) <= allowed for right in right_answers)


def written(number):
    """A right answer as you would write it: "3", "4.25" or "about 4.67 (14/3)"."""
    rounded = f"{float(number):.2f}"
    if number == int(number):
        return str(number)
    if number == Fraction(rounded):
        return rounded
    return f"about {rounded} ({number})"


# --- Progress ---


def load_progress():
    """The saved progress, or a fresh start if there is none yet."""
    if PROGRESS_FILE.exists():
        progress = json.loads(PROGRESS_FILE.read_text())
    else:
        progress = {"queue": [], "right": 0, "asked": 0}
    # Games can be added, renamed or removed between runs.
    queue = [name for name in progress["queue"] if name in QUESTIONS]
    queue += [name for name in QUESTIONS if name not in queue]
    progress["queue"] = queue
    return progress


def record(progress, was_right):
    """Move the question at the front of the queue, count it and save."""
    queue = progress["queue"]
    name = queue.pop(0)
    if was_right:
        queue.append(name)
        progress["right"] += 1
    else:
        queue.insert(COMES_BACK_AFTER, name)
    progress["asked"] += 1
    PROGRESS_FILE.write_text(json.dumps(progress, indent=2))


# --- Practice ---


def show_solution(name):
    """Print the game's answer and reasoning, exactly as the menu would."""
    for level_games in reroll.GAMES.values():
        for game_name, play_game, *rules in level_games:
            if game_name == name:
                play_game(*rules)


def ask_question(name):
    """Ask one question and mark it. Return (was it all right, your reasoning)."""
    situation, parts = QUESTIONS[name]
    print()
    print(textwrap.fill(situation, 76))
    print()
    answers = [ask_number(prompt) for prompt, _, _ in parts]
    reasoning = ask_reasoning()

    print()
    points = 0
    for answer, (prompt, right_answers, allowed) in zip(answers, parts):
        if is_right(answer, right_answers, allowed):
            points += 1
            print(f"Right: {prompt}")
        else:
            print(f"Wrong: {prompt}")
        print(f"       It is {' or '.join(written(n) for n in right_answers)}.")
    print(f"Score: {points} out of {len(parts)}")
    return points == len(parts), reasoning


def practise():
    progress = load_progress()
    print("Practice mode. Work each game out before you see the solution.")
    print("Answers can be decimals, fractions or percentages. Round to the cent.")
    while True:
        name = progress["queue"][0]
        was_right, reasoning = ask_question(name)
        record(progress, was_right)
        if not was_right:
            print(f"This one will come back after {COMES_BACK_AFTER} others.")

        print("\n--- Solution ---\n")
        show_solution(name)
        print("\n--- Your reasoning, to compare with the reasons above ---\n")
        print(textwrap.fill(reasoning, 76))

        print(f"\nYou have got {progress['right']} of {progress['asked']} completely right "
              f"so far.")
        if input("Press Enter for the next one, or type q to stop: ").strip() == "q":
            break


def main():
    try:
        practise()
    except (KeyboardInterrupt, EOFError):  # Ctrl-C or Ctrl-D stops at any point
        print()
    print("Your progress is saved. See you next time.")


if __name__ == "__main__":
    main()
