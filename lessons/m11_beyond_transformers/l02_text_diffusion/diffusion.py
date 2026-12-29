"""Masked text diffusion: the training loss and the sampler, next to their left-to-right twins.

    uv run python -m lessons.m11_beyond_transformers.l02_text_diffusion.diffusion

Loads the trained weights that `train.py` wrote and generates a few sentences both ways.
"""

from __future__ import annotations

from itertools import pairwise

import torch
import torch.nn.functional as F

from lessons.common.export import read_tensors
from lessons.common.seeds import seed_everything
from lessons.m11_beyond_transformers.l02_text_diffusion.model import TinyTransformer
from lessons.m11_beyond_transformers.l02_text_diffusion.sentences import (
    LENGTH,
    MASK,
    all_sentences,
    decode,
    encode,
    patterns,
)

LESSON = "m11_beyond_transformers/l02_text_diffusion"
START = MASK  # the left-to-right model never sees a mask, so the same id marks "start of line"


# region: loss
def diffusion_loss(model: TinyTransformer, text: torch.Tensor) -> torch.Tensor:
    """Hide a random share of the characters, then ask for the hidden ones."""
    share = torch.rand(len(text), 1)  # one difficulty per sentence, from 0% to 100%
    hidden = torch.rand(text.shape) < share  # (B, T)
    hidden[torch.arange(len(text)), torch.randint(text.shape[1], (len(text),))] = True
    logits = model(text.masked_fill(hidden, MASK))  # (B, T, VOCAB)
    return F.cross_entropy(logits[hidden], text[hidden])


# endregion


def left_to_right_loss(model: TinyTransformer, text: torch.Tensor) -> torch.Tensor:
    """The usual GPT loss: every position predicts the next character."""
    start = torch.full((len(text), 1), START)
    logits = model(torch.cat([start, text[:, :-1]], dim=1))
    return F.cross_entropy(logits.flatten(0, 1), text.flatten())


def visible_probs(logits: torch.Tensor) -> torch.Tensor:
    """Softmax over the real characters: the mask itself is never a valid answer."""
    return logits[..., :MASK].softmax(-1)


def even_plan(n_hidden: int, steps: int) -> list[int]:
    """Split n_hidden characters over the rounds as evenly as whole numbers allow."""
    left = [n_hidden * (steps - step) // steps for step in range(steps + 1)]
    return [before - after for before, after in pairwise(left)]


# region: sampler
@torch.no_grad()
def unmask(
    model: TinyTransformer,
    canvas: torch.Tensor,
    steps: int,
    plan: list[int] | None = None,
    surest_first: bool = True,
) -> list[torch.Tensor]:
    """Fill every MASK in a (B, T) canvas in `steps` rounds. Returns the canvas after each one.

    `plan` says how many characters each round writes; without it, all rounds write the same.
    """
    canvas = canvas.clone()
    n_hidden = int((canvas[0] == MASK).sum())  # the same number in every row
    plan = plan or even_plan(n_hidden, steps)
    history = [canvas.clone()]
    for n_write in plan:
        probs = visible_probs(model(canvas))  # (B, T, chars): one guess per position, all at once
        guess = torch.multinomial(probs.flatten(0, 1), 1).view(canvas.shape)
        sure = probs.gather(-1, guess[..., None])[..., 0]  # probability of its own guess
        if not surest_first:
            sure = torch.rand_like(sure)  # write at random places instead
        sure = sure.masked_fill(canvas != MASK, -1)  # finished characters stay as they are
        keep = sure.topk(n_write, dim=-1).indices  # write only the surest guesses
        canvas.scatter_(1, keep, guess.gather(1, keep))
        history.append(canvas.clone())
    return history


# endregion


@torch.no_grad()
def write_left_to_right(model: TinyTransformer, n: int) -> torch.Tensor:
    """Generate n lines one character at a time: LENGTH calls of the model."""
    line = torch.full((n, 1), START)
    for _ in range(LENGTH):
        probs = visible_probs(model(line)[:, -1])
        line = torch.cat([line, torch.multinomial(probs, 1)], dim=1)
    return line[:, 1:]


def blank(n: int) -> torch.Tensor:
    return torch.full((n, LENGTH), MASK)


def share_correct(lines: torch.Tensor) -> float:
    """How many of the lines are sentences of the toy language?"""
    correct = {s.ljust(LENGTH) for s in all_sentences()}
    return sum(decode(line) in correct for line in lines.tolist()) / len(lines)


def variety(lines: torch.Tensor) -> dict:
    """How many different correct sentences there are, and how the lines spread over the patterns."""
    texts = [decode(line).rstrip() for line in lines.tolist()]
    return {
        "distinct": len(set(texts) & set(all_sentences())),
        "patterns": [sum(t in set(group) for t in texts) / len(texts) for group in patterns()],
    }


def load_model(name: str) -> TinyTransformer:
    """Rebuild a model from the weights the site also uses."""
    model = TinyTransformer(causal=name == "left_to_right")
    weights = read_tensors(LESSON, name)
    model.load_state_dict({k: torch.tensor(v, dtype=torch.float32) for k, v in weights.items()})
    return model.eval()


def main() -> None:
    seed_everything(0)
    model = load_model("diffusion")
    print("one sentence in 8 rounds:")
    for canvas in unmask(model, blank(1), 8):
        print("  ", decode(canvas[0].tolist()))
    print("filling a gap between fixed words:")
    canvas = torch.tensor(encode("the ##### key opens the green ######"))[None]
    print("  ", decode(unmask(model, canvas, 8)[-1][0].tolist()))
    print("left to right:")
    print("  ", decode(write_left_to_right(load_model("left_to_right"), 1)[0].tolist()))


if __name__ == "__main__":
    main()
