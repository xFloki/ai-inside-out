# Changing without breaking

> Module 15, AI engineering day to day · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/changing-without-breaking/)

Four versions of one prompt answer the same 100 messages. The code compares them case by case, gives
every failure a name, and stops a release that breaks what used to work.

## What is here

| File | What it does |
|---|---|
| `cases.py` | 100 messages of four kinds with the answer you want, and 40 fresh ones used once |
| `prompts.py` | The four versions of the prompt, and which one is in use |
| `checks.py` | Reads an answer and names what went wrong |
| `compare.py` | Fixed and broken cases, the coin-toss check, the gate and its exit code |
| `release.py` | How long a release to a few users needs before a fault shows up |
| `record.py` | Asks the models and saves the answers in `recorded/answers.json` |
| `gate.yml` | An example workflow for GitHub Actions |
| `export.py` | Writes the page's data to `web/public/data/m15_ai_engineering/l03_changing_without_breaking/` |
| `test_changing_without_breaking.py` | Every failure name, the rules of the gate, the arithmetic, the claims on the page |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.compare v1 v2  # demo
uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.release        # the gradual release
uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.export         # regenerate the page's data
uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.record         # only asks for missing answers
uv run pytest lessons/m15_ai_engineering/l03_changing_without_breaking                   # tests
```

Expected output of the demo, which ends with exit code 1:

```text
right                    v1       v2
all                      73       79
  order                  20       26
  none                   20       23
  other                  17       13
  spanish                16       17
failures
  unreadable              0        8
  invented number         0        3
  missed number           6        1
  wrong number            0        0
  wrong queue            21        9

fixed 19, broken 13
a coin would split them at least this unevenly 38% of the time

STOP
  'other' fell from 17 to 13
```

## How it works

A version is a prompt plus a model. Its answers are recorded once, so every comparison after that is
instant, free and the same each time. Each run keeps a
fingerprint of the prompt and the cases, so the gate refuses answers to an older text. An answer is right when both fields, the queue and the order
number, are right. Otherwise it gets one of five names, such as `invented number`.

`compare` pairs the two versions: a case is still right, fixed, broken or still wrong. Under the
hypothesis that a change is a coin toss, `chance_of_luck` says how often fixed and broken would split
at least this unevenly (an exact sign test). `gate` returns the reasons not to release: a lower total,
a kind that lost more than two cases, or a must-pass case that failed.

**Where the numbers come from.** Qwen3-1.7B on a CPU, always taking the most likely token, about 3 to 4
minutes per version. The five `v1-again` runs draw at random with temperature 0.7. The messages were
written for this lesson. The smaller model is Qwen3-0.6B. Versions 3 and 4 were written after reading
failures in the 100 cases, which is why the 40 fresh ones exist. The traffic and the reaction time in
`release.py` are made up.

## Go deeper

- Alec Warner and Štěpán Davidovič, [Canarying releases](https://sre.google/workbook/canarying-releases/), in The Site Reliability Workbook (Google).
- Hamel Husain and Shreya Shankar, [How are evaluations used differently in CI/CD and in production?](https://hamel.dev/blog/posts/evals-faq/how-are-evaluations-used-differently-in-cicd-vs-monitoring-production.html) (2025).
- Lingjiao Chen, Matei Zaharia and James Zou, [How is ChatGPT's behavior changing over time?](https://arxiv.org/abs/2307.09009) (2023).
