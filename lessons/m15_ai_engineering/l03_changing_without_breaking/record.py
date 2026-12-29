"""Record the answers of real models to the cases. Slow: minutes per run on 4 CPU cores.

    uv run python -m lessons.m15_ai_engineering.l03_changing_without_breaking.record

Every run is one version of the prompt on one model. The plain runs always take the most
likely token, so they can be repeated exactly. The ``again`` runs draw at random with
temperature 0.7, as many services do, to see how much changes when nothing was changed.

The result is committed as ``recorded/answers.json``. A run that is already there is
skipped, so you can stop and start again. Each run keeps a fingerprint of everything the
model was given: when a prompt or a case changes, the old answers no longer count.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from lessons.common.llm import LocalLLM
from lessons.common.seeds import seed_everything
from lessons.m15_ai_engineering.l03_changing_without_breaking.cases import CASES, FRESH, Case
from lessons.m15_ai_engineering.l03_changing_without_breaking.prompts import build_messages

RECORDED = Path(__file__).parent / "recorded" / "answers.json"
SMALL, LARGER = "Qwen/Qwen3-0.6B", "Qwen/Qwen3-1.7B"
MAX_TOKENS = 40  # the JSON line needs about 20
BATCH = 10
TEMPERATURE = 0.7
REPEATS = 5

# name -> (model, version of the prompt, seed of a random run or None)
RUNS = {
    "v1": (LARGER, "v1", None),
    "v2": (LARGER, "v2", None),
    "v3": (LARGER, "v3", None),
    "v4": (LARGER, "v4", None),
    **{f"fresh-{v}": (LARGER, v, None) for v in ("v1", "v2", "v3", "v4")},
    "small-v2": (SMALL, "v2", None),
    **{f"v1-again-{seed}": (LARGER, "v1", seed) for seed in range(REPEATS)},
}


def cases_of(run: str) -> tuple[Case, ...]:
    return FRESH if run.startswith("fresh") else CASES


def fingerprint(run: str) -> str:
    """A short hash of the model, the settings and every message the run sends."""
    model, version, seed = RUNS[run]
    sent = [
        [message.content for message in build_messages(version, case.text)]
        for case in cases_of(run)
    ]
    text = json.dumps([model, seed, MAX_TOKENS, TEMPERATURE, sent], ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def is_current(run: str, data: dict) -> bool:
    return run in data and data[run]["fingerprint"] == fingerprint(run)


def load_model(name: str):
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(name, padding_side="left")
    return tokenizer, AutoModelForCausalLM.from_pretrained(name, dtype="float32").eval()


def answers(
    tokenizer, network, cases: tuple[Case, ...], version: str, seed: int | None
) -> list[str]:
    """What the model writes for each case, in the same order."""
    import torch

    seed_everything(seed or 0)
    how = (
        {"do_sample": False}
        if seed is None
        else {"do_sample": True, "temperature": TEMPERATURE, "top_p": 1.0, "top_k": 0}
    )
    outputs = []
    for start in range(0, len(cases), BATCH):
        prompts = [
            tokenizer.apply_chat_template(
                LocalLLM.to_template_messages(build_messages(version, case.text)),
                add_generation_prompt=True,
                enable_thinking=False,
                tokenize=False,
            )
            for case in cases[start : start + BATCH]
        ]
        inputs = tokenizer(prompts, return_tensors="pt", padding=True)
        with torch.no_grad():
            ids = network.generate(**inputs, max_new_tokens=MAX_TOKENS, **how)
        new = ids[:, inputs["input_ids"].shape[1] :]
        outputs += tokenizer.batch_decode(new, skip_special_tokens=True)
    return outputs


def main() -> None:
    RECORDED.parent.mkdir(exist_ok=True)
    data = json.loads(RECORDED.read_text(encoding="utf-8")) if RECORDED.exists() else {}
    loaded = None
    for name, (model, version, seed) in RUNS.items():
        if is_current(name, data):
            continue
        if loaded != model:
            tokenizer, network = load_model(model)
            loaded = model
        cases = cases_of(name)
        started = time.time()
        data[name] = {
            "model": model,
            "version": version,
            "seed": seed,
            "fingerprint": fingerprint(name),
            "answers": answers(tokenizer, network, cases, version, seed),
        }
        text = json.dumps(data, indent=1, ensure_ascii=False)
        RECORDED.write_text(text + "\n", encoding="utf-8")
        print(f"{name:<12} {time.time() - started:4.0f} s", flush=True)


if __name__ == "__main__":
    main()
