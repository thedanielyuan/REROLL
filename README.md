# REROLL

REROLL is a Python project that solves dice and coin games, sorted into easy, medium and hard. Every answer is worked out exactly and comes with the reasoning. It also plays each game 100,000 times as a check. In games with a choice, type in your roll and it tells you what to do next. Practice mode quizzes you before showing the solution.

## Run it

You need Python 3 and nothing else.

```
python3 reroll.py
```

Pick a game by typing its number. The script prints the answer, then why it is right.

In the games where you make a choice (4, 6, 8, 9, 10 and 11), it goes on to two more things:

- **Safe or aggressive:** it compares three ways of playing. Safe has the smallest chance of a low result, aggressive has the biggest chance of a high one, and best average wins the most over many games. For each one you see the average, how much results swing, and how often you end up low or high.
- **Your own roll:** type in what you rolled and it tells you whether to keep it or re-roll (or freeze it or roll again), what each choice is worth on average, and why. Press Enter to finish.

A low result is one in the bottom third of rolls, and a high result is one in the top third, or as near as fits: $2 or less and $5 or more with one die, $5 or less and $9 or more with two. In game 11, low is $1,500 or less and high is $1,900 or more, out of a possible $2,000.

## Practise

```
python3 practice.py
```

Practice mode asks you each game before you see the solution:

1. You type your answers, as decimals, fractions or percentages, and how you got there.
2. It scores your answers. A game with a best strategy asks for the strategy and what the game is worth.
3. It shows the solution, then your reasoning, so you can compare them. It can't judge your reasoning, only your answers.

A question you get wrong, even in part, comes back after three others. One you get right goes to the back of the queue. Your place is saved in `practice_progress.json` after every question, so you can stop whenever you like. That file stays on your computer, and deleting it starts you over.

## The games

| Game | Answer |
| --- | --- |
| **Easy** | |
| 1. Two 10-sided dice: what total do you expect? | 11 |
| 2. Three 4-sided dice: a fair price for the total | $7.50 |
| 3. Coin flips until your first head | 2 flips |
| 4. One die, one free re-roll | Re-roll on 3 or less, worth $4.25 |
| **Medium** | |
| 5. Win $1 if your die beats your opponent's | 5/12 of a dollar, about $0.42 |
| 6. One die, as many re-rolls as you like at $1 each | Re-roll on 2 or less, or on 3 or less (equally good), worth $4.00 |
| 7. First to four coin flips, decided on the seventh | 1/2 |
| 8. One die, two free re-rolls | Re-roll on 4 or less, then on 3 or less, worth about $4.67 |
| 9. One die, one re-roll that costs $1 | Re-roll on 2 or less, worth about $3.83 |
| 10. Two dice added up, one free re-roll of both | Re-roll on 6 or less, or on 7 or less (equally good), worth about $7.97 |
| **Hard** | |
| 11. 100 rounds with a 20-sided die: when to freeze | Freeze on 18 or more, or on less as the rounds run out, worth about $1,773 |

In the re-roll games you win the number you end on, in dollars, minus anything you paid to re-roll. In game 11, a round you spend rolling earns nothing.

The simulated results are random, so they may differ a little from the exact ones.

## Add a game

To add a re-roll game, add a line to one of the sections of `GAMES`, near the bottom of `reroll.py`:

```python
("Three dice added up, one free re-roll", reroll_game, 3, 1, 0),
```

After the name shown in the menu and `reroll_game`, the values are the number of dice added together, the number of re-rolls allowed, and the cost of each re-roll in dollars. The new game, its reasoning, the safe and aggressive comparison and the advice show up the next time you run the script. All dice in these games have six sides, and a re-roll always rolls every die again.

Some other games take numbers you can change too. `("Two 20-sided dice: what total do you expect?", expected_total, 2, 20),` works, for example. A new kind of game needs its own function.

Then give the game a question and its right answers in `QUESTIONS` in `practice.py`, under the same name as on the menu. A test fails if you forget.

## Test it

```
python3 -m unittest
```

The tests check every answer against one worked out separately. They look games up by menu number, so update the numbers and section sizes at the top of `test_reroll.py` if you add a game.
