"""Record a real model's answers, and how sure it was, for every question.

    uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.record

About 20 minutes on 4 CPU cores with Qwen3-1.7B (Apache-2.0, a 4 GB download). It saves after
every question and skips the ones it has, so it can be stopped. Everything else in the lesson
reads ``recorded/answers.json``.
"""

from __future__ import annotations

import json
from pathlib import Path

from lessons.common.llm import LocalLLM, Message
from lessons.m07_rag.l09_knowing_when_not_to_answer.corpus import (
    Chunk,
    build_chunks,
    is_relevant,
    load_documents,
    load_questions,
)
from lessons.m07_rag.l09_knowing_when_not_to_answer.embedder import embed
from lessons.m07_rag.l09_knowing_when_not_to_answer.rag import (
    MAY_DECLINE,
    MUST_ANSWER,
    TOP_K,
    ask,
    ask_to_check,
)

MODEL = "Qwen/Qwen3-1.7B"
RECORDING = Path(__file__).parent / "recorded" / "answers.json"


class Model:
    """Greedy answers with the probability of every token, which a plain chat call hides."""

    def __init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.network = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()

    def _prompt(self, messages: list[Message]):
        text = self.tokenizer.apply_chat_template(
            LocalLLM.to_template_messages(messages),
            add_generation_prompt=True,
            enable_thinking=False,
            tokenize=False,
        )
        return self.tokenizer(text, return_tensors="pt")

    def answer(self, messages: list[Message], max_tokens: int = 60) -> tuple[str, float]:
        """The reply, and the average log-probability of its tokens."""
        inputs = self._prompt(messages)
        with self.torch.no_grad():
            out = self.network.generate(
                **inputs,
                max_new_tokens=max_tokens,
                do_sample=False,
                temperature=None,
                top_p=None,
                top_k=None,
                output_logits=True,
                return_dict_in_generate=True,
            )
        new = out.sequences[0, inputs["input_ids"].shape[1] :]
        steps = [
            float(self.torch.log_softmax(logits[0], -1)[token])
            for logits, token in zip(out.logits, new, strict=True)
        ]
        return self.tokenizer.decode(new, skip_special_tokens=True).strip(), sum(steps) / len(steps)

    # region: sure
    def sure(self, messages: list[Message]) -> float:
        """How far the next token leans to YES, not NO: log-odds."""
        with self.torch.no_grad():
            out = self.network(**self._prompt(messages))
        logits = out.logits[0, -1]
        yes, no = (self.tokenizer.encode(w)[0] for w in ("YES", "NO"))
        return float(logits[yes] - logits[no])

    # endregion


def main() -> None:
    chunks: list[Chunk] = build_chunks(load_documents())
    vectors = embed([c.text for c in chunks])
    done = json.loads(RECORDING.read_text("utf-8"))["answers"] if RECORDING.exists() else {}
    model = None
    for q in load_questions():
        if q.id in done:
            continue
        model = model or Model()
        scores = vectors @ embed([q.question])[0]
        best = [int(i) for i in (-scores).argsort(kind="stable")[:TOP_K]]
        found = [chunks[i] for i in best]
        replies = {}
        for way, system in (("must_answer", MUST_ANSWER), ("may_decline", MAY_DECLINE)):
            text, logprob = model.answer(ask(system, q.question, found))
            replies[way] = {
                "text": text,
                "token_logprob": round(logprob, 6),
                "check": round(model.sure(ask_to_check(q.question, text, found)), 3),
            }
        done[q.id] = {
            "chunks": best,
            "found": any(is_relevant(c, q) for c in found),
            "similarity": round(float(scores[best[0]]), 4),
            **replies,
        }
        RECORDING.parent.mkdir(exist_ok=True)
        RECORDING.write_text(
            json.dumps({"model": MODEL, "answers": done}, indent=1, ensure_ascii=False) + "\n",
            "utf-8",
        )
        print(q.id, q.question, "->", replies["must_answer"], flush=True)


if __name__ == "__main__":
    main()
