# Fine-tuning and LoRA

> Module 5, Large language models · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/fine-tuning-lora/)

Teach a pretrained model something new without moving any of its parameters: learn the change to
each matrix as the product of two thin ones, and take it off when you do not want it.

![Seven fine-tuning runs from no numbers trained to all of them: the two thin matrices get thicker, their product fills the change to the weight matrix, and the loss on the new task falls toward full fine-tuning](../../../web/public/media/m05_llms/l04_fine_tuning_lora/lora-ranks.gif)

## What is here

| File | What it does |
|---|---|
| `fine_tuning_lora.py` | LoRA from scratch: the low-rank product, a `LoRALinear` layer, attaching, merging and removing adapters |
| `gpt.py` | The model being fine-tuned: a character-level GPT with 212,480 parameters |
| `train.py` | The experiment: pretrain, then fine-tune fully and with LoRA at 5 ranks on 2 choices of matrices |
| `with_peft.py` | The same with the `peft` library on SmolLM2-135M (Apache-2.0) |
| `distill.py` | Distillation and synthetic data: a student learns from the pretrained model's probabilities or from its text, and three generations train on each other's text |
| `export.py` | Writes the data the page shows to `web/public/data/m05_llms/l04_fine_tuning_lora/` |
| `test_fine_tuning_lora.py` | The small example by hand, frozen weights stay frozen, merging and removing are exact, the exported runs |

## Run it

```bash
uv run python -m lessons.m05_llms.l04_fine_tuning_lora.fine_tuning_lora     # demo, a second
uv run python -m lessons.m05_llms.l04_fine_tuning_lora.train                # the experiment: about 12 minutes on 4 CPU cores
uv run python -m lessons.m05_llms.l04_fine_tuning_lora.distill              # distillation: about 7 minutes
uv run python -m lessons.m05_llms.l04_fine_tuning_lora.export               # regenerate the page's data
uv run --with peft python -m lessons.m05_llms.l04_fine_tuning_lora.with_peft  # with the peft library
uv run pytest lessons/m05_llms/l04_fine_tuning_lora                         # tests, offline
```

The experiment downloads Tiny Shakespeare (1.1 MB, public domain text) on the first run.
`with_peft.py` downloads a model of about 270 MB.

Expected output of the demo:

```text
A 4 by 4 matrix has 16 parameters. A rank-1 change needs 4 + 4 = 8:
B (4 by 1): [ 1.  0. -1.  2.]  A (1 by 4): [ 2.  1.  0. -1.]
B A =
[[ 2.  1.  0. -1.]
 [ 0.  0.  0.  0.]
 [-2. -1.  0.  1.]
 [ 4.  2.  0. -2.]]
rank of B A: 1
x = [1. 0. 2. 1.]  A x = [1.]  B (A x) = [ 1.  0. -1.  2.]
W0 x = [ 4. -2.  3.  3.]  (W0 + B A) x = [ 5. -2.  2.  5.]

Parameters to train for one 4096 by 4096 matrix (the width of a 7B-parameter LLM):
  rank  1:     8,192  (0.05% of 16,777,216)
  rank  4:    32,768  (0.20% of 16,777,216)
  rank  8:    65,536  (0.39% of 16,777,216)
  rank 16:   131,072  (0.78% of 16,777,216)
  rank 64:   524,288  (3.12% of 16,777,216)

LoRA on a linear layer of 64 inputs and 64 outputs, rank 4, alpha 8:
  output equals the frozen layer's before training: True
  trainable: 512 of 4672
  after a change to B, merged layer differs from the adapter by at most 1.9e-06
  rank of the change: 4
```

## How it works

A LoRA layer computes $W x = W_0 x + \frac{\alpha}{r} B (A x)$. $W_0$ is frozen, $A$ is
$r \times d_\text{in}$ and starts random, $B$ is $d_\text{out} \times r$ and starts at zero, so
the model starts unchanged. Only $r\,(d_\text{in} + d_\text{out})$ numbers are trained.

The new task is the same corpus in capital letters. Loss on held-out text, in nats per character:

| Run | Numbers trained | New task | Old task |
|---|---|---|---|
| no fine-tuning | 0 | 4.65 | 1.74 |
| LoRA rank 1, query and value | 1,024 (0.5%) | 2.35 | 4.43 |
| LoRA rank 16, query and value | 16,384 (7.7%) | 2.10 | 4.53 |
| LoRA rank 1, every linear layer | 4,608 (2.2%) | 2.09 | 4.98 |
| LoRA rank 16, every linear layer | 73,728 (34.7%) | 1.81 | 5.29 |
| full fine-tuning | 212,480 (100%) | 1.71 | 6.58 |

Remove the adapter and the old-task loss is 1.74 again, because $W_0$ never moved. Merge it and the
outputs stay the same while the extra work disappears. The learning rates differ (0.003 for LoRA,
0.001 for full fine-tuning) and every run has one seed, so read small differences with care.

## Go deeper

- Hu et al., _LoRA: Low-Rank Adaptation of Large Language Models_ (2021), [arXiv:2106.09685](https://arxiv.org/abs/2106.09685). The method of this lesson.
- Dettmers et al., _QLoRA: Efficient Finetuning of Quantized LLMs_ (2023), [arXiv:2305.14314](https://arxiv.org/abs/2305.14314). Adapters on a 4-bit model, and the experiments on where to put them.
