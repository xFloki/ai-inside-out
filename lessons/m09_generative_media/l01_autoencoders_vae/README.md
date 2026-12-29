# Autoencoders and VAEs

> Module 9, Generative media · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/generative-media/autoencoders-vae/)

Squeeze a 28 × 28 digit into two numbers and draw it back. A plain autoencoder leaves those
numbers scattered wherever training put them; a variational autoencoder (VAE) packs them into a
standard normal distribution, so almost any point you sample decodes to something plausible.

![A probe moving through the two-number latent space of a VAE while the decoder draws the digit for each position](../../../web/public/media/m09_generative_media/l01_autoencoders_vae/latent-explorer.gif)

## What is here

| File                | What it does                                                                                       |
| ------------------- | -------------------------------------------------------------------------------------------------- |
| `vae.py`            | The model (encoder, reparameterization, decoder), the loss, the training loop, a NumPy decoder     |
| `train.py`          | Trains a plain autoencoder and a VAE on MNIST, both with a 2D latent, and saves a checkpoint       |
| `with_libraries.py` | The KL term and the reparameterized sample with `torch.distributions`                              |
| `export.py`         | Writes the data the page shows to `web/public/data/m09_generative_media/l01_autoencoders_vae/`     |
| `test_vae.py`       | Hand-computed values, agreement with PyTorch, training outcomes, and checks of the committed export |

## Run it

```bash
uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.vae             # demo on 8 x 8 digits, about 5 seconds, no download
uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.with_libraries  # the torch.distributions version
uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.train           # MNIST, both models, about 4 minutes on 4 CPU cores
uv run python -m lessons.m09_generative_media.l01_autoencoders_vae.export          # regenerate the page's data from the checkpoint
uv run pytest lessons/m09_generative_media/l01_autoencoders_vae                    # tests
```

`train.py` downloads MNIST once (11 MB) into `.cache/`. The tests and the demo do not need it:
they use the 1,797 digits of 8 × 8 pixels that ship with scikit-learn.

Expected output of the demo (seed 0, CPU):

```text
Training a VAE on 1797 digits of 8 x 8 pixels (2 latent dimensions)
  epoch  1  reconstruction  33.56  KL  0.26
  epoch 10  reconstruction  24.70  KL  1.29
  epoch 20  reconstruction  23.17  KL  1.89
  epoch 30  reconstruction  22.65  KL  2.16
  epoch 40  reconstruction  22.33  KL  2.27
  epoch 50  reconstruction  22.21  KL  2.36
  epoch 60  reconstruction  21.98  KL  2.47

The first digit is a 0. The encoder gives it
  mu    = [-1.495  0.488]
  sigma = [0.423 0.243]
  KL    = 2.629

Decoding mu back to an image:
    ::####::    
    ####****    
  ::@@--..##::  
  --##..  **==  
  --**    ++==  
  ::##    ##--  
    %%++**%%..  
    ::%%%%--    

Decoding z = (0, 0), the center of the latent space:
    --**%%##--  
    ####++**--  
  ::##--::++::  
  ::******++..  
    ==++##++    
    ::::++**    
    ::++**==    
    --##**..
```

## How it works

The encoder is an MLP (784 → 256 → 128) with two output heads of two numbers each: a center `mu`
and a log-variance `log_var`. The decoder mirrors it (2 → 128 → 256 → 784) and outputs one logit
per pixel.

A plain autoencoder decodes `mu` directly and minimizes only the reconstruction loss, the
cross-entropy between output and input summed over the pixels. A VAE changes two things. It
decodes a noisy code, `z = mu + sigma * eps` with `eps` drawn from a standard normal, and it adds
a penalty for every code distribution that differs from the standard normal:

$$
\mathcal{L} = \underbrace{-\sum_i \big[ x_i \log \hat{x}_i + (1 - x_i) \log (1 - \hat{x}_i) \big]}_{\text{reconstruction}} + \underbrace{\tfrac{1}{2} \sum_j \big( \mu_j^2 + \sigma_j^2 - 1 - \log \sigma_j^2 \big)}_{\text{KL}}
$$

The noise forces nearby codes to decode to similar images, and the KL term keeps all codes close
to the origin at unit scale. On MNIST the VAE's codes end up with a standard deviation of 1.02
and 1.05; the plain autoencoder's run from −26 to 24. Samples from a
standard normal look like digits in both, but in the plain autoencoder's space only 0.2% of 10,000
land nearest to a 1, against 13.5% in the VAE's. The mean test reconstruction loss is 133.6 for
the autoencoder and 135.0 for the VAE (134.0 when it decodes `mu` without the noise).

`decode_numpy` is the decoder as three matrix multiplications. The page runs a TypeScript port
of it, tested against `decoder_check.json`.

MNIST is by Yann LeCun, Corinna Cortes and Christopher Burges, CC BY-SA 3.0. The export contains
ten test digits and the latent coordinates of 2,000 more.

## Go deeper

- Diederik Kingma and Max Welling, "Auto-Encoding Variational Bayes", 2013, [arXiv:1312.6114](https://arxiv.org/abs/1312.6114).
- Carl Doersch, "Tutorial on Variational Autoencoders", 2016, [arXiv:1606.05908](https://arxiv.org/abs/1606.05908).
- Irina Higgins and others, "beta-VAE: Learning Basic Visual Concepts with a Constrained Variational Framework", ICLR 2017.
- Robin Rombach and others, "High-Resolution Image Synthesis with Latent Diffusion Models", 2022, [arXiv:2112.10752](https://arxiv.org/abs/2112.10752).
