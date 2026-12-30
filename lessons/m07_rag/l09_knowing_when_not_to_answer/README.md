# Knowing when not to answer

> Module 7, Retrieval-augmented generation · lesson 9 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/knowing-when-not-to-answer/)

When should a RAG system stay silent? A small open model answers 120 questions about a handbook that
answers only 80 of them. Three scores and one prompt try to tell its right answers from its wrong ones.

## What is here

| File                                 | What it does                                                                  |
| ------------------------------------ | ----------------------------------------------------------------------------- |
| `answer_or_pass.py`                  | Coverage, error rate, the curve between them, and a threshold, from scratch   |
| `rag.py`                             | The two prompts (must answer, may decline) and the second look                |
| `corpus.py`, `questions.json`        | The handbook of lesson 1 in chunks, and 72 questions added to its 48          |
| `record.py`, `recorded/answers.json` | Every answer of Qwen3-1.7B, with three scores                                 |
| `verdicts.json`                      | Which answers are wrong, marked by reading each one                           |
| `evaluate.py`                        | Compares the ways, and tests each threshold on questions that did not choose it |
| `with_libraries.py`                  | The same curve with scikit-learn                                              |
| `export.py`                          | Writes the data the page loads                                                |

## Run it

From the repository root. Everything replays the recording, so no model is needed.

```bash
uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.answer_or_pass
uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.evaluate
uv run pytest lessons/m07_rag/l09_knowing_when_not_to_answer
```

`evaluate` prints:

```text
                right  wrong  passed  coverage  error rate  bill per 100
must_answer        66     25      29       76%       27.5%           232
may_decline        57      7      56       53%       10.9%           105

with the evidence in the excerpts, 65 of 66 answers are right

score        ranks right above wrong   bill promised   bill paid   beats passing all
similarity                      0.76              81         101                 60%
token                           0.76              89         114                  4%
check                           0.96              60          80                 86%
```

To record another model, change `MODEL` in `record.py`, delete `recorded/answers.json` and run it
(about 20 minutes on 4 CPU cores). Then read the answers and update `verdicts.json`.

## How it works

- **Similarity.** The cosine between the question and its best excerpt. It measures topic.
- **Word probability** (`token`). The mean log-probability of the tokens the model wrote. It measures
  how easy the sentence was to write.
- **Second look** (`check`). The model reads the excerpts, the question and its own answer, and the
  score is the logit of YES minus the logit of NO.
- **Bill.** A wrong answer costs 10 and a question passed on costs 1. The numbers are per 100
  questions, so passing everything on costs 100.
- **Limits.** One model, one handbook, 120 questions, one reader of the answers. That the second look ranks best (0.96) is
  clear here. The other two tie (0.76), and the exact bills are not clear.

## Go deeper

- Hailey Joren and others, _Sufficient Context_ (2024), [arXiv:2411.06037](https://arxiv.org/abs/2411.06037).
- Saurav Kadavath and others, _Language Models (Mostly) Know What They Know_ (2022),
  [arXiv:2207.05221](https://arxiv.org/abs/2207.05221).
- Yonatan Geifman and Ran El-Yaniv, _Selective Classification for Deep Neural Networks_ (2017),
  [arXiv:1705.08500](https://arxiv.org/abs/1705.08500).
- Sebastian Farquhar and others, _Detecting hallucinations in large language models using semantic
  entropy_ (2024), [Nature](https://pmc.ncbi.nlm.nih.gov/articles/PMC11186750/).
