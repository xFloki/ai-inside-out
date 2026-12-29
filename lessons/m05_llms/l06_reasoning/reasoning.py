"""Reasoning: thinking tokens, thinking budgets and self-consistency, from scratch.

A small GPT plays the shell game (``shell_game.py``). The same model is asked
the same questions with different thinking budgets: it may write the ball's
position 0, 1, 2, 3, 5 or 11 times before it answers. Then several sampled
chains vote on the answer (self-consistency).

Run the demo from the repository root (it trains the models on the first run,
about 8 minutes on 4 CPU cores):

    uv run python -m lessons.m05_llms.l06_reasoning.reasoning
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_reasoning.shell_game import (
    N_SWAPS,
    STRIDES,
    THOUGHTS,
    decode,
    encode_prompt,
    follow,
    random_problem,
)

VOTERS = [1, 3, 5, 9, 15, 25]  # how many sampled chains vote


# region: think
@torch.no_grad()
def think(
    model: nn.Module,
    prompts: torch.Tensor,
    n_tokens: int,
    *,
    temperature: float = 0.0,
    generator: torch.Generator | None = None,
) -> torch.Tensor:
    """Let the model write ``n_tokens`` after each prompt, one forward pass per token.

    Returns only what it wrote, ``(batch, n_tokens)``. The last token is the answer;
    the ones before it are thoughts, and each one is fed back in as input for the next.
    Temperature 0 always takes the most likely token; above 0 it samples.
    """
    tokens = prompts  # (batch, time)
    for _ in range(n_tokens):
        logits = model(tokens)[:, -1]  # (batch, vocab): the prediction for the next token
        if temperature == 0.0:
            next_token = logits.argmax(dim=-1)
        else:
            probs = F.softmax(logits / temperature, dim=-1)
            next_token = torch.multinomial(probs, 1, generator=generator)[:, 0]
        tokens = torch.cat([tokens, next_token[:, None]], dim=1)
    return tokens[:, prompts.shape[1] :]


# endregion


# region: vote
def majority_vote(answers: list[int]) -> int:
    """The most common answer. Ties go to the answer that appeared first."""
    return Counter(answers).most_common(1)[0][0]


def self_consistency(
    model: nn.Module,
    prompt: list[int],
    n_tokens: int,
    n_chains: int,
    generator: torch.Generator,
) -> tuple[int, torch.Tensor]:
    """Sample ``n_chains`` independent chains for one prompt and let their answers vote."""
    prompts = torch.tensor([prompt]).repeat(n_chains, 1)  # the same question, n_chains times
    chains = think(model, prompts, n_tokens, temperature=1.0, generator=generator)
    return majority_vote(chains[:, -1].tolist()), chains


# endregion


def make_problems(n: int, seed: int) -> list[tuple[int, list[tuple[int, int]]]]:
    rng = np.random.default_rng(seed)
    return [random_problem(rng) for _ in range(n)]


def greedy_accuracy(model: nn.Module, problems: list, stride: int) -> float:
    """Share of problems answered correctly with one greedy chain at this stride."""
    prompts = torch.tensor([encode_prompt(start, swaps, stride) for start, swaps in problems])
    truth = torch.tensor([follow(start, swaps)[-1] for start, swaps in problems])
    written = think(model, prompts, THOUGHTS[stride] + 1)
    return (written[:, -1] == truth).float().mean().item()


def sampled_answers(
    model: nn.Module, problems: list, stride: int, n_chains: int, generator: torch.Generator
) -> torch.Tensor:
    """Answers of ``n_chains`` sampled chains per problem. ``(n_problems, n_chains)``."""
    prompts = torch.tensor([encode_prompt(start, swaps, stride) for start, swaps in problems])
    repeated = prompts.repeat_interleave(n_chains, dim=0)
    written = think(model, repeated, THOUGHTS[stride] + 1, temperature=1.0, generator=generator)
    return written[:, -1].view(len(problems), n_chains)


def vote_accuracy(answers: torch.Tensor, truth: torch.Tensor, n_voters: int) -> float:
    """Accuracy when ``n_voters`` chains vote, averaged over disjoint groups of chains."""
    n_groups = answers.shape[1] // n_voters
    correct = 0
    for g in range(n_groups):
        group = answers[:, g * n_voters : (g + 1) * n_voters].tolist()
        correct += sum(majority_vote(row) == t for row, t in zip(group, truth.tolist()))
    return correct / (n_groups * len(truth))


def main() -> None:
    from lessons.m05_llms.l06_reasoning.train import load_or_train

    seed_everything(0)
    start, swaps = 2, [(1, 2), (2, 4), (1, 3), (4, 5)]
    print(f"By hand: ball under cup {start}, swaps {swaps}")
    print(f"  the ball goes {follow(start, swaps)}\n")

    model = load_or_train(3)
    problems = make_problems(1000, seed=1)
    start, swaps = problems[0]
    print("One problem, two budgets (the model writes everything after '='):")
    for stride in (12, 1):
        prompt = encode_prompt(start, swaps, stride)
        written = think(model, torch.tensor([prompt]), THOUGHTS[stride] + 1)[0].tolist()
        print(f"  {decode(prompt)} {decode(written)}")
    print(f"  truth: the ball ends under cup {follow(start, swaps)[-1]}\n")

    print(f"Accuracy on 1,000 new problems ({N_SWAPS} swaps each), one greedy chain:")
    models = {n_layer: load_or_train(n_layer) for n_layer in (3, 2, 1)}
    print("  thinking tokens   3 blocks  2 blocks  1 block")
    for stride in STRIDES:
        row = "  ".join(f"{greedy_accuracy(m, problems, stride):8.1%}" for m in models.values())
        print(f"  {THOUGHTS[stride]:15d}   {row}")

    deep = load_or_train(6)
    row = "  ".join(f"{greedy_accuracy(deep, problems, stride):.1%}" for stride in STRIDES)
    print(f"\nThe same accuracies with 6 blocks: {row}")

    truth = torch.tensor([follow(s, w)[-1] for s, w in problems])
    generator = torch.Generator().manual_seed(0)
    print("\nSelf-consistency, 3 blocks: sampled chains vote (temperature 1)")
    print("  thinking tokens   voters: " + "  ".join(f"{n:5d}" for n in VOTERS))
    for stride in STRIDES:
        answers = sampled_answers(model, problems, stride, max(VOTERS), generator)
        row = "  ".join(f"{vote_accuracy(answers, truth, n):5.1%}" for n in VOTERS)
        print(f"  {THOUGHTS[stride]:15d}           {row}")


if __name__ == "__main__":
    main()
