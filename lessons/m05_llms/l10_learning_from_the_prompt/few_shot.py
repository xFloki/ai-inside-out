"""Teach a model a rule with examples in the prompt, and count how many it needs.

    uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.few_shot

The task: sort words into two groups, animals and tools. The names of the groups change. With
the true names the model may already know the answer. With invented names, "blick" and "wug", the
only place to learn the rule is the prompt. With swapped names the prompt contradicts what the
model learned in training.
"""

from __future__ import annotations

import random

import torch

from lessons.common.seeds import seed_everything

MODEL_ID = "Qwen/Qwen3-0.6B"

ANIMALS = [
    "dog",
    "cat",
    "horse",
    "cow",
    "sheep",
    "lion",
    "tiger",
    "rabbit",
    "eagle",
    "shark",
    "whale",
    "snake",
    "frog",
    "monkey",
    "wolf",
    "bear",
    "duck",
    "goat",
    "mouse",
    "owl",
    "fox",
    "deer",
    "camel",
    "zebra",
    "crab",
    "spider",
    "pig",
    "chicken",
    "elephant",
    "penguin",
]
TOOLS = [
    "hammer",
    "saw",
    "drill",
    "wrench",
    "shovel",
    "rake",
    "axe",
    "knife",
    "scissors",
    "ladder",
    "chisel",
    "pliers",
    "screwdriver",
    "broom",
    "needle",
    "brush",
    "file",
    "clamp",
    "crowbar",
    "spade",
    "tongs",
    "trowel",
    "mallet",
    "spanner",
    "pencil",
    "ruler",
    "tape",
    "rope",
    "bucket",
    "wheelbarrow",
]
# What the prompt calls an animal, and what it calls a tool.
LABELS = {
    "true": ("animal", "tool"),
    "invented": ("blick", "wug"),
    "swapped": ("tool", "animal"),
}
SHOTS = (0, 2, 4, 8, 16, 32)


# region: prompt
def make_prompt(word: str, shots: int, labels: tuple[str, str], rng: random.Random) -> str:
    """Solved examples, half of each group and in random order, then the word to sort."""
    animals = [(w, labels[0]) for w in ANIMALS if w != word]
    tools = [(w, labels[1]) for w in TOOLS if w != word]
    examples = rng.sample(animals, shots // 2) + rng.sample(tools, shots // 2)
    rng.shuffle(examples)
    return "".join(f"{w}: {label}\n" for w, label in examples) + f"{word}:"


# endregion


def load_model():
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(MODEL_ID, dtype=torch.float32).eval()
    return model, tokenizer


# region: choose
@torch.no_grad()
def picks_first(model, tokenizer, prompts: list[str], labels: tuple[str, str]) -> list[bool]:
    """Which of the two labels scores higher as the next token? Nothing in the model changes."""
    first, second = (tokenizer.encode(" " + label)[0] for label in labels)
    batch = tokenizer(prompts, return_tensors="pt", padding=True, padding_side="left")
    logits = model(**batch, logits_to_keep=1).logits[:, -1]  # (batch, vocab)
    return (logits[:, first] > logits[:, second]).tolist()


# endregion


def accuracy(model, tokenizer, name: str, shots: int, *, n: int = 60, batch: int = 20) -> dict:
    """Sort all 60 words, each with its own random examples."""
    rng = random.Random(1)
    words = [w for pair in zip(ANIMALS, TOOLS, strict=True) for w in pair][:n]
    labels = LABELS[name]
    prompts = [make_prompt(w, shots, labels, rng) for w in words]
    picks = []
    for i in range(0, n, batch):
        picks += picks_first(model, tokenizer, prompts[i : i + batch], labels)
    right = [p == (w in ANIMALS) for p, w in zip(picks, words, strict=True)]
    return {"right": sum(right), "of": n, "prompt": prompts[1], "answer": labels[not picks[1]]}


def main() -> None:
    seed_everything(0)
    model, tokenizer = load_model()
    for name in LABELS:
        row = [accuracy(model, tokenizer, name, k)["right"] for k in SHOTS]
        print(f"{name:9s}", dict(zip(SHOTS, row, strict=True)), "of 60")


if __name__ == "__main__":
    main()
