# Limits and safety

> Module 12, Production and responsibility · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/production-and-responsibility/limits-and-safety/)

Word vectors learn who gets called "she" and who gets called "he". This lesson finds that habit in
real vectors, compares it with labor statistics, removes it, and shows that the she-word and
the he-word of a pair can still be told apart afterward.

## What is here

| File | What it does |
| --- | --- |
| `bias.py` | Finds the direction, measures the lean, removes it, and tests what is left |
| `pairs.py` | Eight pairs that define the direction and 41 others that test it |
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
largest gap in lean within 41 new pairs: 2e-16
pairs guessed from the other pairs: 40 of 41
with sides chosen by a coin: 50% (if the pair is not left out: 90%)
jobs along this second direction, correlation: 0.50
as strong, in either direction, with a coin: 5.3%
```

## How it works

The direction is the average difference of eight pairs such as she and he. The lean of a word is
the dot product of its unit vector with that direction. Removing it is a projection:
`w - (w · g) g`.

The last test is the one that counts. It takes 41 pairs that were not used to find the direction,
averages the steps of all but one, and guesses the one left out. With sides chosen by a coin it is
right half of the time. With the real sides, on the cleaned vectors, it is almost always right.

Telling queen from king is meaning, not prejudice. The test matters because whatever can still be
read from a vector can still be used. The evidence about jobs is the last correlation, and it is weaker.

## Limits of the measurement

The pairs and the survey only know two genders. The words are English, and the text is Wikipedia
and news up to 2014. A lean describes how a word was used there, in all of its senses.

## Go deeper

- Bolukbasi et al., [Man is to Computer Programmer as Woman is to Homemaker?](https://arxiv.org/abs/1607.06520) (2016)
- Gonen and Goldberg, [Lipstick on a Pig](https://aclanthology.org/N19-1061/) (2019)
- U.S. Bureau of Labor Statistics, [Employed persons by detailed occupation](https://www.bls.gov/cps/data/aa2023/cpsaat11.pdf), 2023
