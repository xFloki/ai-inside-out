"""Record the lesson's experiment on a real model. Slow: about an hour on 4 CPU cores.

    uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.record

Qwen3-0.6B (Apache-2.0, about 1.2 GB) answers the 30 help-desk questions, each in the wording
the fine-tune trains on and in a second wording it never sees, with every method of
``methods.py``. Greedy decoding, thinking off. Retrieval embeds with all-MiniLM-L6-v2.

Then the shop changes six facts, and each method is asked those six again. Twenty questions
about the world check what the fine-tune did to what the model already knew.

Last, a careful fine-tune starts again from the base model. It trains on the same thirty
questions, once alone and once with the three retrieved facts in the prompt, and on thirty other
questions about the world with the base model's own answers. It is asked everything again.

The result is committed as ``recorded/qwen3_0_6b.json``; ``export.py`` turns it into the data
the page shows. The run can be stopped and restarted: finished parts are kept. To record
everything again, for example after changing ``helpdesk.py``, pass ``--fresh``.
"""

from __future__ import annotations

import json
import sys
import time

from lessons.common.data import lesson_dir
from lessons.common.seeds import seed_everything
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.helpdesk import (
    CHANGES,
    FACTS,
    GENERAL,
    REPLAY,
    facts_after_change,
)
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.methods import (
    attach_lora,
    build_messages,
    retrieve,
    training_target,
)

LESSON = "m15_ai_engineering/l02_prompt_rag_or_fine_tune"
MODEL = "Qwen/Qwen3-0.6B"
EMBEDDER = "sentence-transformers/all-MiniLM-L6-v2"
MAX_TOKENS = 64
K = 3
GENERAL_SYSTEM = "Answer the question in one short sentence."
TRAIN = {
    "rank": 8,
    "alpha": 16.0,
    "targets": ["q_proj", "k_proj", "v_proj", "o_proj"],
    "epochs": 8,
    "batch": 6,
    "lr": 1e-3,
    "seed": 0,
}
CAREFUL = {**TRAIN, "epochs": 4}  # three times the examples, half the passes
RECORDED = lesson_dir(LESSON) / "recorded" / "qwen3_0_6b.json"


class Model:
    def __init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.network = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()

    def prompt_text(self, messages, answer: str | None = None) -> str:
        text = self.tokenizer.apply_chat_template(
            messages, add_generation_prompt=True, enable_thinking=False, tokenize=False
        )
        return text if answer is None else text + answer + "<|im_end|>\n"

    def answer(self, messages) -> dict:
        torch = self.torch
        inputs = self.tokenizer(self.prompt_text(messages), return_tensors="pt")
        n_prompt = inputs["input_ids"].shape[1]
        start = time.perf_counter()
        with torch.no_grad():
            out = self.network.generate(**inputs, max_new_tokens=MAX_TOKENS, do_sample=False)
        seconds = time.perf_counter() - start
        new_ids = out[0][n_prompt:]
        return {
            "output": self.tokenizer.decode(new_ids, skip_special_tokens=True).strip(),
            "prompt_tokens": int(n_prompt),
            "new_tokens": len(new_ids),
            "seconds": round(seconds, 2),
        }

    def fine_tune(
        self, chats: list[tuple[list[dict], str]], train: dict, rng_seed: int = 0
    ) -> dict:
        """LoRA on (messages, answer) pairs. The loss counts only the answer's tokens."""
        torch = self.torch
        torch.manual_seed(rng_seed)
        params = attach_lora(
            self.network, train["rank"], train["alpha"], tuple(train["targets"]), train["seed"]
        )
        optimizer = torch.optim.AdamW(params, lr=train["lr"], weight_decay=0.0)
        examples = []
        for messages, answer in chats:
            prefix = self.tokenizer(self.prompt_text(messages))["input_ids"]
            full = self.tokenizer(self.prompt_text(messages, answer))["input_ids"]
            labels = [-100] * len(prefix) + full[len(prefix) :]
            examples.append((full, labels))
        generator = torch.Generator().manual_seed(rng_seed)
        losses = []
        start = time.perf_counter()
        self.network.train()
        for _epoch in range(train["epochs"]):
            order = torch.randperm(len(examples), generator=generator).tolist()
            for i in range(0, len(order), train["batch"]):
                batch = [examples[j] for j in order[i : i + train["batch"]]]
                width = max(len(ids) for ids, _ in batch)
                pad = self.tokenizer.pad_token_id
                ids = torch.tensor(
                    [x + [pad] * (width - len(x)) for x, _ in batch]
                )  # (batch, time)
                labels = torch.tensor([y + [-100] * (width - len(y)) for _, y in batch])
                mask = torch.tensor([[1] * len(x) + [0] * (width - len(x)) for x, _ in batch])
                loss = self.network(input_ids=ids, attention_mask=mask, labels=labels).loss
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
                losses.append(round(loss.item(), 4))
        self.network.eval()
        trainable = sum(p.numel() for p in params)
        return {
            "losses": losses,
            "seconds": round(time.perf_counter() - start, 1),
            "trainable": trainable,
            "examples": len(examples),
        }


def load(fresh: bool = False) -> dict:
    if RECORDED.exists() and not fresh:
        return json.loads(RECORDED.read_text())
    return {
        "model": MODEL,
        "embedder": EMBEDDER,
        "k": K,
        "train": TRAIN,
        "careful": CAREFUL,
        "parts": {},
    }


def save(record: dict) -> None:
    RECORDED.parent.mkdir(parents=True, exist_ok=True)
    RECORDED.write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n")


def embedder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(EMBEDDER, device="cpu")


def ask_all(model, embed, record, part, method, facts, which=None):
    """Ask every (or only ``which``) fact in both wordings with one method; store the replies."""
    if part in record["parts"]:
        return
    fact_vectors = embed(facts)
    rows = []
    for fact in facts:
        if which is not None and fact.id not in which:
            continue
        for wording in ("question", "paraphrase"):
            question = getattr(fact, wording)
            context = ()
            retrieved = []
            if method in ("rag", "fine_tune_rag"):
                retrieved = retrieve(embed_one(embed, question), fact_vectors, K)
                context = [facts[i] for i in retrieved]
            elif method == "whole_page":
                context = facts
            reply = model.answer(build_messages(method, question, context))
            rows.append(
                {
                    "fact": fact.id,
                    "wording": wording,
                    "retrieved": [facts[i].id for i in retrieved],
                    **reply,
                }
            )
        print(f"  {part}: {fact.id}", flush=True)
    record["parts"][part] = rows
    save(record)


def embed_one(embed, text):
    return embed([text])[0]


def shop_chats(fact_vectors=None, embed=None) -> list[tuple[list[dict], str]]:
    """The thirty questions in their first wording; with ``embed``, with retrieved facts too."""
    chats = []
    for fact in FACTS:
        context = ()
        method = "fine_tune"
        if embed is not None:
            context = [FACTS[i] for i in retrieve(embed_one(embed, fact.question), fact_vectors, K)]
            method = "fine_tune_rag"
        chats.append((build_messages(method, fact.question, context), training_target(fact)))
    return chats


def ask_general(model, record, part, questions=None):
    if part in record["parts"]:
        return
    rows = []
    for question in questions or [q for q, _ in GENERAL]:
        messages = [
            {"role": "system", "content": GENERAL_SYSTEM},
            {"role": "user", "content": question},
        ]
        rows.append({"question": question, **model.answer(messages)})
    record["parts"][part] = rows
    save(record)


def main() -> None:
    seed_everything(0)
    record = load(fresh="--fresh" in sys.argv)
    model = Model()
    st = embedder()

    def embed(items):
        texts = [x.text if hasattr(x, "text") else x for x in items]
        return st.encode(texts, normalize_embeddings=True)

    changed = facts_after_change()
    for method in ("prompt", "whole_page", "rag"):
        ask_all(model, embed, record, f"{method}", method, FACTS)
    ask_general(model, record, "general_base")
    for method in ("whole_page", "rag"):
        ask_all(model, embed, record, f"{method}_changed", method, changed, set(CHANGES))

    ask_general(model, record, "replay", REPLAY)  # the base model's own answers, to train on later

    if "careful_general_fine_tuned" not in record["parts"]:
        # The first fine-tune: only the thirty shop questions, eight passes.
        if (
            "training" not in record
            or "fine_tune_rag_changed" not in record["parts"]
            or "general_fine_tuned" not in record["parts"]
        ):
            training = model.fine_tune(shop_chats(), TRAIN)
            record.setdefault("training", training)
            save(record)
            for method in ("fine_tune", "fine_tune_rag"):
                ask_all(model, embed, record, method, method, FACTS)
                ask_all(model, embed, record, f"{method}_changed", method, changed, set(CHANGES))
            ask_general(model, record, "general_fine_tuned")

        # The careful fine-tune, from a fresh copy of the base model.
        model = Model()
        replay = [
            (
                [
                    {"role": "system", "content": GENERAL_SYSTEM},
                    {"role": "user", "content": r["question"]},
                ],
                r["output"],
            )
            for r in record["parts"]["replay"]
        ]
        chats = shop_chats() + shop_chats(embed(FACTS), embed) + replay
        record["careful_training"] = model.fine_tune(chats, CAREFUL)
        record["careful"] = CAREFUL
        save(record)
        for method in ("fine_tune", "fine_tune_rag"):
            ask_all(model, embed, record, f"careful_{method}", method, FACTS)
            ask_all(
                model, embed, record, f"careful_{method}_changed", method, changed, set(CHANGES)
            )
        ask_general(model, record, "careful_general_fine_tuned")
    print("recorded", RECORDED)


if __name__ == "__main__":
    main()
