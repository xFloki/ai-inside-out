# Scaling up

> Module 5, Large language models · lesson 9 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/scaling/)

How large a model should be for the compute you have, where the training text comes from, and how
one training run is split over thousands of GPUs. You train the character-level GPT of
[Pretraining](../l01_pretraining/) at seven sizes and four compute budgets, fit a scaling law on
the small budgets and test it on the largest, leak half of an exam into the training text, and
check that four data-parallel workers compute the gradient of one batch.

## What is here

| File                | What it does                                                                                     |
| ------------------- | ------------------------------------------------------------------------------------------------ |
| `scaling.py`        | The scaling experiment: compute per run, 25 training runs, the best size per budget, two power laws |
| `contamination.py`  | One exam of 200 passages, four training runs with and without leaked passages, and a copy check  |
| `data_parallel.py`  | Four workers average their gradients (an all-reduce by hand), and the memory of the training state |
| `with_torch.py`     | The same averaging with PyTorch's `DistributedDataParallel`, two processes on one CPU            |
| `gpt.py`, `training.py` | The model and the training loop of `m05_llms/l01_pretraining`, copied so the lesson stands alone |
| `export.py`         | Writes the data the page shows to `web/public/data/m05_llms/l09_scaling/`                        |
| `test_scaling.py`   | Compute by hand, the fits on exact curves, a tiny budgeted run, gradients, the copy check, the committed export |

## Run it

```bash
uv run python -m lessons.m05_llms.l09_scaling.data_parallel    # a few seconds
uv run python -m lessons.m05_llms.l09_scaling.with_torch       # a few seconds, two processes
uv run python -m lessons.m05_llms.l09_scaling.scaling          # 25 runs: about 20 minutes on 4 CPU cores
uv run python -m lessons.m05_llms.l09_scaling.contamination    # 4 runs: about 7 minutes
uv run python -m lessons.m05_llms.l09_scaling.export           # regenerate the page's data from the cached runs
uv run pytest lessons/m05_llms/l09_scaling                     # tests, offline
```

Expected output of `data_parallel`:

```text
largest difference between one batch and four averaged shards: 3.7e-09
  this lesson: 0.006 GB of training state, 0.0 GPUs of 80 GB
        GPT-3: 2,800.000 GB of training state, 35.0 GPUs of 80 GB
 Llama 3 405B: 6,480.000 GB of training state, 81.0 GPUs of 80 GB
```

Expected end of `scaling` (the best size and loss of each budget, from a parabola through the best
run and its two neighbors):

```text
budget 3e+11: best size 14,825 parameters, 227 tokens per parameter, loss 2.033
budget 1e+12: best size 25,075 parameters, 265 tokens per parameter, loss 1.888
budget 3e+12: best size 53,481 parameters, 175 tokens per parameter, loss 1.765
budget 1e+13: best size 184,537 parameters, 49 tokens per parameter, loss 1.609
```

## How it works

A training step costs about 6 floating-point operations per parameter per token: 2 for the forward
pass, 4 for the backward pass. So a compute budget $C$ fixes the product of model size and data,
$C \approx 6ND$, and `steps_for_budget` turns a budget and a size into a number of steps of 2,048
characters. `run_all` trains seven sizes, from 6,416 to 1,268,480 parameters, at four budgets from
$3 \times 10^{11}$ to $10^{13}$ FLOPs, and scores each on the last 10% of Tiny Shakespeare, which it
never trains on. Small models are too small to hold what they read; large ones run out of steps. `best_size` fits a
parabola to loss against log size through the best run and its neighbors, and `power_law` fits a
straight line on log-log axes through the best points of the three smaller budgets.

The fitted laws are $L^*(C) \approx 10.3\,C^{-0.061}$ and $N^*(C) \propto C^{0.56}$. At $10^{13}$
FLOPs, a budget the fit never saw, the law predicts a best loss of 1.64; the runs reached 1.61. It
predicts a best size of about 99,000 parameters, where the curve's bottom is near 185,000: near its
bottom the curve is flat.

`contamination.py` pastes 100 of 200 exam passages into the training text and trains again. The
leaked half's next-character accuracy rises from 53.7% to 55.4% with one copy and to 58.1% with
four, while the other half stays near 50%. A check for shared runs of 25 characters finds every
pasted passage, and 82 of 100 lowercased copies, through stretches without capitals.

`data_parallel.py` splits a batch over four workers and averages their gradients. The loss is a
mean over tokens, so the average is the gradient of the whole batch, to $4 \times 10^{-9}$.

## Go deeper

- Jared Kaplan and others, _Scaling Laws for Neural Language Models_ (2020), [arXiv:2001.08361](https://arxiv.org/abs/2001.08361).
- Jordan Hoffmann and others, _Training Compute-Optimal Large Language Models_ (2022), [arXiv:2203.15556](https://arxiv.org/abs/2203.15556).
- Llama Team, AI @ Meta, _The Llama 3 Herd of Models_ (2024), [arXiv:2407.21783](https://arxiv.org/abs/2407.21783).
- Samyam Rajbhandari and others, _ZeRO: Memory Optimizations Toward Training Trillion Parameter Models_ (2019), [arXiv:1910.02054](https://arxiv.org/abs/1910.02054).
- Mohammad Shoeybi and others, _Megatron-LM_ (2019), [arXiv:1909.08053](https://arxiv.org/abs/1909.08053).
