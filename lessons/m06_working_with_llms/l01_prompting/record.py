"""Record the lesson's experiment on a real model. Slow: about 40 minutes on 4 CPU cores.

    uv run python -m lessons.m06_working_with_llms.l01_prompting.record

Runs all 32 prompts (every on/off combination of the five parts) on the 40 test
messages with Qwen3-1.7B, greedy decoding, thinking off. For every answer it saves
the text and the five most likely first tokens with their probabilities, which is
the model's view of the prompt before it has written anything.

It then runs two smaller experiments: the four control prompts of ``controls.py``, and the instruction and format parts with the four
queue names listed in each of their four rotations, to measure how much the order
of the names decides the answer.

The result is committed as ``recorded/qwen3_1_7b.json``; ``export.py`` turns it into
the data the page shows, so nobody needs to rerun this to build the site. The run
can be stopped and restarted: finished prompts are kept.
"""

from __future__ import annotations

import json
import time

from lessons.common.llm import LocalLLM
from lessons.common.seeds import seed_everything
from lessons.m06_working_with_llms.l01_prompting.controls import CONTROLS, build_control
from lessons.m06_working_with_llms.l01_prompting.experiment import MAX_TOKENS, RECORDED
from lessons.m06_working_with_llms.l01_prompting.prompts import (
    QUEUES,
    PromptParts,
    all_variants,
    build_messages,
)
from lessons.m06_working_with_llms.l01_prompting.tickets import TICKETS

MODEL = "Qwen/Qwen3-1.7B"
TOP_K = 5


class Recorder:
    def __init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL)
        self.network = AutoModelForCausalLM.from_pretrained(MODEL).eval()

    def answer(self, messages) -> dict:
        """Greedy answer to one conversation, plus the top first tokens."""
        torch = self.torch
        prompt = self.tokenizer.apply_chat_template(
            LocalLLM.to_template_messages(messages),
            add_generation_prompt=True,
            enable_thinking=False,
            tokenize=False,
        )
        inputs = self.tokenizer(prompt, return_tensors="pt")
        n_prompt = inputs["input_ids"].shape[1]
        with torch.no_grad():
            out = self.network.generate(
                **inputs,
                max_new_tokens=MAX_TOKENS,
                do_sample=False,
                output_scores=True,
                return_dict_in_generate=True,
            )
        new_ids = out.sequences[0][n_prompt:]
        probs = torch.softmax(out.scores[0][0].float(), dim=-1)  # (vocab,) first new token
        top = probs.topk(TOP_K)
        ended = int(new_ids[-1]) == self.tokenizer.eos_token_id
        return {
            "output": self.tokenizer.decode(new_ids, skip_special_tokens=True),
            "truncated": not ended,
            "prompt_tokens": n_prompt,
            "first_tokens": [
                {"token": self.tokenizer.decode([int(i)]), "p": round(float(p), 4)}
                for p, i in zip(top.values, top.indices, strict=True)
            ],
        }


def main() -> None:
    seed_everything(0)
    RECORDED.parent.mkdir(exist_ok=True)
    data = (
        json.loads(RECORDED.read_text(encoding="utf-8"))
        if RECORDED.exists()
        else {"model": MODEL, "max_tokens": MAX_TOKENS, "variants": {}, "label_order": {}}
    )
    recorder = Recorder()

    def save() -> None:
        RECORDED.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    for parts in all_variants():
        if parts.key in data["variants"]:
            continue
        started = time.time()
        rows = [recorder.answer(build_messages(parts, ticket.text)) for ticket in TICKETS]
        data["variants"][parts.key] = {"rows": rows}
        save()
        print(f"{parts.key:<50} {time.time() - started:5.0f} s", flush=True)

    parts = PromptParts(instruction=True, format=True)
    for shift in range(len(QUEUES)):
        order = QUEUES[shift:] + QUEUES[:shift]
        key = ",".join(order)
        if key in data["label_order"]:
            continue
        rows = [recorder.answer(build_messages(parts, t.text, queues=order)) for t in TICKETS]
        data["label_order"][key] = {"rows": rows}
        save()
        print(f"label order {key}", flush=True)

    for name in CONTROLS:
        if name in data.setdefault("controls", {}):
            continue
        rows = [recorder.answer(build_control(name, t.text)) for t in TICKETS]
        data["controls"][name] = {"rows": rows}
        save()
        print(f"control: {name}", flush=True)


if __name__ == "__main__":
    main()
