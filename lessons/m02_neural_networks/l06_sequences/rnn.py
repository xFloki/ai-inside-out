"""A character-level recurrent neural network (RNN) from scratch in NumPy.

The network reads text one character at a time. Everything it remembers about
the characters so far lives in one vector, the hidden state `h`, which it
updates at every step and uses to predict the next character.

Run the demo from the repository root (trains on one sentence, a few seconds):

    uv run python -m lessons.m02_neural_networks.l06_sequences.rnn
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything

Params = dict[str, np.ndarray]

DEMO_TEXT = "the quick brown fox jumps over the lazy dog. "


def one_hot(index: int, size: int) -> np.ndarray:
    x = np.zeros(size)
    x[index] = 1.0
    return x


def init_rnn(vocab_size: int, hidden_size: int, rng: np.random.Generator) -> Params:
    scale = 1.0 / np.sqrt(hidden_size)
    return {
        "W_xh": rng.uniform(-scale, scale, size=(hidden_size, vocab_size)),  # input -> hidden
        "W_hh": rng.uniform(-scale, scale, size=(hidden_size, hidden_size)),  # hidden -> hidden
        "b_h": np.zeros(hidden_size),
        "W_hy": rng.uniform(-scale, scale, size=(vocab_size, hidden_size)),  # hidden -> logits
        "b_y": np.zeros(vocab_size),
    }


# region: step
def rnn_step(p: Params, x: np.ndarray, h: np.ndarray) -> np.ndarray:
    """One step of the recurrence: mix the new input into the old memory.

    x: (vocab_size,) the current character, one-hot. h: (hidden_size,) the memory so far.
    Returns the new hidden state, every value between -1 and 1.
    """
    return np.tanh(p["W_xh"] @ x + p["W_hh"] @ h + p["b_h"])


def forward(p: Params, ids: list[int], h0: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Read a whole sequence. The same weights are used at every step.

    Returns the hidden states, (T + 1, hidden_size) with h0 first, and the
    logits for the next character at each step, (T, vocab_size).
    """
    vocab_size = p["W_xh"].shape[1]
    hs, logits = [h0], []
    for index in ids:
        h = rnn_step(p, one_hot(index, vocab_size), hs[-1])
        hs.append(h)
        logits.append(p["W_hy"] @ h + p["b_y"])
    return np.array(hs), np.array(logits)


# endregion


def softmax(logits: np.ndarray) -> np.ndarray:
    e = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


# region: bptt
def loss_and_grads(
    p: Params, ids: list[int], targets: list[int], h0: np.ndarray
) -> tuple[float, Params, np.ndarray]:
    """Cross-entropy of the next-character predictions, and its gradients.

    Backpropagation through time: walk the sequence backwards, and at each
    step pass the gradient on to the step before through W_hh.
    """
    hs, logits = forward(p, ids, h0)
    probs = softmax(logits)  # (T, vocab_size)
    T = len(ids)
    loss = -np.mean(np.log(probs[np.arange(T), targets]))

    grads = {name: np.zeros_like(value) for name, value in p.items()}
    dh_next = np.zeros_like(h0)  # gradient arriving from the future
    for t in reversed(range(T)):
        dlogits = probs[t].copy()
        dlogits[targets[t]] -= 1.0  # softmax + cross-entropy: p - y
        dlogits /= T
        grads["W_hy"] += np.outer(dlogits, hs[t + 1])
        grads["b_y"] += dlogits
        dh = p["W_hy"].T @ dlogits + dh_next  # from this step's prediction, and from later steps
        dz = dh * (1.0 - hs[t + 1] ** 2)  # back through tanh
        grads["W_xh"][:, ids[t]] += dz  # the input is one-hot: only one column gets gradient
        grads["W_hh"] += np.outer(dz, hs[t])
        grads["b_h"] += dz
        dh_next = p["W_hh"].T @ dz  # hand it to step t - 1
    return float(loss), grads, hs[-1]


# endregion


# region: fading
def gradient_reach(p: Params, hs: np.ndarray) -> np.ndarray:
    """How much of a gradient that starts at the last step survives going back in time.

    Start with a gradient of length 1 on the last hidden state and push it
    back one step at a time. Each step multiplies it by the tanh slope
    (1 - h^2, at most 1) and by W_hh. Returns its length after 0, 1, 2, ... steps.
    """
    g = np.ones(hs.shape[1]) / np.sqrt(hs.shape[1])  # length 1
    norms = [1.0]
    for t in reversed(range(1, len(hs) - 1)):
        g = p["W_hh"].T @ (g * (1.0 - hs[t + 1] ** 2))
        norms.append(float(np.linalg.norm(g)))
    return np.array(norms)


# endregion


def clip(grads: Params, max_norm: float) -> Params:
    """Scale the whole gradient down if it is longer than max_norm (exploding gradients)."""
    total = np.sqrt(sum(np.sum(g**2) for g in grads.values()))
    if total > max_norm:
        grads = {name: g * (max_norm / total) for name, g in grads.items()}
    return grads


def train(
    text: str,
    rng: np.random.Generator,
    hidden_size: int = 32,
    seq_len: int = 16,
    steps: int = 1500,
    lr: float = 0.1,
) -> tuple[Params, list[str], list[float]]:
    """Train a character RNN on `text` with plain gradient descent. Returns (params, chars, losses)."""
    chars = sorted(set(text))
    index = {ch: i for i, ch in enumerate(chars)}
    data = [index[ch] for ch in text]
    p = init_rnn(len(chars), hidden_size, rng)
    losses = []
    h = np.zeros(hidden_size)
    position = 0
    for _ in range(steps):
        if position + seq_len + 1 > len(data):
            position, h = 0, np.zeros(hidden_size)  # start of the text: empty memory
        ids = data[position : position + seq_len]
        targets = data[position + 1 : position + seq_len + 1]
        loss, grads, h = loss_and_grads(p, ids, targets, h)
        for name, g in clip(grads, max_norm=1.0).items():
            p[name] -= lr * g
        losses.append(loss)
        position += seq_len
    return p, chars, losses


def sample(p: Params, chars: list[str], start: str, n: int, rng: np.random.Generator) -> str:
    """Generate n characters: predict, draw one from the probabilities, feed it back in."""
    index = {ch: i for i, ch in enumerate(chars)}
    h = np.zeros(p["W_hh"].shape[0])
    current = index[start]
    out = [start]
    for _ in range(n):
        h = rnn_step(p, one_hot(current, len(chars)), h)
        probs = softmax(p["W_hy"] @ h + p["b_y"])
        current = int(rng.choice(len(chars), p=probs))
        out.append(chars[current])
    return "".join(out)


def main() -> None:
    rng = seed_everything(0)
    text = DEMO_TEXT * 20
    p, chars, losses = train(text, rng)
    print(f"text: {DEMO_TEXT!r} repeated 20 times, {len(chars)} distinct characters")
    print(
        f"loss: {np.mean(losses[:10]):.2f} at the start, {np.mean(losses[-10:]):.2f} after 1,500 steps"
    )
    print(f"sample: {sample(p, chars, 't', 60, rng)!r}")
    ids = [chars.index(ch) for ch in DEMO_TEXT[:30]]
    hs, _ = forward(p, ids, np.zeros(32))
    reach = gradient_reach(p, hs)
    print("gradient left after going back 0, 5, 10, 20 steps:", np.round(reach[[0, 5, 10, 20]], 4))


if __name__ == "__main__":
    main()
