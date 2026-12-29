# Choosing a model

> Module 15, AI engineering day to day · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/choosing-a-model/)

Compare models on your own task: right answers against time, memory and price. Ten open models, from
0.35 to 9 billion parameters, sort the same 80 customer messages, and the cheapest one that clears
the bar gets the job.

## What is here

| File | What it does |
|---|---|
| `messages.py` | The test: 40 plain messages and 40 that also touch another queue |
| `prompt.py` | The prompt every candidate gets, and a second one with four solved examples |
| `candidates.py` | The ten models, with facts from their model cards |
| `choosing_a_model.py` | Measure, choose, compare two models, and put a small one in front of a large one |
| `record.py` | Runs the candidates with llama.cpp and saves every answer, its time and its probabilities |
| `recorded/runs.jsonl` | The recorded run, so nothing here needs a model |
| `export.py` | Writes the data the page shows to `web/public/data/m15_ai_engineering/l01_choosing_a_model/` |
| `test_choosing_a_model.py` | The rules by hand on three messages, and the numbers the page quotes |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.choosing_a_model     # demo
uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.export       # regenerate the page's data
uv run pytest lessons/m15_ai_engineering/l01_choosing_a_model           # tests
```

Expected output of the demo:

```text
model            plain mixed  per message   memory
LFM2.5 350M         11    11       170 ms   0.4 GB
Qwen3.5 0.8B        36    30       458 ms   1.0 GB
LFM3 1.7B           40    30       890 ms   1.5 GB
Qwen3 1.7B          36    32       974 ms   1.6 GB
Qwen3.5 2B          39    34       998 ms   1.9 GB
Granite 4.2 3B      40    35      2104 ms   2.5 GB
Qwen3.5 4B          40    36      2060 ms   3.7 GB
Gemma 4 E2B         40    34       422 ms   3.6 GB
Gemma 4 E4B         40    39      1262 ms   5.7 GB
Qwen3.5 9B          40    39      3282 ms   6.1 GB

Bar of 36 on the plain messages: Gemma 4 E2B

Bar of 36 on the mixed messages: Gemma 4 E4B
```

## How it works

`measure` counts right answers and takes the typical time of a message. `choose` drops every candidate
below the bar or above the memory limit, and returns the fastest of the rest. More right answers than
the bar asks for do not count.

Six of the ten models get all 40 plain messages right, and between 30 and 39 of the mixed ones: a test
that everybody passes cannot choose. `compare` counts the messages that only one of two models gets
right, which says more than the difference between two totals.

`cascade` asks a small model first and passes on what it is unsure about. A message costs
`t_small + share × t_large`, so the pair is faster than the large model alone only while the share
handed over stays below `1 − t_small / t_large`.

## Record it again, or test your own models

You need [llama.cpp](https://github.com/ggml-org/llama.cpp/releases) and the GGUF files, 23 GB for all
ten. Get them from the page of each model's `files` publisher on Hugging Face (for example
`unsloth/Qwen3.5-0.8B-GGUF`), in the `Q4_K_M` version. `record.py` skips the models whose file is not
in the folder and the ones already recorded, so delete a model's line from `recorded/runs.jsonl` to run it again.

```bash
uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.record \
    --server path/to/llama-server --models folder/with/the/gguf/files
```

The recorded run used llama.cpp b13797 on 4 CPU cores, one message at a time, with thinking off and
without reusing the prompt between messages. Times on your machine will differ. The script works on Linux, macOS and Windows, but only Linux
reports the memory of the process; elsewhere it saves the size of the model file, a low estimate.

## Go deeper

- Margaret Mitchell et al., _Model Cards for Model Reporting_ (2018), <https://arxiv.org/abs/1810.03993>
- Lingjiao Chen, Matei Zaharia and James Zou, _FrugalGPT_ (2023), <https://arxiv.org/abs/2305.05176>
