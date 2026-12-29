"""A real language model behind the two things decoding needs: a vocabulary and logits.

``constrain.py`` is written against ``TokenModel``. This file gives that interface to
a Hugging Face model, so the same ``constrained_decode`` that runs on the 12-token toy
runs on Qwen3-1.7B with its 151,669 tokens.

It needs the model weights (about 4 GB, downloaded on first use), so nothing here is
imported by the tests.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from lessons.common.llm import LocalLLM, Message

MODEL = "Qwen/Qwen3-1.7B"


class HFTokenModel:
    """Qwen3 (or any causal LM on Hugging Face) as a ``TokenModel``."""

    def __init__(self, name: str = MODEL) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self._torch = torch
        self.name = name
        self.tokenizer = AutoTokenizer.from_pretrained(name)
        self.network = AutoModelForCausalLM.from_pretrained(name).eval()
        self.stop_id: int = self.tokenizer.eos_token_id

        # region: vocab
        # The text of every token. Special tokens (end of turn, tool markers) and tokens
        # that are only a fragment of a character are not text a grammar can read, so
        # they become "" and are never allowed.
        special = set(self.tokenizer.all_special_ids)
        self.vocab: list[str] = []
        for token_id in range(len(self.tokenizer)):
            text = self.tokenizer.decode([token_id], clean_up_tokenization_spaces=False)
            broken = "\ufffd" in text  # the replacement character: bytes that are not a character
            self.vocab.append("" if token_id in special or broken else text)
        # endregion
        # The network scores a few more ids than the tokenizer defines (spare rows of its
        # embedding table). They are not text either.
        self.vocab += [""] * (self.network.config.vocab_size - len(self.vocab))

        self._seen: list[int] = []  # tokens already run through the network
        self._cache = None  # the network's state for them (the key-value cache)
        self._last: np.ndarray | None = None

    def encode_chat(self, messages: Sequence[Message]) -> list[int]:
        """A conversation as the token ids the model reads, ending where its answer starts."""
        prompt = self.tokenizer.apply_chat_template(
            LocalLLM.to_template_messages(messages),
            add_generation_prompt=True,
            enable_thinking=False,
            tokenize=False,
        )
        return self.tokenizer(prompt)["input_ids"]

    def logits(self, token_ids: Sequence[int]) -> np.ndarray:  # (vocab,)
        """Scores for the next token. Reuses the previous call's work when it can."""
        torch = self._torch
        token_ids = list(token_ids)
        if token_ids == self._seen and self._last is not None:
            return self._last
        shared = len(self._seen)
        if self._cache is None or token_ids[:shared] != self._seen or len(token_ids) <= shared:
            shared, self._cache = 0, None  # a different prompt: start over
        new = torch.tensor([token_ids[shared:]])
        with torch.no_grad():
            out = self.network(input_ids=new, past_key_values=self._cache, use_cache=True)
        self._cache, self._seen = out.past_key_values, token_ids
        self._last = out.logits[0, -1].float().numpy().astype(np.float64)
        return self._last
