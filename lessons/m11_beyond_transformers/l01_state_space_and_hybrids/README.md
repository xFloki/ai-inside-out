# State-space models and hybrids

> Module 11, Beyond transformers · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/beyond-transformers/state-space-and-hybrids/)

A minimal selective state-space layer, the idea behind Mamba, and a game that shows what
"selective" buys. Also the memory bill of models that mix such layers with attention.

## What is here

| File                              | What it does                                                                |
| --------------------------------- | --------------------------------------------------------------------------- |
| `ssm.py`                          | The layer, plain and selective, and the memory arithmetic. Start here.      |
| `experiment.py`                   | The dungeon game: two tiny models must remember which key the player holds. |
| `controls.py`                     | Checks the explanation: is it size, and is it only fading? About a minute.  |
| `with_transformers.py`            | A real Mamba layer from Hugging Face Transformers, tiny and untrained.      |
| `export.py`                       | Trains both models and writes `memory.json` and `tracker.json`.             |
| `test_state_space_and_hybrids.py` | One step by hand, no look into the future, the numbers on the page.         |

## Run it

From the repository root:

```bash
uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.ssm   # the layer and the memory bill
uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.experiment   # train and compare, about a minute
uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.with_transformers   # the library version
uv run python -m lessons.m11_beyond_transformers.l01_state_space_and_hybrids.export   # regenerate the page's data
uv run pytest lessons/m11_beyond_transformers/l01_state_space_and_hybrids   # tests
```

Nothing is downloaded. Everything runs on a CPU.

Expected output of `ssm`:

```text
input of 1000 tokens, output (1, 1000, 8) and a state of 32
All attention          0.20 GB      6.29 GB    196.61 GB
1 in 4 attention       0.12 GB      1.65 GB     49.23 GB
1 in 8 attention       0.11 GB      0.87 GB     24.66 GB
All state-space        0.10 GB      0.10 GB      0.10 GB
```

And of `experiment`:

```text
plain       316 parameters  accuracy 95.0%
           0, 5, 10, 20 and 40 events after the key: 100% 99% 96% 90% 45%
selective   700 parameters  accuracy 100.0%
           0, 5, 10, 20 and 40 events after the key: 100% 100% 100% 100% 100%
```

## How it works

The layer carries a state of fixed size and updates it once per token:

```text
keep = exp(−step · rate)
state ← keep · state + (1 − keep) · write · x
y = read · state
```

`rate` is learned and different for every slot. In the plain layer `step`, `write` and `read`
are learned constants. In the selective layer a linear map computes them from the token. That lets
the token decide: a step near zero freezes the state, a large one wipes it.

The game sends 64 events. About 8% are keys, and each key replaces the one before. The plain
model has to use the same fading speeds for every event, so it forgets during long waits: 40 events after
a key it is right 45% of the time. The selective model learns to clear most of its state when a
key arrives and to hold some slots almost still for noise, and is right every time. After 52 events
of noise its best slot still has 80% of the key, against 5% in the plain model. It has more
parameters (700 against 316), all of them in the map that computes the settings.

`controls.py` checks two explanations. Size is not the reason: a selective model with 292 parameters
is right 100% of the time after 40 events, and a plain one with 772 only 65%. And fading is not the
only reason: with everything that noise writes into the plain state set to zero, the same trained
model goes from 45% to 85%.

The memory numbers are arithmetic for a made-up 48-layer model, at 2 bytes per number. A
state-space layer there holds 1,048,576 numbers, as many as an attention cache of 512 tokens.

Real implementations train with a parallel scan instead of this loop, and add a gate and a short
convolution.

## Go deeper

- Albert Gu and Tri Dao, _Mamba: Linear-Time Sequence Modeling with Selective State Spaces_
  (2023), [arXiv:2312.00752](https://arxiv.org/abs/2312.00752).
- Aakash Lahoti and others, _Mamba-3_ (2026), [arXiv:2603.15569](https://arxiv.org/abs/2603.15569).
- Angelos Katharopoulos and others, _Transformers are RNNs_ (2020),
  [arXiv:2006.16236](https://arxiv.org/abs/2006.16236).
- Bo Peng and others, _RWKV-7 "Goose"_ (2025), [arXiv:2503.14456](https://arxiv.org/abs/2503.14456).
