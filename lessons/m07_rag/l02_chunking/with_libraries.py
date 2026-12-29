"""Chunking the way libraries do it: count tokens with the embedding model's own tokenizer.

The from-scratch chunkers count words. A model counts tokens, and it stops reading at its
limit: all-MiniLM-L6-v2 reads 256 tokens (254 of your text plus two special tokens) and
ignores the rest without a warning. So measure length with the tokenizer of the model you will
embed with. Library splitters can do that, but only if you hand them that tokenizer (their
defaults count characters or another model's tokens). ``by_tokens`` does it in a dozen lines:
the tokenizer reports the character offsets of every token, so windows of tokens map
straight back to slices of the original text.

    uv run python -m lessons.m07_rag.l02_chunking.with_libraries
    uv run python -m lessons.m07_rag.l02_chunking.with_libraries --evaluate

Downloads the tokenizer of all-MiniLM-L6-v2 on first use (under 1 MB). ``--evaluate`` also
scores token windows by retrieval, which needs the model itself (90 MB).
"""

from __future__ import annotations

import sys

from tokenizers import Tokenizer

from lessons.m07_rag.l02_chunking.chunkers import Chunk, make_chunk, n_words
from lessons.m07_rag.l02_chunking.corpus import load_documents
from lessons.m07_rag.l02_chunking.embedder import MAX_TOKENS, MODEL_NAME


def load_tokenizer(name: str = MODEL_NAME) -> Tokenizer:
    """The model's tokenizer, with truncation switched off so we can count past the limit."""
    tokenizer = Tokenizer.from_pretrained(name)
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return tokenizer


# region: by_tokens
def token_spans(text: str, tokenizer: Tokenizer) -> list[tuple[int, int]]:
    """Character offsets of every token of ``text`` (special tokens left out)."""
    return tokenizer.encode(text, add_special_tokens=False).offsets


def by_tokens(text: str, tokenizer: Tokenizer, size: int = 128, overlap: int = 0) -> list[Chunk]:
    """Windows of ``size`` tokens, each starting ``size - overlap`` tokens after the last."""
    tokens = token_spans(text, tokenizer)
    chunks = []
    for first in range(0, len(tokens), size - overlap):
        window = tokens[first : first + size]
        chunks.append(make_chunk(text, window[0][0], window[-1][1]))
        if first + size >= len(tokens):
            break
    return chunks


# endregion


def count_tokens(text: str, tokenizer: Tokenizer) -> int:
    return len(token_spans(text, tokenizer))


def visible_chars(text: str, tokenizer: Tokenizer, limit: int = MAX_TOKENS) -> int:
    """How many characters of ``text`` a model that reads ``limit`` tokens gets to see."""
    tokens = token_spans(text, tokenizer)
    room = limit - 2  # [CLS] and [SEP] take two places
    return len(text) if len(tokens) <= room else tokens[room - 1][1]


def evaluate_by_tokens(tokenizer: Tokenizer, sizes: tuple[int, ...] = (32, 64, 128)) -> None:
    """Score windows of tokens the way the lesson scores every other chunker.

    This is the solution of the exercise on the lesson page.
    """
    from lessons.m07_rag.l02_chunking import evaluate  # imports the embedder, so only on demand
    from lessons.m07_rag.l02_chunking.chunkers import CHUNKERS
    from lessons.m07_rag.l02_chunking.corpus import load_questions

    CHUNKERS["tokens"] = lambda text, size, overlap: by_tokens(text, tokenizer, size, overlap)
    documents, questions = load_documents(), load_questions()
    print("tokens chunks words   cut   R@1   R@3   MRR")
    for size in sizes:
        r = evaluate.evaluate(documents, questions, "tokens", size, 0)
        print(
            f"{size:>6} {r['n_chunks']:>6} {r['mean_words']:>5.0f} {r['cut']:>5.2f} "
            f"{r['recall_at_1']:>5.2f} {r['recall_at_3']:>5.2f} {r['mrr']:>5.2f}"
        )


def main() -> None:
    tokenizer = load_tokenizer()
    if "--evaluate" in sys.argv:
        evaluate_by_tokens(tokenizer)
        return
    documents = load_documents()
    words = sum(n_words(doc.text) for doc in documents)
    tokens = sum(count_tokens(doc.text, tokenizer) for doc in documents)
    print(f"corpus: {words} words, {tokens} tokens, {tokens / words:.2f} tokens per word")
    print(
        f"the model reads {MAX_TOKENS} tokens, about {(MAX_TOKENS - 2) * words / tokens:.0f} words\n"
    )

    page = documents[3]  # the power system page, the longest of the handbook
    n = count_tokens(page.text, tokenizer)
    seen = visible_chars(page.text, tokenizer)
    print(f'"{page.title}": {n_words(page.text)} words, {n} tokens')
    print(
        f"embedded whole, the model reads {seen} of its {len(page.text)} characters and stops after:"
    )
    print(f"  …{page.text[seen - 60 : seen]!r}\n")

    chunks = by_tokens(page.text, tokenizer, size=128, overlap=16)
    print(f"by_tokens(size=128, overlap=16): {len(chunks)} chunks")
    for chunk in chunks:
        print(f"  {chunk.start:>4}-{chunk.end:<4} {count_tokens(chunk.text, tokenizer):>3} tokens")


if __name__ == "__main__":
    main()
