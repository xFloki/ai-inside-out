"""Step 5: is it any good? Four checks that a falling loss does not give you.

    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.evaluate

1. **Perplexity** on held-out stories, against two baselines that only count.
2. **Which ending is right?** Pairs of sentences that differ in one place. The model should find
   the sensible one more likely. The pairs are hand-written for this lesson, in ``PAIRS``.
3. **Is it copying?** The longest run of words each written story shares with the training text.
4. **Does it loop?** How often the model repeats itself at different temperatures.
"""

from __future__ import annotations

import math
import re
from itertools import combinations

import numpy as np
import torch
import torch.nn.functional as F

from lessons.common.seeds import make_rng, seed_everything
from lessons.m13_capstones.c03_train_your_own_llm.data import load_corpus
from lessons.m13_capstones.c03_train_your_own_llm.model import GPT, load_checkpoint
from lessons.m13_capstones.c03_train_your_own_llm.tokenizer import Tokenizer
from lessons.m13_capstones.c03_train_your_own_llm.train import MAX_STEPS, pack, run_dir

SEED = 0

# (skill, beginning, sensible ending, wrong ending). Two rules keep the test fair:
# 1. Both endings have the same number of tokens. Every extra token costs probability, so a longer
#    wrong ending would hand out the point for free.
# 2. In the last two skills every story comes twice, with the roles swapped. A model that only
#    prefers a word, whatever the story says, gets exactly one of the two.
PAIRS = [
    ("grammar", "The two dogs", " were happy", " was happy"),
    ("grammar", "The little cat", " was sad", " were sad"),
    ("grammar", "Yesterday, the dog", " was tired", " is tired"),
    ("grammar", "She wanted to", " play", " played"),
    ("grammar", "They have many", " friends", " friend"),
    ("grammar", "He was very happy and", " he smiled", " him smiled"),
    ("grammar", "Lily and Ben", " are friends", " is friends"),
    ("grammar", "The birds can", " see", " saw"),
    ("everyday facts", "It was raining, so Lily stayed", " inside", " outside"),
    ("everyday facts", "Tom was hungry, so he ate", " the cake", " the house"),
    ("everyday facts", "The sun was hot, so the ice cream started to", " melt", " sing"),
    ("everyday facts", "It was night, and the little girl went to", " bed", " work"),
    ("everyday facts", "The fish swam in the", " water", " tree"),
    ("everyday facts", "The dog wagged his", " tail", " hat"),
    ("everyday facts", "She fell down and hurt her", " knee", " moon"),
    ("everyday facts", "The bird built a nest in the", " tree", " water"),
    ("who is who", 'Tom gave Lily a flower. Lily said, "Thank you,', " Tom", " Lily"),
    ("who is who", 'Lily gave Tom a flower. Tom said, "Thank you,', " Lily", " Tom"),
    (
        "who is who",
        "Ben lost his ball. Mia found it and gave it to Ben. Ben hugged",
        " Mia",
        " Ben",
    ),
    (
        "who is who",
        "Mia lost her ball. Ben found it and gave it to Mia. Mia hugged",
        " Ben",
        " Mia",
    ),
    (
        "who is who",
        "Tim and Sue were in the park. Tim pushed Sue. Sue fell. Mom was angry with",
        " Tim",
        " Sue",
    ),
    (
        "who is who",
        "Tim and Sue were in the park. Sue pushed Tim. Tim fell. Mom was angry with",
        " Sue",
        " Tim",
    ),
    (
        "who is who",
        "Sara has a red ball. Jack has a blue ball. Sara threw her",
        " red ball",
        " blue ball",
    ),
    (
        "who is who",
        "Sara has a blue ball. Jack has a red ball. Sara threw her",
        " blue ball",
        " red ball",
    ),
    (
        "one step of thinking",
        "The red box is empty. The blue box has a toy in it. Lily wants the toy, so she opens the",
        " blue",
        " red",
    ),
    (
        "one step of thinking",
        "The blue box is empty. The red box has a toy in it. Lily wants the toy, so she opens the",
        " red",
        " blue",
    ),
    (
        "one step of thinking",
        "Lily is taller than Ben. Ben is taller than Sue. The tallest one is",
        " Lily",
        " Sue",
    ),
    (
        "one step of thinking",
        "Sue is taller than Ben. Ben is taller than Lily. The tallest one is",
        " Sue",
        " Lily",
    ),
    (
        "one step of thinking",
        "The door was open. Anna closed it. Then Ben opened it again. Now the door is",
        " open",
        " closed",
    ),
    (
        "one step of thinking",
        "The door was closed. Anna opened it. Then Ben closed it again. Now the door is",
        " closed",
        " open",
    ),
    (
        "one step of thinking",
        "Tom is at school. Ben is at home. Mom is at home too. Mom is talking to",
        " Ben",
        " Tom",
    ),
    (
        "one step of thinking",
        "Ben is at school. Tom is at home. Mom is at home too. Mom is talking to",
        " Tom",
        " Ben",
    ),
]

# Stories about two people, A and B, always ending on A. Eight pairs per skill are
# too few to tell 4 right from 5, so these run over many names.
NAMES = ("Lily", "Tom", "Ben", "Mia", "Tim", "Sue", "Sara", "Jack", "Max")
SWAPS = {
    "thank": '{a} gave {b} a flower. {b} said, "Thank you,',
    "hug": "{b} lost a ball. {a} found it and gave it to {b}. {b} hugged",
    "angry": "{a} and {b} were in the park. {a} pushed {b}. {b} fell. Mom was angry with",
}

STORY_STARTS = (
    "Once upon a time, there was a little",
    "One day, a boy named Tim",
    "Lily and her mom went to the",
    "The big dog was",
    "In the forest, there lived a",
)


# region: perplexity
@torch.no_grad()
def story_loss(model: GPT, ids: np.ndarray) -> float:
    """Mean loss over consecutive windows of held-out text. Every token is predicted once."""
    block = model.config.block_size
    total, count = 0.0, 0
    for start in range(0, len(ids) - 1, block * 16):
        chunk = torch.from_numpy(ids[start : start + block * 16 + 1])
        rows = (len(chunk) - 1) // block
        if rows == 0:
            break
        x = chunk[: rows * block].view(rows, block)
        y = chunk[1 : rows * block + 1].view(rows, block)
        total += F.cross_entropy(model(x).flatten(0, 1), y.flatten(), reduction="sum").item()
        count += y.numel()
    return total / count


# endregion


def counting_models(train_ids: np.ndarray, vocab: int) -> tuple[np.ndarray, np.ndarray]:
    """Two models that only count: how common a token is, and what usually follows what."""
    counts = np.bincount(train_ids, minlength=vocab) + 1.0
    unigram = counts / counts.sum()
    pairs = np.zeros((vocab, vocab))
    np.add.at(pairs, (train_ids[:-1], train_ids[1:]), 1)
    # Mix in a little of the first model, so a pair never seen does not get probability zero.
    bigram = (pairs + 5 * unigram) / (pairs.sum(axis=1, keepdims=True) + 5)
    return unigram, bigram


def bigram_pairs(bigram: np.ndarray, tokenizer: Tokenizer) -> dict[str, int]:
    """The test of paired endings, taken by the counting model: right answers per skill."""

    def score(beginning: str, ending: str) -> float:
        start = tokenizer.encode(beginning)[-1:]
        ids = start + tokenizer.encode(ending)
        return float(np.log(bigram[ids[:-1], ids[1:]]).sum())

    right: dict[str, int] = {}
    for skill, beginning, good, bad in PAIRS:
        right[skill] = right.get(skill, 0) + int(score(beginning, good) > score(beginning, bad))
    return right


# region: pairs
@torch.no_grad()
def log_probability(model: GPT, tokenizer: Tokenizer, beginning: str, ending: str) -> float:
    """How likely the model finds ``ending`` after ``beginning``, as a sum of logs."""
    context = [0, *tokenizer.encode(beginning)]
    ids = context + tokenizer.encode(ending)
    logp = F.log_softmax(model(torch.tensor([ids[:-1]]))[0], dim=-1)
    return sum(logp[i - 1, ids[i]].item() for i in range(len(context), len(ids)))


def judge_pairs(model: GPT, tokenizer: Tokenizer) -> list[dict]:
    results = []
    for skill, beginning, right, wrong in PAIRS:
        margin = log_probability(model, tokenizer, beginning, right) - log_probability(
            model, tokenizer, beginning, wrong
        )
        results.append(
            {
                "skill": skill,
                "beginning": beginning,
                "right": right,
                "wrong": wrong,
                "margin": margin,
                "correct": margin > 0,
            }
        )
    return results


# endregion


def facts_from_the_last_words(model: GPT, tokenizer: Tokenizer, n: int) -> int:
    """Everyday facts it still gets right when it sees only the last ``n`` words of the story."""
    right = 0
    for skill, beginning, good, bad in PAIRS:
        if skill == "everyday facts":
            seen = " " + " ".join(beginning.split()[-n:])
            right += log_probability(model, tokenizer, seen, good) > log_probability(
                model, tokenizer, seen, bad
            )
    return right


def swap_names(model: GPT, tokenizer: Tokenizer) -> dict[str, dict[str, int]]:
    """Every pair of names, both ways round: right answers, and pairs with both ways right."""
    table = {}
    for name, story in SWAPS.items():
        both, right = 0, 0
        for x, y in combinations(NAMES, 2):
            hits = 0
            for a, b in ((x, y), (y, x)):
                beginning = story.format(a=a, b=b)
                good, bad = (log_probability(model, tokenizer, beginning, f" {n}") for n in (a, b))
                hits += good > bad
            right += hits
            both += hits == 2
        pairs = len(NAMES) * (len(NAMES) - 1) // 2
        table[name] = {"right": right, "of": 2 * pairs, "both": both, "pairs": pairs}
    return table


def skills_by_step(steps: list[int], tokenizer: Tokenizer) -> list[dict]:
    """How many pairs of each skill the model gets right at every checkpoint of the run."""
    table = []
    for step in steps:
        pairs = judge_pairs(load_checkpoint(run_dir() / f"step_{step:05d}.pt"), tokenizer)
        right: dict[str, int] = {}
        for pair in pairs:
            right[pair["skill"]] = right.get(pair["skill"], 0) + pair["correct"]
        table.append({"step": step, "right": right})
    return table


@torch.no_grad()
def write_stories(
    model: GPT, tokenizer: Tokenizer, starts: list[str], temperature: float, seed: int
) -> list[str]:
    """One story per start, sampled from the full distribution at ``temperature``."""
    generator = torch.Generator().manual_seed(seed)
    stories = []
    for start in starts:
        ids = [0, *tokenizer.encode(start)]
        while len(ids) < model.config.block_size:
            logits = model(torch.tensor([ids]))[0, -1]
            if temperature == 0:
                token = int(logits.argmax())
            else:
                probs = F.softmax(logits / temperature, dim=-1)
                token = int(torch.multinomial(probs, 1, generator=generator))
            if token == 0:
                break
            ids.append(token)
        stories.append(tokenizer.decode(ids[1:]))
    return stories


def words_of(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


# region: copying
class CopyDetector:
    """Finds the longest run of words that a text shares with the training stories."""

    def __init__(self, stories: list[str], seed_length: int = 4) -> None:
        self.n = seed_length
        self.words = [words_of(story) for story in stories]
        self.places: dict[tuple[str, ...], list[tuple[int, int]]] = {}
        for s, words in enumerate(self.words):
            for i in range(len(words) - seed_length + 1):
                self.places.setdefault(tuple(words[i : i + seed_length]), []).append((s, i))

    def longest_run(self, text: str) -> list[str]:
        words, best = words_of(text), []
        for i in range(len(words) - self.n + 1):
            for s, j in self.places.get(tuple(words[i : i + self.n]), []):
                source, length = self.words[s], self.n
                while (
                    i + length < len(words)
                    and j + length < len(source)
                    and words[i + length] == source[j + length]
                ):
                    length += 1
                if length > len(best):
                    best = words[i : i + length]
        return best


# endregion


def repeated_share(text: str, n: int = 4) -> float:
    """Share of the text's 4-word runs that had already appeared in it."""
    words = words_of(text)
    runs = [tuple(words[i : i + n]) for i in range(len(words) - n + 1)]
    return 1 - len(set(runs)) / len(runs) if runs else 0.0


def evaluate(steps: int = MAX_STEPS, n_stories: int = 25) -> dict:
    seed_everything(SEED)
    folder = run_dir(steps)
    model = load_checkpoint(folder / f"step_{steps:05d}.pt")
    tokenizer = Tokenizer.load(folder / "tokenizer.json")
    corpus = load_corpus()
    train_ids, val_ids = pack(corpus.train, tokenizer), pack(corpus.val, tokenizer)
    vocab = len(tokenizer.vocab)

    unigram, bigram = counting_models(train_ids, vocab)
    losses = {
        "uniform": math.log(vocab),
        "unigram": float(-np.log(unigram[val_ids[1:]]).mean()),
        "bigram": float(-np.log(bigram[val_ids[:-1], val_ids[1:]]).mean()),
    }
    losses["gpt"] = story_loss(model, val_ids)
    # The same number of tokens from the training side: a gap would mean memorization.
    losses["gpt_on_training"] = story_loss(model, train_ids[: len(val_ids)])

    detector = CopyDetector(corpus.train)
    starts = [STORY_STARTS[i % len(STORY_STARTS)] for i in range(n_stories)]
    temperatures = []
    for temperature in (0.0, 0.5, 0.8, 1.0, 1.3):
        group = STORY_STARTS if temperature == 0 else starts  # greedy writing never changes
        stories = write_stories(model, tokenizer, list(group), temperature, SEED)
        runs = [detector.longest_run(story) for story in stories]
        temperatures.append(
            {
                "temperature": temperature,
                "stories": len(stories),
                "repeated": float(np.mean([repeated_share(story) for story in stories])),
                "longest_copy": float(np.median([len(run) for run in runs])),
                "known_words": known_words(stories, corpus.train),
                "sample": stories[0],
            }
        )
    # The yardstick for copying: how much do real, unseen stories share with the training text?
    held_out = [corpus.val[i][:650] for i in make_rng(SEED).choice(len(corpus.val), n_stories)]
    human = [len(detector.longest_run(story)) for story in held_out]
    return {
        "losses": losses,
        "pairs": judge_pairs(model, tokenizer),
        "bigram_right": bigram_pairs(bigram, tokenizer),
        "facts_from_last_words": {
            str(n): facts_from_the_last_words(model, tokenizer, n) for n in (3, 2, 1)
        },
        "swapped_names": swap_names(model, tokenizer),
        "temperatures": temperatures,
        "held_out": {
            "longest_copy": float(np.median(human)),
            "repeated": float(np.mean([repeated_share(story) for story in held_out])),
        },
    }


def known_words(stories: list[str], training: list[str]) -> float:
    """Share of the written words that exist somewhere in the training stories."""
    vocabulary = {word for story in training for word in words_of(story)}
    written = [word for story in stories for word in words_of(story)]
    return sum(word in vocabulary for word in written) / len(written)


def main() -> None:
    result = evaluate()
    print("model              loss   perplexity")
    for name, loss in result["losses"].items():
        print(f"{name:16s} {loss:6.3f}   {math.exp(loss):7.1f}")
    print("\nwhich ending is right?")
    for skill in dict.fromkeys(pair["skill"] for pair in result["pairs"]):
        group = [pair["correct"] for pair in result["pairs"] if pair["skill"] == skill]
        counted = result["bigram_right"][skill]
        print(f"  {skill:22s} {sum(group)} of {len(group)}   (counting model: {counted})")
    print("  facts with only the last 3, 2, 1 words:", *result["facts_from_last_words"].values())
    for name, row in result["swapped_names"].items():
        print(f"  names swapped, {name}: {row['right']} of {row['of']}, both ways {row['both']}")
    print("\ntemperature  repeated  longest copy  known words")
    for row in result["temperatures"]:
        print(
            f"{row['temperature']:11.1f}  {row['repeated']:8.1%}  {row['longest_copy']:6.0f} words"
            f"  {row['known_words']:10.1%}"
        )
    held_out = result["held_out"]
    print(f"   held out  {held_out['repeated']:8.1%}  {held_out['longest_copy']:6.0f} words")
    print("\n" + result["temperatures"][2]["sample"])


if __name__ == "__main__":
    main()
