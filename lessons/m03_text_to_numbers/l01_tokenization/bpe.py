"""Byte-pair encoding (BPE) from scratch: train a tokenizer, encode text, decode ids.

This is the byte-level BPE that GPT-2 introduced and that most language models still
use in some form. The whole algorithm is three ideas:

1. Start from the 256 possible bytes, so any text at all can be encoded.
2. Training: find the most frequent pair of neighboring tokens and glue it into one
   new token. Repeat. The ordered list of glued pairs (the *merges*) is the tokenizer.
3. Encoding: replay the merges, in the order they were learned, on the new text.

Token ids: a single byte has its own value as id (0 to 255), and the token created by
merge number ``i`` gets id ``256 + i``.

Run it:

    uv run python -m lessons.m03_text_to_numbers.l01_tokenization.bpe
"""

from __future__ import annotations

from collections import Counter
from itertools import pairwise

import regex

Pair = tuple[bytes, bytes]

# region: pretokenize
# GPT-2 first cuts text into word-like chunks, and merges never cross a chunk border.
# A chunk is a contraction ('s, 'll), a run of letters, a run of digits or a run of
# other symbols, each with its leading space attached: "Hello world" -> "Hello", " world".
CHUNK_PATTERN = regex.compile(
    r"""'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+"""
)


def pretokenize(text: str) -> list[str]:
    """Cut ``text`` into chunks. Joining the chunks gives the text back exactly."""
    return CHUNK_PATTERN.findall(text)


def to_bytes(chunk: str) -> list[bytes]:
    """A chunk as a list of single-byte tokens: "hé" -> [b"h", b"\\xc3", b"\\xa9"]."""
    return [bytes([b]) for b in chunk.encode("utf-8")]


# endregion


# region: train
def count_pairs(words: dict[str, list[bytes]], counts: dict[str, int]) -> Counter[Pair]:
    """How often each pair of neighboring tokens occurs in the corpus."""
    pairs: Counter[Pair] = Counter()
    for word, tokens in words.items():
        for pair in pairwise(tokens):  # every two neighbors
            pairs[pair] += counts[word]
    return pairs


def merge_pair(tokens: list[bytes], pair: Pair) -> list[bytes]:
    """Replace every occurrence of ``pair`` in ``tokens`` with the glued token."""
    merged = []
    i = 0
    while i < len(tokens):
        if i + 1 < len(tokens) and (tokens[i], tokens[i + 1]) == pair:
            merged.append(tokens[i] + tokens[i + 1])
            i += 2
        else:
            merged.append(tokens[i])
            i += 1
    return merged


def train_bpe(text: str, num_merges: int) -> list[Pair]:
    """Learn ``num_merges`` merges from ``text``. Returns them in the order learned."""
    counts = Counter(pretokenize(text))  # each distinct chunk and how often it occurs
    words = {word: to_bytes(word) for word in counts}  # each chunk as byte tokens
    merges: list[Pair] = []
    for _ in range(num_merges):
        pairs = count_pairs(words, counts)
        if not pairs:
            break  # every chunk is already a single token
        best = max(pairs, key=pairs.get)  # most frequent pair; ties go to the first seen
        merges.append(best)
        words = {word: merge_pair(tokens, best) for word, tokens in words.items()}
    return merges


# endregion


# region: tokenizer
class BPETokenizer:
    """Encode text to token ids and back, given a list of merges."""

    def __init__(self, merges: list[Pair]):
        self.merges = merges
        self.rank = {pair: i for i, pair in enumerate(merges)}  # earlier merge = lower rank
        self.vocab = [bytes([b]) for b in range(256)] + [a + b for a, b in merges]
        self.token_to_id = {token: i for i, token in enumerate(self.vocab)}

    def encode_chunk(self, chunk: str) -> list[bytes]:
        """Replay the merges on one chunk, always applying the earliest-learned one first."""
        tokens = to_bytes(chunk)
        while len(tokens) > 1:
            pair = min(pairwise(tokens), key=lambda p: self.rank.get(p, float("inf")))
            if pair not in self.rank:
                break  # no learned merge applies any more
            tokens = merge_pair(tokens, pair)
        return tokens

    def tokenize(self, text: str) -> list[bytes]:
        """Text -> tokens, as bytes."""
        return [token for chunk in pretokenize(text) for token in self.encode_chunk(chunk)]

    def encode(self, text: str) -> list[int]:
        """Text -> token ids."""
        return [self.token_to_id[token] for token in self.tokenize(text)]

    def decode(self, ids: list[int]) -> str:
        """Token ids -> text. One token can hold part of a character, so join bytes first."""
        return b"".join(self.vocab[i] for i in ids).decode("utf-8", errors="replace")


# endregion


def show(token: bytes) -> str:
    """A token as readable text: spaces become ·, unprintable bytes become \\x.. escapes."""
    text = token.decode("utf-8", errors="backslashreplace")
    return text.replace(" ", "·").replace("\n", "↵").replace("\t", "⇥")


def main() -> None:
    corpus = "low low low low low lower lower newest newest newest newest newest newest widest widest widest"
    merges = train_bpe(corpus, num_merges=8)
    print("Merges learned, in order:")
    for i, (a, b) in enumerate(merges):
        print(f"  {256 + i}: {show(a)!r} + {show(b)!r} -> {show(a + b)!r}")

    tokenizer = BPETokenizer(merges)
    for text in ["lowest", " newer", "slow 😀"]:
        ids = tokenizer.encode(text)
        pieces = [show(tokenizer.vocab[i]) for i in ids]
        print(f"{text!r:12} -> {ids}  {pieces}")
        assert tokenizer.decode(ids) == text


if __name__ == "__main__":
    main()
