"""Tests for m05_llms/l06_reasoning. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import numpy as np
import torch
from torch import nn

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_reasoning import export
from lessons.m05_llms.l06_reasoning.model import TinyGPT
from lessons.m05_llms.l06_reasoning.reasoning import (
    VOTERS,
    majority_vote,
    self_consistency,
    think,
    vote_accuracy,
)
from lessons.m05_llms.l06_reasoning.shell_game import (
    BLOCK_SIZE,
    N_SWAPS,
    PAD,
    PROMPT_LENGTH,
    STRIDES,
    THOUGHTS,
    VOCAB_SIZE,
    encode_prompt,
    follow,
    move,
    random_problem,
    target_tokens,
    training_batch,
)
from lessons.m05_llms.l06_reasoning.train import loss_on_batch, new_model


def test_follow_the_ball_by_hand():
    # The example worked on the page: ball under cup 2, four swaps.
    assert move(2, (1, 2)) == 1
    assert move(1, (2, 4)) == 1  # the ball's cup is not touched
    assert follow(2, [(1, 2), (2, 4), (1, 3), (4, 5)]) == [1, 1, 3, 3]


def test_every_budget_ends_on_the_same_answer():
    rng = np.random.default_rng(0)
    start, swaps = random_problem(rng)
    answer = follow(start, swaps)[-1]
    for stride in STRIDES:
        written = target_tokens(start, swaps, stride)
        assert len(written) == THOUGHTS[stride] + 1  # the thoughts, then the answer
        assert written[-1] == answer
    assert target_tokens(start, swaps, 1) == follow(start, swaps)
    assert sum(THOUGHTS.values()) == 0 + 1 + 2 + 3 + 5 + 11


def test_prompt_and_batch_layout():
    rng = np.random.default_rng(0)
    start, swaps = random_problem(rng)
    assert len(encode_prompt(start, swaps, 1)) == PROMPT_LENGTH == 4 + N_SWAPS
    batch = training_batch(rng, 32)
    assert batch.shape == (32, BLOCK_SIZE)
    assert batch.max() < VOCAB_SIZE
    assert (batch[:, :PROMPT_LENGTH] != PAD).all()  # the question is never padded


def test_majority_vote():
    assert majority_vote([3, 1, 3, 2, 3]) == 3
    assert majority_vote([4, 2, 2, 4]) == 4  # a tie goes to the answer seen first
    answers = torch.tensor([[1, 1, 2], [3, 4, 5], [2, 2, 2]])
    truth = torch.tensor([1, 4, 2])
    assert vote_accuracy(answers, truth, 3) == 2 / 3  # the middle row votes 3 (seen first)
    assert vote_accuracy(answers, truth, 1) == (2 + 1 + 3) / 9


class AlwaysNext(nn.Module):
    """A stand-in model: the next token is always the last token plus one."""

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        return nn.functional.one_hot((tokens + 1) % VOCAB_SIZE, VOCAB_SIZE).float() * 50


def test_think_feeds_each_token_back_in():
    written = think(AlwaysNext(), torch.tensor([[0, 5], [0, 9]]), n_tokens=3)
    assert written.tolist() == [[6, 7, 8], [10, 11, 12]]
    answer, chains = self_consistency(
        AlwaysNext(), [0, 5], n_tokens=3, n_chains=4, generator=torch.Generator().manual_seed(0)
    )
    assert chains.shape == (4, 3)
    assert answer == 8  # a model this sure of itself gives the same chain every time


def test_sampling_is_reproducible():
    seed_everything(0)
    model = TinyGPT(VOCAB_SIZE, BLOCK_SIZE, d_model=16, n_layer=1, n_head=2).eval()
    prompt = torch.tensor([encode_prompt(2, [(1, 2)] * N_SWAPS, 1)]).repeat(4, 1)
    first = think(model, prompt, 12, temperature=1.0, generator=torch.Generator().manual_seed(7))
    again = think(model, prompt, 12, temperature=1.0, generator=torch.Generator().manual_seed(7))
    assert torch.equal(first, again)
    assert first.shape == (4, 12)


def test_loss_goes_down():
    rng = seed_everything(0)
    model = new_model(1)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    losses = []
    for _ in range(40):
        loss = loss_on_batch(model, torch.from_numpy(training_batch(rng, 64)))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())
    assert losses[-1] < 0.6 * losses[0]


def test_export_structure_and_reproducibility(tmp_data_dir):
    # Untrained toy models: this checks the shape of the files, not the numbers.
    def write() -> bytes:
        seed_everything(0)
        models = {
            n: TinyGPT(VOCAB_SIZE, BLOCK_SIZE, d_model=16, n_layer=n, n_head=2).eval()
            for n in (1, 2)
        }
        export.write_json(export.LESSON, "budget", export.build_budget(models, 20), seed=0)
        export.write_json(export.LESSON, "examples", export.build_examples(models[2], 2), seed=0)
        folder = tmp_data_dir / export.LESSON
        return (folder / "budget.json").read_bytes() + (folder / "examples.json").read_bytes()

    assert write() == write()
    budget = read_json(export.LESSON, "budget")
    assert [b["thinking_tokens"] for b in budget["budgets"]] == [0, 1, 2, 3, 5, 11]
    assert all(len(b["votes"]) == len(VOTERS) for b in budget["budgets"])
    chains = read_json(export.LESSON, "examples")["examples"][0]["chains"]
    assert len(chains["11"]["greedy"]) == 12
    assert len(chains["0"]["sampled"]) == export.N_SAMPLED_CHAINS


def test_committed_export_shows_what_the_page_claims(monkeypatch):
    monkeypatch.delenv("AIO_DATA_DIR", raising=False)
    budget = read_json(export.LESSON, "budget")
    greedy = [b["greedy"]["3"] for b in budget["budgets"]]  # the 3-block model
    assert greedy[0] < 0.35  # no thinking: close to the 20% of a blind guess
    assert greedy[-1] > 0.99  # eleven thinking tokens: solved
    assert all(np.diff(greedy) > -0.02)  # more thinking never hurts this model
    # A shallower model needs more thinking tokens to reach the same accuracy.
    shallow = [b["greedy"]["1"] for b in budget["budgets"]]
    assert sum(shallow) < sum(greedy)
    # Voting helps where a single sampled chain is often, but not always, right.
    middle = budget["budgets"][2]["votes"]
    assert middle[-1] > middle[0]
