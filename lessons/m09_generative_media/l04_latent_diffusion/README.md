# Latent diffusion and guidance

> Module 9, Generative media · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/generative-media/latent-diffusion/)

A complete image generator in miniature. A VAE turns each digit into a code of two numbers, a
conditional model makes new codes, and classifier-free guidance decides how closely it follows
the requested digit. The model comes in two versions: diffusion and flow matching.

![Random codes travel through the latent space to the region of the requested digit while the decoder draws them](../../../web/public/media/m09_generative_media/l04_latent_diffusion/guided-paths.gif)

## What is here

| File                       | What it does                                                                                   |
| -------------------------- | ---------------------------------------------------------------------------------------------- |
| `tiny_vae.py`              | Stage 1: a small VAE with a 2D latent (explained in lesson 1)                                  |
| `latent_diffusion.py`      | Stage 2: the conditional network, both training targets, guidance, both samplers, measurements |
| `train.py`                 | Trains the VAE, encodes MNIST, then trains the diffusion and the flow matching model           |
| `export.py`                | Writes the data the page shows to `web/public/data/m09_generative_media/l04_latent_diffusion/` |
| `test_latent_diffusion.py` | Guidance arithmetic, samplers with exact predictors, training outcome, checks of the export    |

## Run it

```bash
uv run python -m lessons.m09_generative_media.l04_latent_diffusion.latent_diffusion  # demo on 8 x 8 digits, under a minute, no download
uv run python -m lessons.m09_generative_media.l04_latent_diffusion.train             # MNIST, all three networks, about 4 minutes
uv run python -m lessons.m09_generative_media.l04_latent_diffusion.export            # regenerate the page's data
uv run pytest lessons/m09_generative_media/l04_latent_diffusion                      # tests
```

Expected output of the demo (seed 0, CPU):

```text
Stage 1: a VAE turns 1797 digits of 64 pixels into codes of 2 numbers
  codes: mean [ 0.02 -0.03], std [0.97 0.98]
Stage 2: a conditional diffusion model on the codes, loss 0.396 -> 0.160

Ask for a 3. How many samples land among the 3s, and how spread out are they?
  guidance   lands among 3s   spread (std)
       0.0               8%           0.92
       1.0              83%           0.30
       2.0             100%           0.10
       4.0             100%           0.03
       8.0             100%           0.02
```

## How it works

**Two stages.** The VAE is trained first and then frozen. The generative model only ever sees its
codes, which is what makes real image generators affordable: the first Stable Diffusion works on
16,384 latent numbers instead of 786,432 pixel values.

**Guidance.** During training, 15% of the labels are hidden, so one network predicts both with and
without a label. Sampling combines the two predictions:

$$
\hat{\boldsymbol{\varepsilon}} = \boldsymbol{\varepsilon}_\text{without} + w \, (\boldsymbol{\varepsilon}_\text{with} - \boldsymbol{\varepsilon}_\text{without})
$$

On MNIST codes with the diffusion model, a scale of 0 lands on the requested digit 10% of the time,
1 gives 77%, and 2 gives 94%. The spread of the codes falls from 0.98 to 0.48 and 0.37; real codes
of one class have 0.54. Real digits score 80%, because the
classes overlap in two dimensions. At 8 hits drop to 80%: most 2s overshoot
their region, and most 9s land in the part they share with the 4s. With 50 steps instead of 20 the
2s are repaired, and hits are back at 94%. Training again with another number of CPU threads gives
slightly different networks, so these numbers can change, most of all at strong guidance.

**Flow matching.** The same network can learn the direction of the straight line from data to noise
instead of the noise. Its sampling paths are straighter, so few steps are enough: with 2 steps
the average distance to the nearest real code, and back, is 0.117, against 0.190 for diffusion. With 20 steps both
reach 0.073.

MNIST is by Yann LeCun, Corinna Cortes and Christopher Burges, CC BY-SA 3.0. The export contains
the latent coordinates of 2,000 digits, no images.

## Go deeper

- Robin Rombach and others, "High-Resolution Image Synthesis with Latent Diffusion Models", 2022, [arXiv:2112.10752](https://arxiv.org/abs/2112.10752).
- Jonathan Ho and Tim Salimans, "Classifier-Free Diffusion Guidance", 2022, [arXiv:2207.12598](https://arxiv.org/abs/2207.12598).
- Yaron Lipman and others, "Flow Matching for Generative Modeling", 2022, [arXiv:2210.02747](https://arxiv.org/abs/2210.02747).
- William Peebles and Saining Xie, "Scalable Diffusion Models with Transformers", 2022, [arXiv:2212.09748](https://arxiv.org/abs/2212.09748).
- Patrick Esser and others, "Scaling Rectified Flow Transformers for High-Resolution Image Synthesis", 2024, [arXiv:2403.03206](https://arxiv.org/abs/2403.03206).
