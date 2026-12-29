"""Step 2: a byte-pair encoding tokenizer, trained on the training stories.

    uv run python -m lessons.m13_capstones.c03_train_your_own_llm.tokenizer

Training starts from single characters and keeps joining the most frequent neighbors until the
vocabulary has the size we asked for. Lesson m03_text_to_numbers/l01_tokenization builds the
idea step by step; this version adds what a 20 MB corpus needs: it counts each distinct word
once, and after a merge it only revisits the words that changed.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterable
from itertools import pairwise
from pathlib import Path

END_OF_STORY = "<|endoftext|>"
VOCAB_SIZE = 1024
# A word with its leading space, a number, a run of punctuation, or leftover white space.
WORD = re.compile(r" ?[A-Za-z]+| ?[0-9]+| ?[^\sA-Za-z0-9]+|\s+")

Pair = tuple[str, str]


def merge_word(symbols: list[str], pair: Pair) -> list[str]:
    """Join every occurrence of ``pair`` in one word."""
    merged, i = [], 0
    while i < len(symbols):
        if i + 1 < len(symbols) and (symbols[i], symbols[i + 1]) == pair:
            merged.append(symbols[i] + symbols[i + 1])
            i += 2
        else:
            merged.append(symbols[i])
            i += 1
    return merged


# region: train
def train_bpe(texts: Iterable[str], vocab_size: int) -> tuple[list[str], list[Pair]]:
    """Return the starting characters and the merges, in the order they were learned."""
    word_counts = Counter(word for text in texts for word in WORD.findall(text))
    alphabet = sorted({ch for word in word_counts for ch in word})
    words = [(list(word), count) for word, count in word_counts.items()]

    pair_counts: Counter[Pair] = Counter()
    words_with: defaultdict[Pair, set[int]] = defaultdict(set)
    for index, (symbols, count) in enumerate(words):
        for pair in pairwise(symbols):
            pair_counts[pair] += count
            words_with[pair].add(index)

    merges: list[Pair] = []
    while 1 + len(alphabet) + len(merges) < vocab_size:  # the 1 is END_OF_STORY
        best = max(pair_counts, key=lambda pair: (pair_counts[pair], pair))
        merges.append(best)
        for index in words_with.pop(best):
            symbols, count = words[index]
            for pair in pairwise(symbols):
                pair_counts[pair] -= count
            symbols = merge_word(symbols, best)
            words[index] = (symbols, count)
            for pair in pairwise(symbols):
                pair_counts[pair] += count
                words_with[pair].add(index)
        del pair_counts[best]
    return alphabet, merges


# endregion


class Tokenizer:
    """Token 0 ends a story, then come the characters, then one token per merge."""

    def __init__(self, alphabet: list[str], merges: list[Pair]) -> None:
        self.alphabet = alphabet
        self.merges = [tuple(pair) for pair in merges]
        self.vocab = [END_OF_STORY, *alphabet, *(a + b for a, b in self.merges)]
        self.rank = {pair: i for i, pair in enumerate(self.merges)}
        # Two different merges can spell the same token; the first one owns the text.
        self.token_id: dict[str, int] = {}
        for i, token in enumerate(self.vocab):
            self.token_id.setdefault(token, i)
        self._cache: dict[str, list[int]] = {}

    # region: encode
    def encode_word(self, word: str) -> list[int]:
        """Apply the learned merges to one word, earliest first."""
        if word not in self._cache:
            symbols = list(word)
            while len(symbols) > 1:
                pairs = pairwise(symbols)
                best = min(pairs, key=lambda pair: self.rank.get(pair, len(self.rank)))
                if best not in self.rank:
                    break
                symbols = merge_word(symbols, best)
            # A character the training text never had has no token: leave it out.
            known = [symbol for symbol in symbols if symbol in self.token_id]
            self._cache[word] = [self.token_id[symbol] for symbol in known]
        return self._cache[word]

    def encode(self, text: str) -> list[int]:
        return [i for word in WORD.findall(text) for i in self.encode_word(word)]

    def decode(self, ids: Iterable[int]) -> str:
        return "".join(self.vocab[i] for i in ids)

    # endregion

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({"alphabet": self.alphabet, "merges": self.merges}), "utf-8")

    @classmethod
    def load(cls, path: Path) -> Tokenizer:
        saved = json.loads(path.read_text(encoding="utf-8"))
        return cls(saved["alphabet"], [tuple(pair) for pair in saved["merges"]])


def main() -> None:
    from lessons.m13_capstones.c03_train_your_own_llm.data import load_corpus

    corpus = load_corpus()
    tokenizer = Tokenizer(*train_bpe(corpus.train, VOCAB_SIZE))
    print(f"{len(tokenizer.alphabet)} characters and {len(tokenizer.merges)} merges")
    print("first merges:", [a + b for a, b in tokenizer.merges[:12]])
    print("last merges: ", [a + b for a, b in tokenizer.merges[-8:]])
    text = "Once upon a time, a hippopotamus wanted to dance."
    ids = tokenizer.encode(text)
    print(f"{len(text)} characters become {len(ids)} tokens:")
    print([tokenizer.vocab[i] for i in ids])


if __name__ == "__main__":
    main()
