# Judging a detector

> Module 1, Learning from data · lesson 5 · [open the interactive page](https://xfloki.github.io/ai-inside-out/learning-from-data/judging-a-detector/)

How to judge a yes-or-no model when the cases it looks for are rare: what share it catches, what
share of its alarms are right, and what both mistakes cost. On a real spam filter.

## What is here

| File                         | What it does                                                             |
| ---------------------------- | ------------------------------------------------------------------------ |
| `judge.py`                   | The four counts, recall, precision, the bill, the cheapest threshold     |
| `messages.py`                | 5,128 different text messages (5,572 with copies), the split, and two detectors to judge          |
| `evaluate.py`                | One threshold at three rarities, calibration, 20 reshuffles of the choice         |
| `with_sklearn.py`            | The same with scikit-learn, which also tunes the threshold               |
| `export.py`                  | Writes the scores and results the page loads                             |
| `test_judging_a_detector.py` | Offline tests on tiny cases and on the exported results                  |

## Run it

From the repository root. The first command that needs the messages downloads half a megabyte.

```bash
uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.judge
uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.evaluate
uv run python -m lessons.m01_learning_from_data.l05_judging_a_detector.with_sklearn
uv run pytest lessons/m01_learning_from_data/l05_judging_a_detector
```

`evaluate` prints:

```text
test, threshold 50%: Counts(caught=125, missed=27, false_alarms=4, left_alone=1126)
accuracy 97.6%, recall 82.2%, precision 96.9%, doing nothing 88.1%
  spam 12.0%: precision 96.9%, accuracy 97.6%
  spam 1.0%: precision 70.1%, accuracy 99.5%
  spam 0.1%: precision 18.9%, accuracy 99.6%

cost per 1,000 messages, average of 20 splits (missed 1, lost message 10)
spam    promised   paid   rule   calibrated   nothing   beats nothing
12.0%       28.3   37.1   45.6         34.8     120.0   20, 20, 20 of 20
 1.0%        2.6    9.2    7.6          4.6      10.0   12, 20, 19 of 20
 0.1%        0.3    6.9    1.0          0.7       1.0   12, 20, 20 of 20

of 152 messages with p from 70% to 80%, 95% are spam
```

## How it works

- **Counts.** Every case is caught, missed, a false alarm or left alone. Recall is caught over all
  bad cases, precision is caught over all alarms.
- **Rarity.** The detector's behavior inside each group stays the same; only the sizes of the groups
  change (`at_rarity`). That moves precision and leaves recall where it was. It assumes that the
  rare cases are of the same kind as before.
- **Price.** `cheapest_threshold` tries every threshold and keeps the smallest bill. The choice is
  made on validation messages and paid on test messages.
- **Rule.** With honest probabilities no search is needed: raise the alarm above
  `lost / (lost + missed)`. `for_new_rarity` corrects a probability learned at another rarity.
- **Calibration.** This model's probabilities are too cautious, so the rule alone catches little.
  `calibrate` learns on validation how to stretch them, and the same rule then saves more.

## Go deeper

- Takaya Saito and Marc Rehmsmeier, _The Precision-Recall Plot Is More Informative than the ROC Plot
  When Evaluating Binary Classifiers on Imbalanced Datasets_ (2015),
  [PLOS ONE](https://doi.org/10.1371/journal.pone.0118432).
- Eve Richardson et al., _The receiver operating characteristic curve accurately assesses imbalanced
  datasets_ (2024), [Patterns](https://pmc.ncbi.nlm.nih.gov/articles/PMC11240176/).
- scikit-learn,
  [Tuning the decision threshold for class prediction](https://scikit-learn.org/stable/modules/classification_threshold.html).

The messages are the [SMS Spam Collection](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)
by Tiago Almeida and José María Gómez Hidalgo, CC BY 4.0. They are downloaded, not committed.
