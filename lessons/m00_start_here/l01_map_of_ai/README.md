# A map of AI

> Module 0, Start here · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/start-here/map-of-ai/)

You see how AI, machine learning, deep learning and generative AI fit inside each other, and what changes
from one to the next, with three tiny programs that read the same inbox.

## What is here

| File                | What it does                                                                               |
| ------------------- | ------------------------------------------------------------------------------------------ |
| `field.py`          | The map as data: four nested boxes, their landmarks, 20 dated milestones with sources      |
| `three_programs.py` | A hand-written rule, a learned rule and a generator on the same toy messages               |
| `with_sklearn.py`   | The learned rule again as scikit-learn's naive Bayes                                       |
| `export.py`         | Writes the data the page shows to `web/public/data/m00_start_here/l01_map_of_ai/`          |
| `test_map.py`       | Dates in order, every link points at a real lesson, the three programs behave as described |

## Run it

```bash
uv run python -m lessons.m00_start_here.l01_map_of_ai.three_programs   # demo
uv run python -m lessons.m00_start_here.l01_map_of_ai.field            # print the map and the timeline
uv run python -m lessons.m00_start_here.l01_map_of_ai.with_sklearn     # compare with a library
uv run python -m lessons.m00_start_here.l01_map_of_ai.export           # regenerate the page's data
uv run pytest lessons/m00_start_here/l01_map_of_ai                     # tests
```

Expected output of the demo:

```text
1. A rule written by hand: spam if the message contains 'free'
   accuracy on new messages: 50%

2. A rule learned from 12 labeled examples
   most ham-like words:  the, at, code, for
   most spam-like words: now, win, prize, money
   score of 'free': +0.74
   accuracy on new messages: 100%

3. A generator that learned which word follows which in the spam examples
   claim your money click here now
   win a prize today
   claim your money now
   click here to win a free prize click here now
```

## How it works

The four names people use for this field are not rivals. They are nested, each one a special case
of the one around it.

- **Artificial intelligence** is the widest: any technique that makes a machine act in a way we
  would call intelligent. It includes systems that learn nothing, such as a chess engine that
  searches moves or a set of rules written by experts.
- **Machine learning** is the part of AI where the program finds its own rule from examples.
- **Deep learning** is the part of machine learning that uses neural networks with many layers,
  which also learn what to look at in the raw data.
- **Generative AI** is the part of deep learning whose models produce new content, such as text or
  images.

`three_programs.py` makes the first steps concrete on twelve made-up messages. A hand-written rule
(`"free"` means spam) is right on half of the new messages. A learner that counts words in spam
and in ham (messages that are not spam) gets all of them, including "free lunch at the meeting",
because it weighs every word. It gives each word the score

```text
score(word) = log((count in spam + 1) / (spam words + vocabulary))
            - log((count in ham  + 1) / (ham words  + vocabulary))
```

and calls a message spam when the scores of its words add up to more than zero. A generator that
remembers which word followed which produces new spam-like messages: the same idea, scaled up by
many orders of magnitude and with a neural network instead of a table, is a language model.

`field.py` holds the map and a timeline from 1943 to 2025. Every milestone names its paper or
event. The test set of the toy example was written to include messages that break the one-word
rule, so the 50% is an illustration and not a measurement of anything.

## Go deeper

- _Artificial Intelligence: A Modern Approach_, Stuart Russell and Peter Norvig (4th edition,
  2020), chapter 1, for the history and the definitions of the field.
- "Deep learning", Yann LeCun, Yoshua Bengio and Geoffrey Hinton, _Nature_ (2015): a short
  overview by three of the people on the timeline.
- "Why do tree-based models still outperform deep learning on typical tabular data?", Léo
  Grinsztajn, Edouard Oyallon and Gaël Varoquaux (2022): evidence that the inner boxes have not
  made the outer ones obsolete.
