"""BM25 from scratch: rank documents by the words they share with the query.

This is Okapi BM25 with Lucene's IDF, which can never go negative. Lucene itself, and with it
Elasticsearch and OpenSearch, leaves out the constant factor (k1 + 1): the scores are smaller, the
ranking is the same. For a query q and a document d:

    score(q, d) = sum over the distinct query terms t that occur in d of

        idf(t) * tf(t, d) * (k1 + 1) / (tf(t, d) + k1 * (1 - b + b * len(d) / avgdl))

    idf(t) = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))

N is the number of documents, df(t) the number of documents that contain t, tf(t, d) how
often t occurs in d, len(d) the number of tokens in d and avgdl the mean of len(d).
Defaults: k1 = 1.2, b = 0.75.

The tokenizer is deliberately plain, and the browser version of this lesson copies it exactly:
lowercase the text, then take every run of the characters a-z and 0-9. "E-417" becomes
["e", "417"], "Wednesdays" stays "wednesdays". No stemming, no stop-word list.

    uv run python -m lessons.m07_rag.l05_hybrid_and_rerank.bm25
"""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Sequence

import numpy as np

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


# region: tokenize
def tokenize(text: str) -> list[str]:
    """Lowercase, then every run of letters a-z and digits. Nothing else."""
    return TOKEN_PATTERN.findall(text.lower())


# endregion


class BM25:
    """An index over ``texts`` that scores them against a query."""

    # region: index
    def __init__(
        self,
        texts: Sequence[str],
        k1: float = 1.2,
        b: float = 0.75,
        tokenizer: Callable[[str], list[str]] = tokenize,
    ) -> None:
        self.tokenizer = tokenizer  # the same function must split documents and queries
        self.k1 = k1  # how quickly repeating a term stops helping
        self.b = b  # how strongly long documents are penalized (0 = not at all)
        self.term_counts = [Counter(tokenizer(text)) for text in texts]  # tf(t, d)
        self.doc_len = np.array([sum(c.values()) for c in self.term_counts])  # (n_docs,)
        self.avgdl = float(self.doc_len.mean())
        self.n_docs = len(texts)
        self.df = Counter(term for counts in self.term_counts for term in counts)

    def idf(self, term: str) -> float:
        """Rare terms weigh more. Zero for a term no document contains."""
        df = self.df.get(term, 0)
        if df == 0:
            return 0.0
        return math.log(1 + (self.n_docs - df + 0.5) / (df + 0.5))

    # endregion

    # region: score
    def term_scores(self, query: str, doc: int) -> dict[str, float]:
        """What each distinct query term adds to the score of document ``doc``."""
        counts = self.term_counts[doc]
        norm = self.k1 * (1 - self.b + self.b * self.doc_len[doc] / self.avgdl)
        contributions = {}
        for term in dict.fromkeys(self.tokenizer(query)):  # distinct terms, in query order
            tf = counts.get(term, 0)
            contributions[term] = self.idf(term) * tf * (self.k1 + 1) / (tf + norm)
        return contributions

    def scores(self, query: str) -> np.ndarray:
        """BM25 score of every document for ``query``. Shape (n_docs,)."""
        return np.array([sum(self.term_scores(query, doc).values()) for doc in range(self.n_docs)])

    # endregion


def main() -> None:
    docs = [
        "the generator failed to start",
        "start the engines and check the fuel",
        "the cook starts dinner at seven",
    ]
    index = BM25(docs)
    query = "generator start"
    print(f"query: {query!r}   N={index.n_docs}  avgdl={index.avgdl:.3f}")
    for term in tokenize(query):
        print(f"  idf({term}) = {index.idf(term):.4f}   (in {index.df[term]} of {index.n_docs})")
    for i, doc in enumerate(docs):
        parts = index.term_scores(query, i)
        detail = "  ".join(f"{t}={s:.4f}" for t, s in parts.items())
        print(f"  {sum(parts.values()):.4f}  {doc!r}   [{detail}]")


if __name__ == "__main__":
    main()
