# REROLL

A small Python script that finds the best way to play a dice game. You roll, then either keep the result or re-roll. You win the number you end on, in dollars, minus anything you paid to re-roll.

The script tries every cutoff for re-rolling ("re-roll on 3 or less", for example) and works out the exact average win for each, which decides the best one. It also plays the game 100,000 times and shows those averages beside the exact ones as a check.

## Run it

You need Python 3 and nothing else.

```
python3 reroll.py
```

Pick a game by typing its number. The script prints the average winnings for each way of playing, then the best one.

## The games

| Game | Best way to play | Average win |
| --- | --- | --- |
| 1. One die, one free re-roll | Re-roll on 3 or less | about $4.25 |
| 2. One die, two free re-rolls | Re-roll on 4 or less, then on 3 or less | about $4.67 |
| 3. One die, one re-roll that costs $1 | Re-roll on 2 or less | about $3.83 |
| 4. Two dice added up, one free re-roll of both | Re-roll on 6 or less, or on 7 or less (equally good) | about $7.97 |

The simulated averages are random, so they may differ from the exact ones by a few cents.

## Add a game

Add a line to the `GAMES` list near the top of `reroll.py`:

```python
("Three dice added up, one free re-roll", 3, 1, 0),
```

The values are the name shown in the menu, the number of dice added together, the number of re-rolls allowed, and the cost of each re-roll in dollars. The new game shows up in the menu the next time you run the script. All dice have six sides, and a re-roll always rolls every die again.
