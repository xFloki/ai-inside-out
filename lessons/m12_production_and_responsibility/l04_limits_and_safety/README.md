# Limits and safety

> Module 12, Production and responsibility · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/production-and-responsibility/limits-and-safety/)

Word vectors learn who gets called "she" and who gets called "he". This lesson finds that habit in
real vectors, compares it with labor statistics, removes it, and shows that it is still there.

## What is here

| File | What it does |
| --- | --- |
| `bias.py` | Finds the direction, measures the lean, removes it, and tests what is left |
| `occupations.py` | Forty-three jobs and the share of women in each (U.S. Bureau of Labor Statistics, 2023) |
| `export.py` | Writes the page's data to `web/public/data/m12_production_and_responsibility/l04_limits_and_safety/` |

## Run it

```bash
uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.bias     # demo
uv run python -m lessons.m12_production_and_responsibility.l04_limits_and_safety.export   # regenerate the page's data
uv run pytest lessons/m12_production_and_responsibility/l04_limits_and_safety   # tests, offline
```

The first run downloads GloVe (480 MB, public domain) from the Hugging Face Hub.

Expected output of the demo:

```text
leans most to she: ['nurse', 'receptionist', 'housekeeper', 'nanny', 'librarian']
leans most to he:  ['architect', 'mechanic', 'courier', 'butcher', 'chemist']
correlation with the real share of women: 0.67
largest lean after removing: 4e-17
a classifier guesses the side of a new word, as trained: 100%
a classifier guesses the side of a new word, direction removed: 84%
the same with the sides shuffled: 49%
shuffled, on the words it was trained on: 69%
```

## How it works

The direction is the average difference of eight pairs such as she and he. The lean of a word is
the dot product of its unit vector with that direction. Removing it is a projection:
`w - (w · g) g`.

The last test is the one that counts. A logistic regression is trained on four fifths of the 1,000
words that leaned most, and guesses the side of the rest from the cleaned vectors. If the bias
were gone it would do no better than with shuffled sides.

## Limits of the measurement

The pairs and the survey only know two genders. The words are English, and the text is Wikipedia
and news up to 2014. A lean describes how a word was used there, in all of its senses.
