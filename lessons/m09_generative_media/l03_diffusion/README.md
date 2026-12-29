# Diffusion

> Module 9, Generative media · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/generative-media/diffusion/)

Destroy data with noise in small steps, train a network to spot the noise, and run it backwards
to turn pure noise into new data. Everything happens on 2D points, so you can watch every step.

![The letters AI dissolve into random points, then a trained network turns other random points into the letters](../../../web/public/media/m09_generative_media/l03_diffusion/denoising-lab.gif)

## What is here

| File                | What it does                                                                                    |
| ------------------- | ----------------------------------------------------------------------------------------------- |
| `diffusion.py`      | Noise schedules, forward process, the denoiser, training, sampling, the three 2D shapes         |
| `train.py`          | Trains six denoisers: three shapes, each with the linear and the cosine schedule                |
| `with_libraries.py` | The same schedule and sampling loop with Hugging Face `diffusers` (optional)                    |
| `export.py`         | Writes the data the page shows to `web/public/data/m09_generative_media/l03_diffusion/`         |
| `test_diffusion.py` | Schedules, hand-computed steps, training outcome, `diffusers` formula, checks of the export     |

## Run it

```bash
uv run python -m lessons.m09_generative_media.l03_diffusion.diffusion       # demo: trains for 15 seconds, then samples
uv run python -m lessons.m09_generative_media.l03_diffusion.train           # the six networks of the page, about 3 minutes
uv run python -m lessons.m09_generative_media.l03_diffusion.export          # regenerate the page's data
uv run pytest lessons/m09_generative_media/l03_diffusion                    # tests
uv run --with diffusers python -m lessons.m09_generative_media.l03_diffusion.with_libraries
```

Expected output of the demo (seed 0, CPU):

```text
Schedule: 200 steps, beta from 0.0005 to 0.10
  step   0: signal kept sqrt(alpha_bar) = 1.000
  step  50: signal kept sqrt(alpha_bar) = 0.725
  step 100: signal kept sqrt(alpha_bar) = 0.277
  step 200: signal kept sqrt(alpha_bar) = 0.006

Trained for 3000 steps: loss 0.422 -> 0.181

Distance from the samples to fresh data, as the noise is removed:
  step 200: 0.291
  step 150: 0.288
  step 100: 0.269
  step  50: 0.191
  step   0: 0.103
  (two fresh sets of data points are 0.011 apart)
```

The networks of the page train for 20,000 steps instead of 3,000 and reach 0.021.

## How it works

**Forward.** A schedule of small numbers `beta[1..200]` says how much noise each step adds. The
steps multiply into one formula that jumps from a clean point to any step:

$$
\mathbf{x}_t = \sqrt{\bar{\alpha}_t}\, \mathbf{x}_0 + \sqrt{1 - \bar{\alpha}_t}\, \boldsymbol{\varepsilon},
\qquad \bar{\alpha}_t = (1 - \beta_1) \cdots (1 - \beta_t)
$$

**Training.** Pick a point, a step and some noise, make the noisy point, and train a small MLP
(9,154 parameters) to predict the noise from the noisy point and the step, with squared error.

**Sampling.** Start from random points. At every step, subtract a part of the predicted noise and
add a little fresh noise. `respace` lets the same network visit fewer steps. The average distance
from the samples to the data ("AI" letters, 1,000 samples):

| Sampling steps  | 5     | 10    | 25    | 50    | 200   |
| --------------- | ----- | ----- | ----- | ----- | ----- |
| Linear schedule | 0.087 | 0.047 | 0.030 | 0.024 | 0.021 |
| Cosine schedule | 1.574 | 0.139 | 0.022 | 0.019 | 0.018 |

Pure noise is at 0.284, and two fresh sets of data points are 0.011 apart. With 5 steps, the
cosine schedule's first stride goes from almost no signal to a lot of it, and small errors of the
network are blown up.

## Go deeper

- Jonathan Ho, Ajay Jain and Pieter Abbeel, "Denoising Diffusion Probabilistic Models", 2020, [arXiv:2006.11239](https://arxiv.org/abs/2006.11239).
- Alex Nichol and Prafulla Dhariwal, "Improved Denoising Diffusion Probabilistic Models", 2021, [arXiv:2102.09672](https://arxiv.org/abs/2102.09672).
- Jiaming Song, Chenlin Meng and Stefano Ermon, "Denoising Diffusion Implicit Models", 2020, [arXiv:2010.02502](https://arxiv.org/abs/2010.02502).
- Jascha Sohl-Dickstein and others, "Deep Unsupervised Learning using Nonequilibrium Thermodynamics", 2015, [arXiv:1503.03585](https://arxiv.org/abs/1503.03585).
