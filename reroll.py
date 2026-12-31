"""Answers dice and coin games, with the reasoning, and plays them to check.

Pick a game from the easy, medium or hard section of the menu. Every answer is
worked out exactly and followed by the reasons behind it.

In the re-roll games you roll, then either keep the result or re-roll, and win
the number you end on, in dollars. The other games are questions.

The games where you make a choice also compare safe and aggressive play, then
let you type in your own roll and tell you what to do with it.

The simulated averages come from playing each game many times, so they wobble a
little from run to run and are there to check the exact answers.

Run it with:  python3 reroll.py
"""

import random
import textwrap
from collections import Counter
from fractions import Fraction
from itertools import product

SIDES = 6  # on each die in the re-roll games
TRIALS = 100_000  # games played to check each answer
ENDLESS = 200  # re-rolls that count as "as many as you like": nobody gets this far


def money(amount):
    """Dollars and cents, saying "about" when that isn't the exact amount."""
    about = "" if Fraction(str(amount)) * 100 % 1 == 0 else "about "
    return f"{about}${float(amount):,.2f}"


def span(low, high):
    return f"{low}" if low == high else f"{low} to {high}"


def in_words(count):
    words = ["zero", "one", "two", "three", "four", "five", "six"]
    return words[count] if count < len(words) else str(count)


def show_reasons(reasons):
    """Print numbered reasons. Any lines after a reason's first are a list."""
    print("\nWhy:")
    for number, reason in enumerate(reasons, 1):
        first, *items = reason.split("\n")
        print(textwrap.fill(first, 76, initial_indent=f"  {number}. ",
                            subsequent_indent="     "))
        for item in items:
            print(textwrap.fill(item, 76, initial_indent="     - ",
                                subsequent_indent="       "))


def show(question, answer, reasons, check):
    print(textwrap.fill(question, 76))
    print()
    print(textwrap.fill(f"Answer: {answer}", 76))
    show_reasons(reasons)
    print()
    print(textwrap.fill(f"Check: {check}", 76))


# --- Safe and aggressive play, and advice on your own roll ---

# These work on "results": a dict of every amount a way of playing can win, and
# the exact chance of each.


def average_of(results):
    return sum(amount * chance for amount, chance in results.items())


def chance_of(results, wanted):
    return sum(chance for amount, chance in results.items() if wanted(amount))


def swing_of(results):
    """The standard deviation: how far a typical game lands from the average."""
    average = average_of(results)
    squares = sum(
        (amount - average) ** 2 * chance for amount, chance in results.items()
    )
    return float(squares) ** 0.5


def percent(chance):
    return f"{float(chance):.1%}"


def compare_risk(plans, safe, best, aggressive, low, high, safe_why, aggressive_why,
                 cost=0):
    """Compare ways of playing by risk as well as average winnings.

    plans maps the description of each way of playing to its results. safe and
    aggressive are descriptions, and best is a list of them, in case of ties."""
    labels = {}
    for plan, label in [(safe, "Safe"), (best[0], "Best average"),
                        *((plan, "Also best average") for plan in best[1:]),
                        (aggressive, "Aggressive")]:
        labels.setdefault(plan, []).append(label)
    labels = {
        plan: " and ".join(names).capitalize() for plan, names in labels.items()
    }

    def is_low(amount):
        return amount <= low

    def is_high(amount):
        return amount >= high

    print("\nSafe or aggressive?")
    for plan, label in labels.items():
        print(textwrap.fill(f"{label}: {plan}", 76,
                            initial_indent="  ", subsequent_indent="      "))
    print(f"\n  {'':<27}{'average':>10}{'swing':>10}{'low':>8}{'high':>8}")
    for plan, label in labels.items():
        results = plans[plan]
        print(f"  {label:<27}"
              f"{f'${float(average_of(results)):,.2f}':>10}"
              f"{f'${swing_of(results):,.2f}':>10}"
              f"{percent(chance_of(results, is_low)):>8}"
              f"{percent(chance_of(results, is_high)):>8}")

    def switch(plan, sides):
        """What changes if you play this way instead of for the best average."""
        old, new = plans[best[0]], plans[plan]
        changes = [
            f"{name} results go from {percent(chance_of(old, wanted))} to "
            f"{percent(chance_of(new, wanted))}" for name, wanted in sides
        ]
        cost = float(average_of(old) - average_of(new))
        return (f"{', '.join(changes)}, and you give up ${cost:,.2f} a game on "
                f"average.")

    reasons = [
        f"A low result is {money(low)} or less. A high result is {money(high)} or "
        f"more{', after taking off what you paid to re-roll' if cost else ''}.",
        "Swing is how far a typical game lands from the average (the standard "
        "deviation). A bigger swing means a less predictable game.",
        f"Safe means the smallest chance of a low result. {safe_why}",
        f"Aggressive means the biggest chance of a high result. {aggressive_why}",
    ]
    if safe in best:
        reasons.append("Safe play already has the best average here, so playing "
                       "safe costs you nothing.")
    else:
        reasons.append("Safe instead of best average: "
                       + switch(safe, [("low", is_low)]))
    if aggressive in best:
        reasons.append("Aggressive play already has the best average here.")
    else:
        reasons.append("Aggressive instead of best average: " + switch(
            aggressive, [("high", is_high), ("low", is_low)]))
    reasons.append("Playing many times? Go for the best average. Playing once? Safe "
                   "is for when a low result would hurt, and aggressive is for when "
                   "only a high result will do.")
    show_reasons(reasons)


def ask(question, low, high):
    """A whole number from low to high, or None if they are finished."""
    while True:
        try:
            answer = input(f"{question} ({span(low, high)}, or Enter to finish): ")
        except EOFError:
            print()
            return None
        if not answer.strip():
            return None
        if answer.strip() in [str(n) for n in range(low, high + 1)]:
            return int(answer)
        print("That isn't one of the choices.")


def advise(stop, go, keep, again, working, results, safe_stops, aggressive_stops):
    """Say whether to stop or go on, what each is worth on average, and why.

    stop and go name the two choices, keep and again are what they are worth, and
    results is what can happen if you go on."""
    if keep == again:
        advice = f"{stop} or {go}. They are worth the same on average"
        verdict = (f"{money(keep)} = {money(again)}, so it's a tie. If you want less "
                   f"risk, {stop}, because that is certain.")
    else:
        advice = stop if keep > again else go
        gap = abs(keep - again)
        verdict = (f"{money(max(keep, again))} - {money(min(keep, again))} = "
                   f"{money(gap)} more on average, so {advice}.")
    print(f"\nAdvice: {advice}.")
    width = max(len(stop), len(go)) + 2
    print(f"  {stop.capitalize():<{width}}{money(keep)} for certain")
    print(f"  {go.capitalize():<{width}}{money(again)} on average")

    better = chance_of(results, lambda amount: amount > keep)
    worse = chance_of(results, lambda amount: amount < keep)
    if safe_stops == aggressive_stops:
        styles = f"Safe and aggressive play would both {stop if safe_stops else go}."
    else:
        styles = (f"Safe play would {stop if safe_stops else go}. Aggressive play "
                  f"would {stop if aggressive_stops else go}.")
    show_reasons(working + [
        verdict,
        f"The risk: if you {go}, you end up with more {percent(better)} of the "
        f"time, the same {percent(1 - better - worse)} and less {percent(worse)}.",
        styles,
    ])
    print()


# --- Re-roll games ---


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


def describe_plan(cutoffs, dice):
    if len(cutoffs) == 1:
        return describe(cutoffs[0], dice)
    return ", then ".join(
        f"{describe(cutoff, dice)} after roll {number}"
        for number, cutoff in enumerate(cutoffs, 1)
    )


def reroll_results(odds, cutoffs, price, paid=0):
    """The results of re-rolling while each roll is at or below its cutoff."""
    results = Counter()
    reached = Fraction(1)  # the chance of getting as far as this roll
    for cutoff in [*cutoffs, 0]:  # you have to keep the last roll
        for total, chance in odds.items():
            if total > cutoff:
                results[total - paid] += reached * chance
        reached *= chance_of(odds, lambda total: total <= cutoff)
        paid += price
    return results


def low_and_high(dice):
    """Low is the bottom third of rolls, or as near as fits in it. High is the
    same at the top."""
    odds = chances(dice)
    low = dice
    while chance_of(odds, lambda total: total <= low + 1) <= Fraction(1, 3):
        low += 1
    return low, dice * (SIDES + 1) - low


def likeliest(plans, wanted):
    """The way of playing most likely to get a wanted result. If some are equally
    likely to, the one with the best average."""
    return max(plans, key=lambda plan: (chance_of(plans[plan], wanted),
                                        average_of(plans[plan])))


def cutoffs_for(dice, rerolls, cost, wanted):
    """The cutoffs most likely to end on a wanted result."""
    odds = chances(dice)
    price = Fraction(str(cost))
    later = ()
    for number in range(rerolls, 0, -1):
        # What you paid to get to this roll counts towards the result.
        later = likeliest({
            (cutoff, *later): reroll_results(
                odds, (cutoff, *later), price, (number - 1) * price)
            for cutoff in range(dice - 1, dice * SIDES + 1)
        }, wanted)
    return later


def advise_on_rerolls(dice, rerolls, cost, steps, safe, aggressive):
    odds = chances(dice)
    price = Fraction(str(cost))
    what = "What did you roll?" if dice == 1 else "What did your dice add up to?"
    while True:
        total = ask(what, dice, dice * SIDES)
        if total is None:
            return
        left = 1
        if rerolls > 1:
            left = ask("How many re-rolls do you have left?", 0, rerolls)
            if left is None:
                return
        if left == 0:
            print(f"\nAdvice: keep it. You have no re-rolls left, so you win your "
                  f"{total}.\n")
            continue

        step = rerolls - left
        again = steps[step][1][dice * SIDES]  # with the cost taken off
        later = [best[0] for _, _, best in steps[step + 1:]]
        worth = f"Re-roll: {money(again + price)} on average"
        if later:
            worth += (f", if you play on the best way ("
                      f"{', then '.join(describe(c, dice) for c in later)})")
        if cost:
            worth += f". Take off the {money(cost)} it costs: {money(again)}"
        working = [f"Keep: you have {total}, so that is {money(total)}.", f"{worth}."]
        if cost and step:
            working.append("What you already paid is gone either way, so it doesn't "
                           "change the choice.")
        advise("keep it", "re-roll", Fraction(total), again, working,
               reroll_results(odds, later, price, price),
               total > safe[step], total > aggressive[step])


def explain_rerolls(dice, rerolls, cost, steps):
    """The reasons behind the best way to play, from the last roll to the first."""
    _, exact, _ = steps[-1]
    rolled = "one die averages" if dice == 1 else f"{in_words(dice)} dice average"
    reasons = [
        f"Start from the end. With no re-rolls left you keep whatever you get, "
        f"and {rolled} {money(exact[dice - 1])}."
    ]
    odds = chances(dice)
    for number in range(rerolls, 0, -1):
        _, exact, best = steps[number - 1]
        again = exact[dice * SIDES]  # always re-rolling, with the cost taken off
        worth = f"rolling again is worth {money(again)} on average"
        if cost:
            worth += f", after paying {money(cost)} for it"

        cutoff = best[0]
        if cutoff < dice:
            reasons.append(
                f"After roll {number}: {worth}. No roll is worth less than that, "
                f"so never re-roll. The average stays {money(exact[cutoff])}."
            )
            continue
        rule = f"So re-roll anything lower, which is {cutoff} or less, and keep the rest."
        if len(best) > 1:
            rule += f" A {best[1]} is worth exactly the same, so either choice is fine."
        reasons.append(f"After roll {number}: {worth}. {rule}")

        keep = sum(chance for total, chance in odds.items() if total > cutoff)
        kept = sum(t * chance for t, chance in odds.items() if t > cutoff) / keep
        reasons.append(
            f"That means you keep {span(cutoff + 1, dice * SIDES)} with chance {keep}, "
            f"worth {money(kept)} on average, and re-roll with chance {1 - keep}, "
            f"worth {money(again)}. Together: {keep} x ${float(kept):.2f} + "
            f"{1 - keep} x ${float(again):.2f} = {money(exact[cutoff])}."
        )
    return reasons


def reroll_game(dice, rerolls, cost):
    steps = solve(dice, rerolls, cost)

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
    show_reasons(explain_rerolls(dice, rerolls, cost, steps))

    low, high = low_and_high(dice)
    safe = cutoffs_for(dice, rerolls, cost, lambda amount: amount > low)
    aggressive = cutoffs_for(dice, rerolls, cost, lambda amount: amount >= high)
    ties = list(product(*(best for _, _, best in steps)))
    compare_risk(
        {
            describe_plan(cutoffs, dice): reroll_results(
                chances(dice), cutoffs, Fraction(str(cost)))
            for cutoffs in [safe, *ties, aggressive]
        },
        describe_plan(safe, dice),
        [describe_plan(cutoffs, dice) for cutoffs in ties],
        describe_plan(aggressive, dice),
        low, high,
        "So stop once your result isn't low, because rolling again could make it low.",
        "So keep going until your result is high, for as long as it still can be.",
        cost,
    )
    return lambda: advise_on_rerolls(dice, rerolls, cost, steps, safe, aggressive)


def advise_on_endless_rerolls(cost, worth, best, safe, aggressive):
    price = Fraction(str(cost))
    results = reroll_results(chances(1), [best - 1] * ENDLESS, price, price)
    while (number := ask("What did you roll?", 1, SIDES)) is not None:
        advise(
            "keep it", "re-roll", Fraction(number), worth - price,
            [
                f"Keep: you have {number}, so that is {money(number)}.",
                f"Re-roll: a fresh go is worth {money(worth)} on average. Take off "
                f"the {money(cost)} it costs: {money(worth - price)}.",
                "What you already paid is gone either way, so it doesn't change the "
                "choice.",
            ],
            results, number >= safe, number >= aggressive,
        )


def endless_reroll_game(cost):
    """One die, with as many re-rolls as you like at the same cost each."""
    price = Fraction(str(cost))
    averages = {}
    lines = []
    for lowest in range(1, SIDES + 1):
        stops = SIDES - lowest + 1  # how many faces you stop on
        win = Fraction(lowest + SIDES, 2)
        paid_rolls = Fraction(SIDES, stops) - 1  # the first roll is free
        averages[lowest] = win - paid_rolls * price
        lines.append(
            f"Stop on {span(lowest, SIDES)}: win {money(win)}, pay "
            f"{money(paid_rolls * price)}, leaving {money(averages[lowest])}."
        )
    worth = max(averages.values())
    best = [lowest for lowest, average in averages.items() if average == worth]

    total = 0
    for _ in range(TRIALS):
        result = random.randint(1, SIDES)
        while result < best[0]:
            total -= cost
            result = random.randint(1, SIDES)
        total += result

    rules = ", or ".join(f"stop on {span(lowest, SIDES)}" for lowest in best)
    tie = " (equally good)" if len(best) > 1 else ""
    show(
        f"You roll one die and win the number you end on, in dollars. You can "
        f"re-roll as often as you like, but every re-roll costs {money(cost)}. "
        f"What is the game worth?",
        f"{money(worth)}. Best way to play: {rules}{tie}.",
        [
            "Re-rolls never run out, so you face the same choice after every roll. "
            "The best plan is to pick the numbers you stop on and stick to them.",
            f"The fewer numbers you stop on, the more you win but the longer it "
            f"takes. Stopping on 2 of the {SIDES} faces takes {SIDES}/2 = "
            f"{SIDES // 2} rolls on average, and all but the first are paid for.",
            "Here is every plan:\n" + "\n".join(lines),
            f"The most any plan leaves is {money(worth)}. It fits: rolling again is "
            f"worth {money(worth)} minus {money(cost)}, which is "
            f"{money(worth - price)}, so you re-roll anything below that and keep "
            f"anything above it." + (
                f" A {best[0]} is worth exactly the same, so either choice is fine."
                if len(best) > 1 else ""
            ),
        ],
        f"over {TRIALS:,} simulated games the average was ${total / TRIALS:.3f}.",
    )

    odds = chances(1)
    results = {
        lowest: reroll_results(odds, [lowest - 1] * ENDLESS, price) for lowest in averages
    }
    low, high = low_and_high(1)
    safe = likeliest(results, lambda amount: amount > low)
    aggressive = likeliest(results, lambda amount: amount >= high)
    plans = {lowest: f"stop on {span(lowest, SIDES)}" for lowest in averages}
    compare_risk(
        {plans[lowest]: results[lowest] for lowest in averages},
        plans[safe], [plans[lowest] for lowest in best], plans[aggressive], low, high,
        "Stopping on less keeps low rolls. Holding out for more means paying for "
        "more re-rolls.",
        f"Stopping on less settles too soon. Each re-roll also takes "
        f"{money(cost)} off, so holding out for more doesn't help either.",
        cost,
    )

    return lambda: advise_on_endless_rerolls(
        cost, worth, best[0], safe, aggressive)


# --- Questions ---


def average_total(dice, sides):
    """The exact average total, the reasons for it and a simulated average."""
    one = Fraction(1 + sides, 2)
    reasons = [
        f"Every face of a {sides}-sided die is equally likely, so one die averages "
        f"halfway between 1 and {sides}: (1 + {sides}) / 2 = {float(one):g}.",
        f"Averages add up, so {in_words(dice)} dice average {dice} x {float(one):g} = "
        f"{float(dice * one):g}.",
    ]
    total = sum(random.randint(1, sides) for _ in range(TRIALS * dice))
    return dice * one, reasons, total / TRIALS


def expected_total(dice, sides):
    average, reasons, simulated = average_total(dice, sides)
    show(
        f"You roll {in_words(dice)} {sides}-sided dice. What total do you expect?",
        f"{float(average):g}.",
        reasons,
        f"over {TRIALS:,} simulated games the average total was {simulated:.3f}.",
    )


def fair_price(dice, sides):
    average, reasons, simulated = average_total(dice, sides)
    show(
        f"You roll {in_words(dice)} {sides}-sided dice and win the total, in dollars. What is "
        f"a fair price to play?",
        f"{money(average)}.",
        reasons + [
            f"A price is fair when neither side gains in the long run, so it equals "
            f"the average win: {money(average)}. Pay less and you come out ahead, "
            f"pay more and you lose over time."
        ],
        f"over {TRIALS:,} simulated games the average win was ${simulated:.3f}.",
    )


def first_head():
    flips = 0
    for _ in range(TRIALS):
        flips += 1
        while random.random() < 0.5:  # tails, so flip again
            flips += 1
    show(
        "On average, how many coin flips does it take to see your first head?",
        "2 flips.",
        [
            "You always make the first flip, so that is 1 flip for certain.",
            "Half the time it is heads and you are done. The other half it is tails, "
            "and you are back where you started, with the whole average still to go.",
            "So average = 1 + 1/2 x average. Take half the average from both sides: "
            "1/2 x average = 1, so the average is 2.",
        ],
        f"over {TRIALS:,} simulated games it took {flips / TRIALS:.3f} flips on "
        f"average.",
    )


def higher_die(sides):
    pairs = sides * sides
    wins = (pairs - sides) // 2
    chance = Fraction(wins, pairs)
    won = sum(
        random.randint(1, sides) > random.randint(1, sides) for _ in range(TRIALS)
    )
    show(
        f"You and an opponent each roll a {sides}-sided die. You win $1 only if yours "
        f"is higher, so a tie wins nothing. What is the game worth?",
        f"{money(chance)} (exactly {chance} of a dollar).",
        [
            f"Two dice can land in {sides} x {sides} = {pairs} equally likely ways.",
            f"{sides} of those are ties, which leaves {pairs} - {sides} = "
            f"{pairs - sides} where one die is higher.",
            f"Neither die is special, so yours is the higher one in half of them: "
            f"{wins}.",
            f"You win $1 with chance {wins}/{pairs} = {chance}, so the game is worth "
            f"{chance} x $1 = {money(chance)}. It is less than 50 cents because "
            f"ties win you nothing.",
        ],
        f"over {TRIALS:,} simulated games the average win was ${won / TRIALS:.3f}.",
    )


def seventh_flip():
    reached = tails_wins = 0
    for _ in range(TRIALS):
        heads = 1 + sum(random.random() < 0.5 for _ in range(5))  # first was heads
        if heads == 3:  # three wins each, so there is a seventh flip
            reached += 1
            tails_wins += random.random() < 0.5
    show(
        "Two players bet on coin flips, one on heads and one on tails. The first to "
        "four wins takes the match. It went to a seventh flip, and the first flip was "
        "heads. How likely is the tails player to win?",
        "1/2, or 50%.",
        [
            "A seventh flip only happens if nobody has four wins after six flips. The "
            "only way to manage that is three wins each.",
            "So the match is level and the seventh flip decides it. The tails player "
            "wins if it lands tails, which has chance 1/2.",
            "The first flip being heads is a distraction. It is already counted in "
            "the 3-3 score, and the coin doesn't remember it.",
            "It would matter if you weren't told about the seventh flip. Then tails "
            "would need at least 4 of the next 6 flips, which has chance 22/64, or "
            "about 34%.",
        ],
        f"of {TRIALS:,} simulated matches starting with heads, {reached:,} went to a "
        f"seventh flip, and tails won {tails_wins / reached:.1%} of those.",
    )


def freeze_targets(rounds, sides):
    """Return the lowest number worth freezing for each number of rounds left
    (counting the current one), and what rolling is worth for each."""
    faces = range(1, sides + 1)
    targets = {1: 1}
    rolling = {1: Fraction(0)}  # in the last round, rolling earns nothing
    for left in range(2, rounds + 1):
        # Rolling uses up this round. Then you freeze or roll with one fewer left.
        rolling[left] = sum(
            max(face * (left - 1), rolling[left - 1]) for face in faces) / sides
        targets[left] = min(face for face in faces if face * left >= rolling[left])
    return targets, rolling


def freeze_results(targets, rounds, sides):
    """The results of rolling now, then freezing at the target for each round."""
    results = Counter()
    reached = Fraction(1)  # the chance of not having frozen yet
    for left in range(rounds - 1, 0, -1):
        for face in range(targets[left], sides + 1):
            results[face * left] += reached / sides
        reached *= Fraction(targets[left] - 1, sides)
    results[0] += reached
    return results


def advise_on_freezing(rounds, sides, targets, rolling, safe, aggressive):
    while True:
        number = ask("What number do you have?", 1, sides)
        if number is None:
            return
        left = ask("How many rounds are left, counting this one?", 1, rounds - 1)
        if left is None:
            return
        if left == 1:
            again = "Roll again: this is the last round, so rolling earns $0.00."
        else:
            again = (f"Roll again: this round earns nothing, then playing the best "
                     f"way is worth {money(rolling[left])} on average.")
        advise(
            "freeze", "roll again", Fraction(number * left), rolling[left],
            [f"Freeze: ${number} x {left} round{'s' if left > 1 else ''} = "
             f"{money(number * left)}.", again],
            freeze_results(targets, left, sides),
            number >= safe[left], number >= aggressive[left],
        )


def freeze_game(rounds, sides):
    targets, rolling = freeze_targets(rounds, sides)
    target, worth = targets[rounds], rolling[rounds]

    total = 0
    for _ in range(TRIALS):
        number = 0  # nothing to freeze until the first roll
        for left in range(rounds, 0, -1):
            if number >= targets[left]:
                total += number * left
                break
            number = random.randint(1, sides)

    plans = []
    for lowest in range(target - 1, min(target + 1, sides) + 1):
        rolls = Fraction(sides, sides - lowest + 1)
        average = Fraction(lowest + sides, 2)
        plans.append(
            f"Wait for {span(lowest, sides)}: about {float(rolls):.1f} rolls, then "
            f"{float(rounds - rolls):.1f} rounds at {float(average):g} each, or about "
            f"${float((rounds - rolls) * average):,.0f}."
        )
    drops = [
        f"{targets[left]} with {left} left"
        for left in range(rounds - 1, 1, -1)
        if targets[left] != targets[left + 1]
    ]
    show(
        f"There are {rounds} rounds with a {sides}-sided die. Each round, you either "
        f"roll again, which earns nothing that round, or freeze your current number "
        f"and earn it, in dollars, for that round and every round left. When should "
        f"you freeze?",
        f"Freeze as soon as you have {target} or more. That earns about "
        f"${float(worth):,.0f} a game. If you still haven't got there when the rounds "
        f"are running down, settle for less (see the last reason).",
        [
            "Freezing earns your number times the rounds left. Rolling costs you a "
            "round, but might get you a bigger number for all the rounds after it.",
            f"Early on there is plenty of time, so compare plans. Holding out for one "
            f"of the top 3 faces, say, takes {sides}/3 = {sides / 3:.1f} rolls on "
            f"average.\n" + "\n".join(plans),
            f"So {target} is the best number to wait for. Being less picky wins a "
            f"smaller number every round, and being pickier wastes too many rounds.",
            f"To get the exact rule, work backwards from the last round, where any "
            f"number is worth freezing. With each extra round, freeze only if your "
            f"number times the rounds left is at least what rolling is worth.",
            f"That says {target} or more at first, dropping as time runs out. "
            f"Counting the round you are in, the lowest number to freeze becomes "
            + ", ".join(drops) + ".",
        ],
        f"over {TRIALS:,} simulated games this rule earned ${total / TRIALS:,.0f} on "
        f"average.",
    )

    # Compare it with waiting for one number, then taking anything in the last round.
    waits = {
        lowest: {left: lowest if left > 1 else 1 for left in range(1, rounds + 1)}
        for lowest in range(1, sides + 1)
    }
    results = {
        lowest: freeze_results(wait, rounds, sides) for lowest, wait in waits.items()
    }
    # The most you could hope for is the top number in every round.
    low = Fraction(rounds * sides * 3, 4)
    high = Fraction(rounds * sides * 19, 20)
    safe = likeliest(results, lambda amount: amount > low)
    aggressive = likeliest(results, lambda amount: amount >= high)
    plans = {
        lowest: f"wait for {span(lowest, sides)}, however long it takes"
        for lowest in waits
    }
    best = f"freeze on {span(target, sides)}, settling for less as the rounds run out"
    compare_risk(
        {plans[lowest]: results[lowest] for lowest in waits}
        | {best: freeze_results(targets, rounds, sides)},
        plans[safe], [best], plans[aggressive], low, high,
        f"Waiting for less than {safe} settles for small numbers. Waiting for more "
        f"risks a long wait.",
        f"Only the biggest numbers can get there, so hold out for "
        f"{'the ' if aggressive == sides else ''}{span(aggressive, sides)}. If it "
        f"comes late, you end up with much less.",
    )
    return lambda: advise_on_freezing(
        rounds, sides, targets, rolling, waits[safe], waits[aggressive])


# --- Menu ---

# To add a re-roll game, copy one of the reroll_game lines and change it:
#   (name, reroll_game, dice added together, re-rolls allowed, cost per re-roll)
# In every line, the values after the name are the function that answers the game
# and the numbers to give it. If the game has a choice to make, the function returns
# another one that asks for your own roll and gives advice on it. The game functions
# themselves never ask for input.
GAMES = {
    "Easy": [
        ("Two 10-sided dice: what total do you expect?", expected_total, 2, 10),
        ("Three 4-sided dice: a fair price for the total", fair_price, 3, 4),
        ("Coin flips until your first head", first_head),
        ("One die, one free re-roll", reroll_game, 1, 1, 0),
    ],
    "Medium": [
        ("Win $1 if your die beats your opponent's", higher_die, 6),
        ("One die, as many re-rolls as you like at $1 each", endless_reroll_game, 1),
        ("First to four coin flips, decided on the seventh", seventh_flip),
        ("One die, two free re-rolls", reroll_game, 1, 2, 0),
        ("One die, one re-roll that costs $1", reroll_game, 1, 1, 1),
        ("Two dice added up, one free re-roll of both", reroll_game, 2, 1, 0),
    ],
    "Hard": [
        ("100 rounds with a 20-sided die: when to freeze", freeze_game, 100, 20),
    ],
}


def choose_game():
    print("To answer the games yourself first, run: python3 practice.py\n")
    print("Which game are you playing?")
    games = []
    for level, level_games in GAMES.items():
        print(f"\n{level}")
        for game in level_games:
            games.append(game)
            print(f"  {len(games):>2}. {game[0]}")
    while True:
        answer = input(f"\nType a number from 1 to {len(games)}: ").strip()
        if answer in [str(n) for n in range(1, len(games) + 1)]:
            return games[int(answer) - 1]
        print("That isn't on the list.")


def main():
    name, play_game, *rules = choose_game()
    print(f"\n{name}\n")
    advise_on_your_roll = play_game(*rules)
    if advise_on_your_roll:
        print("\nNow try your own roll.")
        advise_on_your_roll()


if __name__ == "__main__":
    main()
