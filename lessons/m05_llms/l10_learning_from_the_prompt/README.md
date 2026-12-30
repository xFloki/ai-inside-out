# Learning from the prompt

> Module 5, Large language models · lesson 10 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/learning-from-the-prompt/)

In-context learning, and the attention heads that copy a pattern forward.

## What is here

| File                               | What it does                                                                                         |
| ---------------------------------- | ---------------------------------------------------------------------------------------------------- |
| `copy_model.py`                    | An attention-only model that learns to continue random strings that repeat, with one or two layers   |
| `gpt2_heads.py`                    | Finds the copying heads of GPT-2 small and switches them off                                         |
| `few_shot.py`                      | Counts how many of 60 words Qwen3 0.6B sorts correctly after 0 to 32 examples                        |
| `export.py`                        | Writes the data the page shows to `web/public/data/m05_llms/l10_learning_from_the_prompt/`           |
| `test_learning_from_the_prompt.py` | Tests: the repeat, the two steps in the attention, one layer against two, switching a head off and on  |

## Run it

```bash
uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.copy_model    # 20 seconds, 4 CPU cores
uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.gpt2_heads    # downloads GPT-2 (550 MB)
uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.few_shot      # downloads Qwen3 0.6B (1.5 GB)
uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.export        # regenerate the page's data
uv run pytest lessons/m05_llms/l10_learning_from_the_prompt                  # tests
```

Expected output of `copy_model`:

```text
guessing blindly: loss 3.58, right 3%
1 layer(s): first copy 3.72, later copies 2.39 (27% right)
2 layer(s): first copy 3.78, later copies 0.24 (92% right)
  without layer 1: 16% right
  without layer 2: 5% right
```

And of `gpt2_heads` (layers and heads counted from 0):

```text
layer  5, head  5: 93%
layer  5, head  1: 91%
layer  7, head 10: 90%
layer  6, head  9: 90%
layer  7, head  2: 83%
0 heads off: second copy 0.27, 99% right
4 heads off: second copy 2.26, 72% right
8 heads off: second copy 8.95, 15% right
looks one token back: layer 4, head 11, 99%
8 such heads off: 76% right
```

## How it works

Every training string is random, new, and repeats after 6 to 20 letters. No string comes back, so
the parameters cannot store any; the only way to predict a letter is to find the last place where
the current letter appeared and to copy what followed it.

That takes two attention layers. A head in the first looks one place back and writes into each
letter which letter came before it. A head in the second, the induction head, looks for the letters
whose note names the current one, and copies them. A single layer builds its keys from a letter and
its place alone, so it cannot ask "who came after k?".

Training the two-layer model shows both patterns forming together, around step 180, when the
accuracy jumps. The same pattern exists in GPT-2: on random tokens that repeat, twelve of its 144
heads put more than 40% of their attention on the token that followed last time. Setting the output
of the eight strongest to zero takes the accuracy on the second copy from 99% to 15%; eight random
others leave it at 97%.

The few-shot experiment shows the skill from outside. The model picks between two labels by the
logits of the next token (the first token of each: the invented names are longer than one). With invented labels it goes from 29 to 57 of 60 with eight examples.

GPT-2 is published under the MIT license, Qwen3 0.6B under Apache 2.0.

## Go deeper

- Catherine Olsson and others, _In-context Learning and Induction Heads_ (2022), [arXiv:2209.11895](https://arxiv.org/abs/2209.11895).
- Kayo Yin and Jacob Steinhardt, _Which Attention Heads Matter for In-Context Learning?_ (2025), [arXiv:2502.14010](https://arxiv.org/abs/2502.14010).
- Jerry Wei and others, _Larger language models do in-context learning differently_ (2023), [arXiv:2303.03846](https://arxiv.org/abs/2303.03846).
- Tom Brown and others, _Language Models are Few-Shot Learners_ (2020), [arXiv:2005.14165](https://arxiv.org/abs/2005.14165).
