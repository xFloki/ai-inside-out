# Evaluation

> Module 5, Large language models · lesson 7 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/evaluation/)

A small evaluation harness from scratch: a benchmark of 200 questions, four open models, scores
with error bars, paired comparisons, calibration, and two ways to grade free text.

## What is here

| File                 | What it does                                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------ |
| `tasks.py`           | The benchmark: capitals, opposites, categories, grammar and arithmetic, 40 questions each        |
| `evaluation.py`      | Scoring by log-likelihood, bootstrap intervals, paired bootstrap, calibration, the demo          |
| `judge.py`           | Grading free text: exact match, "contains", and a language model as the judge                    |
| `export.py`          | Writes the data the page shows to `web/public/data/m05_llms/l07_evaluation/`                     |
| `test_evaluation.py` | Tests: a scorer checked by hand, interval behavior, calibration bins, the judge, exported claims |

## Run it

```bash
uv run python -m lessons.m05_llms.l07_evaluation.evaluation  # four models, about 3 minutes on a CPU
uv run python -m lessons.m05_llms.l07_evaluation.judge       # grading free text, instant
uv run python -m lessons.m05_llms.l07_evaluation.export      # regenerate the page's data
uv run pytest lessons/m05_llms/l07_evaluation                # tests
```

`evaluation` and `export` download four small open models the first time (about 2.7 GB in total).

Expected output of `evaluation`:

```text
200 questions, for example:
  [capitals] 'The capital of France is' -> [' Marseille', ' Paris', ' Lyon', ' Nice'] (answer: ' Paris')
  [antonyms] 'The opposite of hot is' -> [' after', ' weak', ' pull', ' cold'] (answer: ' cold')
  [categories] 'A sparrow is a kind of' -> [' fish', ' bird', ' vehicle', ' insect'] (answer: ' bird')
  [agreement] 'The manager near the farmers' -> [' is', ' are'] (answer: ' is')
  [arithmetic] '5 + 4 =' -> [' 9', ' 11', ' 7', ' 8'] (answer: ' 9')

blind guessing scores 30.0%

model          accuracy    95% interval    ECE   capitals  antonyms  categories  agreement  arithmetic
GPT-2 small       79.5%   73.5% -  85.0%  0.086        85%       92%         98%       100%         22%
SmolLM2 135M      81.5%   76.0% -  87.0%  0.076        90%       98%         92%        98%         30%
SmolLM2 360M      88.5%   84.0% -  92.5%  0.026       100%       98%         95%       100%         50%
Qwen3 0.6B        96.0%   93.0% -  98.5%  0.044        95%      100%        100%        85%        100%

Is each model better than the one above it? (paired bootstrap on the same questions)
  smollm2-135m vs gpt2: +2.0% (95% interval -3.5% to +7.5%), better in 74% of resamples
  smollm2-360m vs smollm2-135m: +7.0% (95% interval +2.5% to +11.5%), better in 100% of resamples
  qwen3-0.6b vs smollm2-360m: +7.5% (95% interval +2.0% to +13.0%), better in 100% of resamples
```

The page's intervals can differ by half a point: the export draws its resamples in another order.

Expected output of `judge` without a model configured:

```text
judge: scripted (set AIO_LLM=local to use a real model)

answer                                               human  exact  contains  judge
Paris                                                True   True   True      True
It's Paris.                                          True   False  True      True
The capital of France is Paris, on the Seine.        True   False  True      True
Lyon                                                 False  False  False     False
Paris is a large city, but the capital is Marseille. False  False  True      False
I am not sure.                                       False  False  False     False

agreement with the human labels: exact 67%, contains 83%, judge 100%
```

The scripted judge replies with verdicts written by hand, so its 100% shows the format of the
check and says nothing about how good a real judge is.

## How it works

`option_log_probs` puts each option after the question and adds the log-probabilities the model
gives to the option's tokens. The option with the largest sum is the model's answer. Renormalizing
the options to sum to 1 gives its confidence. No chat template is used, so the same prompt works for
base and instruction-tuned models.

`bootstrap_interval` treats the benchmark as a sample of the questions you could have written. It
draws $n$ questions with replacement 2,000 times and returns the middle 95% of the accuracies.
`paired_bootstrap` resamples the questions once for both models and looks at the difference, which
is the right test when both answered the same exam.

`expected_calibration_error` groups the answers by confidence and averages the gap between how sure
the model was and how often it was right:

$$
\mathrm{ECE} = \sum_b \frac{n_b}{n} \, \lvert \mathrm{accuracy}_b - \mathrm{confidence}_b \rvert
$$

Two limits. The questions are simple and written for this lesson, so the scores are not comparable
with public benchmarks. And log-likelihood scoring compares options the model did not write, which
is not the same as asking it to answer in free text.

## Go deeper

- Evan Miller, _Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations_
  (2024), [arXiv:2411.00640](https://arxiv.org/abs/2411.00640).
- Chuan Guo and others, _On Calibration of Modern Neural Networks_ (2017),
  [arXiv:1706.04599](https://arxiv.org/abs/1706.04599).
