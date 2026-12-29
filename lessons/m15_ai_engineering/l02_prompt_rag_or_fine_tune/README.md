# Prompt, RAG or fine-tune

> Module 15, AI engineering day to day · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/ai-engineering/prompt-rag-or-fine-tune/)

Three ways to make a model do your job, and what each one can and cannot fix. One small open
model, Qwen3-0.6B, answers the help desk of an invented bike shop five ways: with a prompt alone,
with the whole help page in the prompt, with three retrieved facts (RAG), after a LoRA fine-tune,
and with the fine-tune and retrieval together. Every question is asked in the wording the
fine-tune trains on and in a second wording it never sees. Then the shop changes six facts, and
twenty questions about the world check what the fine-tune broke.

## What is here

| File | What it does |
|---|---|
| `helpdesk.py` | The invented shop: 30 facts, two wordings of each question, six changes, 20 test questions about the world, 30 more to train on |
| `methods.py` | The five methods: the messages each sends, retrieval by cosine, LoRA from scratch, reading the house format |
| `record.py` | The experiment on the real model (slow, about an hour on 4 CPU cores); writes `recorded/qwen3_0_6b.json` |
| `experiment.py` | Scores the committed recording, in a second |
| `export.py` | Writes the data the page shows to `web/public/data/m15_ai_engineering/l02_prompt_rag_or_fine_tune/` |
| `test_prompt_rag_or_fine_tune.py` | Grading by whole words, the change, the messages, LoRA starting as no change, the scores, the exported numbers |

## Run it

```bash
uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.experiment   # the recorded scores
uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.export       # regenerate the page's data
uv run pytest lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune               # tests, offline
uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.record --fresh   # record everything again
```

`record.py` downloads Qwen3-0.6B (Apache-2.0, about 1.2 GB) and all-MiniLM-L6-v2 (Apache-2.0,
about 90 MB) from Hugging Face. Decoding is greedy with thinking off, training is seeded, and the
run can be stopped and restarted: without `--fresh` it keeps every part already recorded.

Expected output of `experiment`:

```text
Recorded run: Qwen/Qwen3-0.6B, 30 facts, each asked in two wordings

method                      seen wording  new wording    wrong  format  tokens
prompt only                         4/30         3/30       50   51/60    91.0
whole page in the prompt           29/30        26/30        5   44/60   607.0
RAG, 3 facts                       29/30        25/30        6   46/60   148.0
fine-tune                          30/30        11/30       19   60/60    39.0
fine-tune + RAG                    27/30        14/30       19   60/60    96.0
careful fine-tune                  17/30         8/30       35   54/60    39.0
careful fine-tune + RAG            30/30        24/30        6   60/60    96.0

After the shop changes six facts (12 questions):
  whole page in the prompt   new answer 12, old answer  0
  RAG, 3 facts               new answer 11, old answer  0
  fine-tune                  new answer  0, old answer  9
  fine-tune + RAG            new answer  3, old answer  1
  careful fine-tune          new answer  0, old answer  4
  careful fine-tune + RAG    new answer 11, old answer  0

Questions about the world: 20/20 before any fine-tune, 6/20 after the first, 11/20 after the careful one
```

## How it works

The facts are invented so that the model cannot have read them in pretraining. A reply counts as
right if it contains an accepted answer as whole words, wrong if it is not right and does not
decline, and in the house format if it is one JSON object with exactly a topic from the list and
a reply. The first fine-tune trains LoRA adapters of rank 8 on the four attention projections of
all 28 layers (2.3 million numbers) on the 30 questions in their first wording, eight passes. The
careful fine-tune starts again from the base model and trains on 90 examples for four passes: the
30 questions alone, the same 30 with the three retrieved facts in the prompt, and 30 other
questions about the world answered by the base model itself.

## Sources

- Patrick Lewis and others, _Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks_ (2020), [arXiv:2005.11401](https://arxiv.org/abs/2005.11401).
- Oded Ovadia and others, _Fine-Tuning or Retrieval? Comparing Knowledge Injection in LLMs_ (2023), [arXiv:2312.05934](https://arxiv.org/abs/2312.05934).
- Zorik Gekhman and others, _Does Fine-Tuning LLMs on New Knowledge Encourage Hallucinations?_ (2024), [arXiv:2405.05904](https://arxiv.org/abs/2405.05904).
- Tianjun Zhang and others, _RAFT: Adapting Language Model to Domain Specific RAG_ (2024), [arXiv:2403.10131](https://arxiv.org/abs/2403.10131).
- Edward Hu and others, _LoRA: Low-Rank Adaptation of Large Language Models_ (2021), [arXiv:2106.09685](https://arxiv.org/abs/2106.09685).
- OpenAI, [API deprecations](https://developers.openai.com/api/docs/deprecations): self-serve fine-tuning shut down on 15 December 2026 (read on 29 December 2026).
