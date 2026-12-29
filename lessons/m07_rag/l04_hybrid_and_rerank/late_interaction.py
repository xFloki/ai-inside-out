"""Late interaction (the ColBERT mechanism): keep one vector per token, compare with MaxSim.

A bi-encoder squeezes a passage into one vector. A cross-encoder keeps everything but cannot
precompute anything. Late interaction sits between them: passages are encoded ahead of time
into one small vector per token, the query is encoded into one vector per token when it
arrives, and the score is

    score(q, d) = sum over query tokens i of  max over passage tokens j of  q_i . d_j

Each query token looks for its best match in the passage, and the matches are added up.

``maxsim`` is that formula. ``ColBERTEncoder`` produces the token vectors with a real, small
late-interaction model, ``answerdotai/answerai-colbert-small-v1`` (33 million parameters,
96 dimensions per token, Apache-2.0), following the ColBERT input recipe: a [Q] or [D] marker
after [CLS], queries padded to 32 tokens with [MASK], punctuation dropped from passages.
"""

from __future__ import annotations

import hashlib
import string
from collections.abc import Sequence

import numpy as np

from lessons.common.data import cache_dir

MODEL_NAME = "answerdotai/answerai-colbert-small-v1"
QUERY_LENGTH = 32  # queries are padded to this many tokens with [MASK]
PASSAGE_MAX_LENGTH = 300


# region: maxsim
def maxsim(query_tokens: np.ndarray, passage_tokens: np.ndarray) -> float:
    """Late-interaction score of one passage.

    ``query_tokens`` has shape (n_query_tokens, dim) and ``passage_tokens`` has shape
    (n_passage_tokens, dim). Rows are unit length, so a dot product is a cosine.
    """
    similarity = query_tokens @ passage_tokens.T  # (n_query_tokens, n_passage_tokens)
    best_match = similarity.max(axis=1)  # (n_query_tokens,) best passage token per query token
    return float(best_match.sum())


def maxsim_scores(query_tokens: np.ndarray, passages: Sequence[np.ndarray]) -> np.ndarray:
    """MaxSim of one query against every passage. Shape (n_passages,)."""
    return np.array([maxsim(query_tokens, tokens) for tokens in passages])


# endregion


class ColBERTEncoder:
    """Token vectors from a trained late-interaction model. Loads the model on first use."""

    def __init__(self) -> None:
        self._tokenizer = None
        self._bert = None
        self._projection = None  # (96, 384): the linear layer ColBERT adds on top of BERT

    def _load(self) -> None:
        if self._bert is not None:
            return
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file
        from transformers import AutoTokenizer, BertModel

        self._tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        self._bert = BertModel.from_pretrained(MODEL_NAME, add_pooling_layer=False).eval()
        weights = load_file(hf_hub_download(MODEL_NAME, "model.safetensors"))
        self._projection = weights["linear.weight"]
        skip = self._tokenizer(list(string.punctuation), add_special_tokens=False)["input_ids"]
        self._punctuation = {ids[0] for ids in skip if ids}

    def _encode(self, text: str, *, is_query: bool) -> np.ndarray:
        import torch

        self._load()
        tok = self._tokenizer
        marker = tok.convert_tokens_to_ids("[unused0]" if is_query else "[unused1]")  # [Q] / [D]
        limit = (QUERY_LENGTH if is_query else PASSAGE_MAX_LENGTH) - 1
        ids = tok(text, truncation=True, max_length=limit)["input_ids"]
        ids = [ids[0], marker, *ids[1:]]  # [CLS] [Q] ... [SEP]
        attention = [1] * len(ids)
        if is_query:  # pad with [MASK]; the model fills those slots with "soft" extra query terms
            padding = QUERY_LENGTH - len(ids)
            ids, attention = ids + [tok.mask_token_id] * padding, attention + [0] * padding
        with torch.no_grad():
            hidden = self._bert(
                input_ids=torch.tensor([ids]), attention_mask=torch.tensor([attention])
            ).last_hidden_state[0]  # (tokens, 384)
            vectors = torch.nn.functional.normalize(hidden @ self._projection.T, dim=-1)
        vectors = vectors.numpy().astype(np.float32)  # (tokens, 96)
        if not is_query:  # passages drop punctuation tokens
            keep = [i for i, token_id in enumerate(ids) if token_id not in self._punctuation]
            vectors = vectors[keep]
        return vectors

    def encode(self, texts: Sequence[str], *, is_query: bool) -> list[np.ndarray]:
        """One (n_tokens, 96) float32 array per text, rows unit length. Cached on disk."""
        texts = list(texts)
        tag = "query" if is_query else "passage"
        key = hashlib.sha256("\x1e".join([MODEL_NAME, tag, *texts]).encode()).hexdigest()[:24]
        path = cache_dir() / "m07_rag" / "colbert" / f"{key}.npz"
        if path.exists():
            with np.load(path) as stored:
                return [stored[str(i)] for i in range(len(texts))]
        vectors = [self._encode(text, is_query=is_query) for text in texts]
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, **{str(i): v for i, v in enumerate(vectors)})
        return vectors
