# Train your own LLM

> Module 13, Capstones · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/capstones/train-your-own-llm/)

The whole pipeline of a language model, at a size a laptop can train in an hour: 22,000 children's
stories, a byte-pair tokenizer, a GPT with 2.0 million parameters, four kinds of evaluation, and
sampling. The trained model runs in the browser on the lesson page.

## What is here

| File                         | Step                                                                          |
| ---------------------------- | ----------------------------------------------------------------------------- |
| `data.py`                    | 1. Download TinyStories (19 MB), clean it, split it by story                  |
| `tokenizer.py`               | 2. Learn 941 merges and encode text                                           |
| `model.py`                   | 3. The GPT, in PyTorch, with tied embeddings                                  |
| `train.py`                   | 4. The training loop, with checkpoints and a log                              |
| `evaluate.py`                | 5. Perplexity against counting models, paired endings, copying and loops      |
| `inference.py`               | 6. The model in NumPy: int8 weights, a KV cache, temperature and top-p        |
| `export.py`                  | Writes three checkpoints and all results for the page                         |
| `test_train_your_own_llm.py` | Offline tests on toy stories and on the exported model                        |

## Run it

From the repository root:

```bash
uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train --steps 300  # a few minutes
uv run python -m lessons.m13_capstones.c03_train_your_own_llm.train              # about an hour
uv run python -m lessons.m13_capstones.c03_train_your_own_llm.evaluate           # needs the full run
uv run pytest lessons/m13_capstones/c03_train_your_own_llm
```

The full run took 61 minutes on 4 CPU cores. What `evaluate` prints about it:

| Model                     |  Loss | Perplexity |
| ------------------------- | ----: | ---------: |
| Blind guess               | 6.931 |      1,024 |
| How common each token is  | 5.845 |        346 |
| What usually follows what | 3.481 |       32.5 |
| This GPT                  | 1.873 |        6.5 |

In the test of paired endings it gets 8 of 8 in grammar, 7 in everyday facts, 5 in who is who and 4
where one step of thinking is needed. The counting model gets 8, 4, 4 and 4: what training added is
everyday facts, and those are mostly common phrases, because the last three words of each beginning
are enough for the same 7. With 36 pairs of names swapped in three stories it gets 42, 21 and 22 of
72: it does not follow who did what.

## How it works

- **Data.** Whole stories are held out. Cutting inside a story would put its ending in the exam.
- **Tokenizer.** It starts from 82 characters and merges the most frequent neighbors until there are
  1,024 tokens. Token 0 marks the end of a story; that is how the model learns to stop.
- **Model.** 4 layers, 6 heads, 192 numbers per token, a context of 192 tokens. The output layer
  reuses the embedding table, which saves 196,608 parameters.
- **Training.** AdamW, 16 windows per step, a short warm-up and a cosine down from 0.002.
- **Browser.** `story.ts` repeats `inference.py` in TypeScript and is tested against its numbers.

## Go deeper

- Ronen Eldan and Yuanzhi Li, _TinyStories: How Small Can Language Models Be and Still Speak
  Coherent English?_ (2023), [arXiv:2305.07759](https://arxiv.org/abs/2305.07759). The dataset is
  published under CDLA-Sharing-1.0.
- Andrej Karpathy, [nanochat](https://github.com/karpathy/nanochat): the same pipeline for a rented
  machine with GPUs.
