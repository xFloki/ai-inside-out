"""The shell game: a task that cannot be answered without following every step.

A ball sits under one of five cups. Twelve times in a row, two cups trade
places. Where is the ball at the end? There is no shortcut: the only way to
know is to follow the ball through every swap, one after the other. That makes
it a clean test of how many steps of computation a model can do before it has
to answer.

This file holds the task and the way a problem is written as tokens.
"""

from __future__ import annotations

import numpy as np

N_CUPS = 5
N_SWAPS = 12
SWAPS = [(i, j) for i in range(1, N_CUPS + 1) for j in range(i + 1, N_CUPS + 1)]  # 10 pairs

# How often the model writes the ball's position down. A stride of 1 writes it after
# every swap, a stride of 12 not at all. What it writes before the answer is its thinking.
STRIDES = [12, 6, 4, 3, 2, 1]
THOUGHTS = {stride: N_SWAPS // stride - 1 for stride in STRIDES}  # 0, 1, 2, 3, 5, 11 tokens

# ---- vocabulary: 24 tokens
BOS = 0
POSITION = {cup: cup for cup in range(1, N_CUPS + 1)}  # tokens 1..5: "the ball is under cup c"
SWAP = {pair: 6 + k for k, pair in enumerate(SWAPS)}  # tokens 6..15: "cups i and j trade places"
THINK = 16  # end of the question; everything after it is written by the model
BUDGET = {stride: 17 + k for k, stride in enumerate(STRIDES)}  # tokens 17..22: how much to think
PAD = 23
VOCAB_SIZE = 24
PROMPT_LENGTH = 4 + N_SWAPS  # BOS, budget, start, 12 swaps, THINK
BLOCK_SIZE = PROMPT_LENGTH + N_SWAPS  # the longest sequence: 11 thoughts and the answer


# region: task
def move(ball: int, swap: tuple[int, int]) -> int:
    """Where the ball is after cups ``i`` and ``j`` trade places."""
    i, j = swap
    if ball == i:
        return j
    if ball == j:
        return i
    return ball  # the ball's cup was not touched


def follow(start: int, swaps: list[tuple[int, int]]) -> list[int]:
    """The ball's position after every swap. The last entry is the answer."""
    positions, ball = [], start
    for swap in swaps:
        ball = move(ball, swap)
        positions.append(ball)
    return positions


# endregion


def random_problem(rng: np.random.Generator) -> tuple[int, list[tuple[int, int]]]:
    start = int(rng.integers(1, N_CUPS + 1))
    swaps = [SWAPS[k] for k in rng.integers(0, len(SWAPS), size=N_SWAPS)]
    return start, swaps


# region: tokens
def encode_prompt(start: int, swaps: list[tuple[int, int]], stride: int) -> list[int]:
    """The question as tokens: how much to think, where the ball starts, the 12 swaps."""
    return [BOS, BUDGET[stride], POSITION[start], *(SWAP[s] for s in swaps), THINK]


def target_tokens(start: int, swaps: list[tuple[int, int]], stride: int) -> list[int]:
    """What a perfect model writes: the ball's position every ``stride`` swaps.

    The last token is the answer. The ones before it are the thinking.
    """
    positions = follow(start, swaps)
    return [POSITION[positions[k]] for k in range(stride - 1, N_SWAPS, stride)]


# endregion


def decode(tokens: list[int]) -> str:
    """Tokens as text, for printing."""
    names = {BOS: "<s>", THINK: "=", PAD: "_"}
    names.update({token: str(cup) for cup, token in POSITION.items()})
    names.update({token: f"{i}↔{j}" for (i, j), token in SWAP.items()})
    names.update({token: f"[think {THOUGHTS[s]}]" for s, token in BUDGET.items()})
    return " ".join(names[int(t)] for t in tokens)


def training_batch(rng: np.random.Generator, batch_size: int) -> np.ndarray:
    """Random problems with random budgets, padded to ``BLOCK_SIZE``. ``(batch, BLOCK_SIZE)``."""
    batch = np.full((batch_size, BLOCK_SIZE), PAD, dtype=np.int64)
    for row in batch:
        start, swaps = random_problem(rng)
        stride = STRIDES[int(rng.integers(len(STRIDES)))]
        sequence = encode_prompt(start, swaps, stride) + target_tokens(start, swaps, stride)
        row[: len(sequence)] = sequence
    return batch
