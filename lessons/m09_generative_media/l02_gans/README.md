# GANs

> Module 9, Generative media · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/generative-media/gans/)

Two networks play against each other: a generator makes fake points, a discriminator tells them
from real ones. On a ring of eight small clouds you can see the generator succeed, or crowd onto
one cloud, depending on how fast its opponent learns.

## What is here

| File                | What it does                                                                                  |
| ------------------- | --------------------------------------------------------------------------------------------- |
| `gans.py`           | The data, both networks, both losses, the training loop, the R1 penalty, and the x·y game     |
| `with_libraries.py` | The same discriminator with PyTorch's spectral normalization                                  |
| `export.py`         | Writes the data the page shows to `web/public/data/m09_generative_media/l02_gans/`            |
| `test_gans.py`      | Hand-computed losses, the x·y game, the penalty, short training runs, checks of the export    |

## Run it

```bash
uv run python -m lessons.m09_generative_media.l02_gans.gans             # demo, about 20 seconds
uv run python -m lessons.m09_generative_media.l02_gans.with_libraries   # with and without spectral normalization
uv run python -m lessons.m09_generative_media.l02_gans.export           # regenerate the page's data, about 3 minutes
uv run pytest lessons/m09_generative_media/l02_gans                     # tests
```

Expected output of the demo (seed 0, CPU):

```text
The x*y game, both players stepping at once with learning rate 0.5:
  step 0: x =  1.000  y =  1.000  distance from balance = 1.414
  step 1: x =  0.500  y =  1.500  distance from balance = 1.581
  step 2: x = -0.250  y =  1.750  distance from balance = 1.768
  step 3: x = -1.125  y =  1.625  distance from balance = 1.976
  step 4: x = -1.938  y =  1.062  distance from balance = 2.210

Training a GAN on the ring of eight clouds, with D learning 3x faster than G
   step   D loss   G loss   clouds covered   points on a cloud
   1000    1.328    0.825          8 of 8            85%
   2000    1.370    0.749          8 of 8            92%
   3000    1.375    0.729          8 of 8            94%
   4000    1.372    0.740          8 of 8            95%
   5000    1.382    0.724          8 of 8            95%

At perfect balance D outputs 0.5 everywhere: D loss = 2 ln 2 = 1.386, G loss = ln 2 = 0.693
```

The result depends on the seed, so the page compares four.

## How it works

**The networks.** Both are small MLPs. The generator turns two random numbers into a point; the
discriminator turns a point into one logit, the evidence that it is real.

**The losses.** The discriminator is a two-class classifier, and the generator wants its fakes
called real:

$$
\mathcal{L}_D = -\ln D(\mathbf{x}) - \ln(1 - D(G(\mathbf{z}))), \qquad
\mathcal{L}_G = -\ln D(G(\mathbf{z}))
$$

If the fakes were perfect, the best discriminator would answer 0.5 everywhere, with losses of
1.386 and 0.693.

**What goes wrong.** Clouds covered at the end of 6,000 rounds, for four seeds:

| Discriminator                       | Clouds covered |
| ----------------------------------- | -------------- |
| learns 5x slower than the generator | 1, 1, 1, 1     |
| same speed                          | 0, 7, 8, 8     |
| learns 3x faster                    | 8, 8, 7, 8     |
| same speed, with the R1 penalty     | 8, 8, 8, 8     |
| same speed, with spectral norm      | 1, 0, 1, 0     |

The slow run ends with losses close to the perfect balance, so the loss does not show the
failure. `xy_game` shows the instability in two numbers: each player improves its own goal at
every step, and together they spiral away from the balance, until a penalty pulls them in.

## Go deeper

- Ian Goodfellow and others, "Generative Adversarial Networks", 2014, [arXiv:1406.2661](https://arxiv.org/abs/1406.2661).
- Luke Metz and others, "Unrolled Generative Adversarial Networks", 2016, [arXiv:1611.02163](https://arxiv.org/abs/1611.02163).
- Axel Sauer and others, "Adversarial Diffusion Distillation", 2023, [arXiv:2311.17042](https://arxiv.org/abs/2311.17042).
- Lars Mescheder, Andreas Geiger and Sebastian Nowozin, "Which Training Methods for GANs do actually Converge?", 2018, [arXiv:1801.04406](https://arxiv.org/abs/1801.04406).
