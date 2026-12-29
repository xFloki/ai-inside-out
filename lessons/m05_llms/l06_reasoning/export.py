"""Export the data that the "Reasoning" page shows.

    uv run python -m lessons.m05_llms.l06_reasoning.export

Writes to web/public/data/m05_llms/l06_reasoning/. Running it twice gives identical files.
Needs the trained models; if they are not in ``.cache/`` they are trained first (about
8 minutes on 4 CPU cores).

* ``budget.json``: accuracy of the shell-game models for every thinking budget, for one greedy
  chain (three model depths) and for 1 to 25 sampled chains that vote (the 3-block model).
* ``examples.json``: a few problems with the chains the 3-block model wrote for every budget.
"""

from __future__ import annotations

import torch
from torch import nn

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m05_llms.l06_reasoning.reasoning import (
    VOTERS,
    greedy_accuracy,
    make_problems,
    sampled_answers,
    think,
    vote_accuracy,
)
from lessons.m05_llms.l06_reasoning.shell_game import (
    N_CUPS,
    N_SWAPS,
    STRIDES,
    THOUGHTS,
    encode_prompt,
    follow,
)

LESSON = "m05_llms/l06_reasoning"
SEED = 0
N_PROBLEMS = 1000
N_EXAMPLES = 8
N_SAMPLED_CHAINS = 9  # chains shown per example and budget


def build_budget(models: dict[int, nn.Module], n_problems: int = N_PROBLEMS) -> dict:
    """Accuracy for every thinking budget: greedy for each depth, voting for the deepest."""
    problems = make_problems(n_problems, seed=1)  # never seen in training (seed 0)
    truth = torch.tensor([follow(start, swaps)[-1] for start, swaps in problems])
    main = models[max(models)]
    generator = torch.Generator().manual_seed(SEED)
    budgets = []
    for stride in STRIDES:
        answers = sampled_answers(main, problems, stride, max(VOTERS), generator)
        budgets.append(
            {
                "stride": stride,
                "thinking_tokens": THOUGHTS[stride],
                "greedy": {str(n): greedy_accuracy(m, problems, stride) for n, m in models.items()},
                "votes": [vote_accuracy(answers, truth, n) for n in VOTERS],
            }
        )
    return {
        "n_problems": n_problems,
        "n_swaps": N_SWAPS,
        "n_cups": N_CUPS,
        "chance": 1 / N_CUPS,
        "depths": sorted(models),
        "parameters": {str(n): sum(p.numel() for p in m.parameters()) for n, m in models.items()},
        "voters": VOTERS,
        "budgets": budgets,
    }


@torch.no_grad()
def build_examples(model: nn.Module, n_examples: int = N_EXAMPLES) -> dict:
    """What the model wrote on a few problems, for every budget: one greedy chain and nine sampled."""
    problems = make_problems(n_examples, seed=2)
    generator = torch.Generator().manual_seed(SEED)
    examples = []
    for start, swaps in problems:
        positions = follow(start, swaps)
        chains = {}
        for stride in STRIDES:
            n_tokens = THOUGHTS[stride] + 1
            prompt = torch.tensor([encode_prompt(start, swaps, stride)])
            greedy = think(model, prompt, n_tokens)[0]
            # How sure the model was of each token it wrote.
            logits = model(torch.cat([prompt[0], greedy])[None])[0, prompt.shape[1] - 1 : -1]
            confidence = logits.softmax(-1).gather(1, greedy[:, None])[:, 0]
            sampled = think(
                model,
                prompt.repeat(N_SAMPLED_CHAINS, 1),
                n_tokens,
                temperature=1.0,
                generator=generator,
            )
            chains[str(THOUGHTS[stride])] = {
                "greedy": greedy.tolist(),
                "confidence": confidence,
                "sampled": sampled.tolist(),
            }
        examples.append({"start": start, "swaps": swaps, "positions": positions, "chains": chains})
    return {"strides": {str(THOUGHTS[s]): s for s in STRIDES}, "examples": examples}


def main() -> None:
    from lessons.m05_llms.l06_reasoning.train import DEPTHS, load_or_train

    seed_everything(SEED)
    models = {n_layer: load_or_train(n_layer) for n_layer in DEPTHS}
    write_json(LESSON, "budget", build_budget(models), seed=SEED, digits=4)
    write_json(LESSON, "examples", build_examples(models[max(models)]), seed=SEED, digits=3)
    print(f"Exported data for {LESSON}")


if __name__ == "__main__":
    main()
