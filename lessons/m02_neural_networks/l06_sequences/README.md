# Sequences

> Module 2, Neural networks · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/neural-networks/sequences/)

A recurrent network reads text one character at a time and keeps everything it knows in one vector.
Here you write an RNN and backpropagation through time by hand, add the gates of an LSTM and a GRU,
and measure how fast each of them loses touch with what it read earlier.

## What is here

| File                | What it does                                                                                 |
| ------------------- | -------------------------------------------------------------------------------------------- |
| `rnn.py`            | A character RNN in NumPy: one step, backpropagation through time, training, sampling          |
| `gates.py`          | One LSTM step and one GRU step in NumPy, with PyTorch's parameter layout                      |
| `train.py`          | Trains an RNN, a GRU and an LSTM on Tiny Shakespeare and saves a checkpoint under `.cache/`   |
| `export.py`         | Writes the data the page shows to `web/public/data/m02_neural_networks/l06_sequences/`        |
| `test_sequences.py` | A step by hand, gradients against nudges, agreement with PyTorch, and the claims of the page |

## Run it

```bash
uv run python -m lessons.m02_neural_networks.l06_sequences.rnn      # demo: learn one sentence
uv run python -m lessons.m02_neural_networks.l06_sequences.gates    # demo: one LSTM and one GRU step
uv run python -m lessons.m02_neural_networks.l06_sequences.train    # train the three models (downloads 1 MB once)
uv run python -m lessons.m02_neural_networks.l06_sequences.export   # regenerate the page's data
uv run pytest lessons/m02_neural_networks/l06_sequences             # tests
```

Expected output of the `rnn` demo:

```text
text: 'the quick brown fox jumps over the lazy dog. ' repeated 20 times, 28 distinct characters
loss: 3.32 at the start, 0.03 after 1,500 steps
sample: 't.q qumcb over the lazy dog. the quick brown fow jumps over t'
gradient left after going back 0, 5, 10, 20 steps: [1.     0.2055 0.0316 0.0028]
```

`train` takes two to four minutes on 4 CPU cores, no GPU. The loss is measured on text the models
did not train on:

| Model | Parameters | Validation loss |
| ----- | ---------- | --------------- |
| RNN   | 12,609     | 1.903           |
| GRU   | 29,377     | 1.798           |
| LSTM  | 37,761     | 1.814           |

## How it works

The hidden state $h_t$ is computed from the current character $x_t$ and the state before it, with
the same weights at every position:

$$
h_t = \tanh(W_{xh}\, x_t + W_{hh}\, h_{t-1} + b_h)
$$

A linear layer turns $h_t$ into logits for the next character. `loss_and_grads` runs the loop
backwards: at each step the gradient is multiplied by the slope of tanh and by $W_{hh}$ before it is
handed to the step before. Many such factors in a row make it shrink exponentially, which
`gradient_reach` measures. An LSTM keeps a second state that is updated by keeping and adding,
$c_t = f_t \odot c_{t-1} + i_t \odot g_t$, so where the forget gate $f_t$ is close to 1 the
gradient passes almost unchanged.

`export.py` measures the effect on the trained models: the length of the gradient of one
prediction's loss with respect to each earlier character, as a geometric mean over 200 windows of
held-out text. Relative to the most recent character, one that lies 20 characters back keeps 0.009% in the
RNN, 0.014% in the GRU and 0.21% in the LSTM. It also runs the trained weights through the NumPy
steps of `rnn.py` and `gates.py` and stops if they disagree with PyTorch.

**Data.** Tiny Shakespeare, 1.1 million characters of Shakespeare's plays, collected by Andrej
Karpathy; the plays are in the public domain.

## Go deeper

- Andrej Karpathy, "The Unreasonable Effectiveness of Recurrent Neural Networks", 2015,
  [karpathy.github.io](https://karpathy.github.io/2015/05/21/rnn-effectiveness/).
- Sepp Hochreiter and Jürgen Schmidhuber, "Long Short-Term Memory", 1997.
- Felix Gers, Jürgen Schmidhuber and Fred Cummins, "Learning to Forget", 2000: the forget gate.
- Ilya Sutskever, Oriol Vinyals and Quoc Le, "Sequence to Sequence Learning with Neural Networks",
  2014, [arXiv:1409.3215](https://arxiv.org/abs/1409.3215).
- Dzmitry Bahdanau, Kyunghyun Cho and Yoshua Bengio, "Neural Machine Translation by Jointly Learning
  to Align and Translate", 2014, [arXiv:1409.0473](https://arxiv.org/abs/1409.0473).
