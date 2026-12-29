# Efficient inference

> Module 5, Large language models · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/efficient-inference/)

Quantization from scratch, applied to every weight matrix of GPT-2 small until it breaks, plus the
other ways to make a model fast: distillation, speculative decoding and local runtimes.

![Bits are removed from GPT-2 step by step: its weights snap to fewer and fewer levels, the counting survives down to 4 bits, and at 2 bits the model writes nonsense](../../../web/public/media/m05_llms/l06_efficient_inference/quantization-lab.gif)

## What is here

| File                           | What it does                                                                               |
| ------------------------------ | ------------------------------------------------------------------------------------------ |
| `quantize.py`                  | The mechanism in NumPy: codes and scales, three ways to share a scale, the error           |
| `gpt2_drift.py`                | Quantizes all of GPT-2 and measures size, perplexity and drift from the original           |
| `with_torch.py`                | The same round trip in one PyTorch call                                                    |
| `export.py`                    | Writes the data the page shows to `web/public/data/m05_llms/l06_efficient_inference/`      |
| `test_efficient_inference.py`  | Tests: the example worked by hand, error bounds, outliers, matrix layout, exported claims  |

## Run it

```bash
uv run python -m lessons.m05_llms.l06_efficient_inference.quantize    # the mechanism, instant
uv run python -m lessons.m05_llms.l06_efficient_inference.gpt2_drift  # break GPT-2, about one minute
uv run python -m lessons.m05_llms.l06_efficient_inference.with_torch  # compare with PyTorch
uv run python -m lessons.m05_llms.l06_efficient_inference.export      # regenerate the page's data
uv run pytest lessons/m05_llms/l06_efficient_inference                # tests
```

`gpt2_drift` and `export` need GPT-2 small (about 550 MB, downloaded on the first run). A CPU is enough.

Expected output of `quantize`:

```text
By hand, 3 bits (7 levels: -3 … 3)
  weights   [ 0.12 -0.5   0.33  0.9 ]
  scale     0.30   (largest weight 0.9 / largest code 3)
  codes     [ 0 -2  1  3]
  restored  [ 0.  -0.6  0.3  0.9]
  error     [-0.12 -0.1  -0.03 -0.  ]

A matrix like a real one: 64 x 768 small weights and a single outlier
  bits  scheme  bits/weight  SNR (dB)  levels used
     8  tensor         8.00      21.0  30 of 255
     8  row            8.02      37.5
     8  block          8.50      45.0
     4  tensor         4.00       0.2  4 of 15
     4  row            4.02      14.7
     4  block          4.50      20.1
```

Expected output of `gpt2_drift` (last column shortened):

```text
GPT-2 small, 302 evaluation tokens. Prompt: 'The Eiffel Tower is located in the city of'

bits  scheme   size MB  perplexity  drift (bits)  same top token  continuation
  32  float      497.8        26.0        0.0000          100.0%  ' London, and is the tallest building in…
   8  tensor     124.8        29.0        0.1775           75.8%  " Berlin, Germany, on the edge of the…
   8  row        125.1        28.0        0.0944           79.1%  " London's North End and is one of the…
   8  block      132.6        26.7        0.0225           90.1%  ' London, England. It is a landmark in…
   8  mixed      132.6        26.7        0.0225           90.1%  ' London, England. It is a landmark in…
   4  tensor      62.6      2598.9        6.6700            5.0%  ',,,,,,,.....'
   4  row         62.9   7188577.0       17.1985            1.3%  ' Wales Wales Wales Wales Wales Wales…
   4  block       70.4       612.1        4.8549           37.4%  ' Zurich. The tallest and tallest…
   4  mixed       90.1        28.9        0.1494           76.5%  ' London.\n\nThe Eiffel Tower is located in'
   2  tensor      31.6     52545.8       10.5377            0.0%  ' law guiActiveUn law guiActiveUn law…
   2  row         31.8  1530835642.9       25.5277           10.6%  ' the the the the the the the the the…
   2  block       39.3  3226264781934.0       38.3988            6.3%  ', the,,,,,,,,,,'
   2  mixed       68.9      2754.9        6.9468            9.6%  ' the- with the- with the- the- the-'

Perplexity when only one part is rounded to 4 bits, in blocks of 32:
  read_tokens              26.0
  positions                26.1
  all_but_tables           28.1
  score_tokens            621.5
  score_loud_columns      610.6
  score_other_columns      30.2
  score_shared_error       26.0
```

"London" is not a quantization error: the original GPT-2 small answers this prompt wrongly too.

## How it works

`quantize` finds the largest weight of a group, maps it to the largest code the bits allow, and
rounds every weight to a whole number of steps:

$$
s = \frac{\max_i |w_i|}{2^{b-1} - 1}, \qquad c_i = \mathrm{round}(w_i / s), \qquad \hat{w}_i = c_i \, s
$$

The error is at most half a step, and every bit removed about doubles the step. What decides quality is
who shares a step. With one scale per matrix (`tensor`), the largest weight stretches the step for
all the others. One scale per row or per block of 32 weights keeps an outlier's damage local.

`gpt2_drift.py` applies this to the 50 weight matrices of GPT-2 and puts the restored floats back,
so the measured damage is exactly that of the rounding. It shows something the matrix error alone
does not: at 4 bits, blocks are not enough, because the token table also scores every possible next token, and rounding it there takes perplexity from 26.0 to 621.5. Nearly all of that comes from 3 of the 768 columns, the ones that meet by far the largest numbers in the vector that scores the tokens. Rounding it only where tokens are
read in changes nothing, and the position table hardly matters. The `mixed` scheme keeps those two
tables at 8 bits and brings perplexity from 612 back to 28.9. Real 4-bit formats also give
sensitive tensors more bits.

This code measures quality, not speed: it restores the weights to floats before multiplying. A
real runtime multiplies with the small integers directly.

## Go deeper

- Benoit Jacob and others, _Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference_ (2017), [arXiv:1712.05877](https://arxiv.org/abs/1712.05877).
- Tim Dettmers and Luke Zettlemoyer, _The case for 4-bit precision: k-bit Inference Scaling Laws_
  (2022), [arXiv:2212.09720](https://arxiv.org/abs/2212.09720).
- Elias Frantar and others, _GPTQ: Accurate Post-Training Quantization for Generative Pre-trained
  Transformers_ (2022), [arXiv:2210.17323](https://arxiv.org/abs/2210.17323).
- Yaniv Leviathan, Matan Kalman and Yossi Matias, _Fast Inference from Transformers via Speculative
  Decoding_ (2022), [arXiv:2211.17192](https://arxiv.org/abs/2211.17192).
- Geoffrey Hinton, Oriol Vinyals and Jeff Dean, _Distilling the Knowledge in a Neural Network_ (2015), [arXiv:1503.02531](https://arxiv.org/abs/1503.02531). DistilBERT: Victor Sanh and others (2019), [arXiv:1910.01108](https://arxiv.org/abs/1910.01108).
