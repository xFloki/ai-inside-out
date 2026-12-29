"""Time a real model at different batch sizes, once, and keep the result.

    uv run python -m lessons.m12_production_and_responsibility.l01_serving.measure

Timings change from run to run and from machine to machine, so this script is not part of the
export. It writes measurements.json next to this file; the simulator and the page read that.
Model: HuggingFaceTB/SmolLM2-135M-Instruct (Apache-2.0). About a minute on 4 CPU cores.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from statistics import median

MODEL = "HuggingFaceTB/SmolLM2-135M-Instruct"
FILE = Path(__file__).with_name("measurements.json")
BATCH_SIZES = (1, 2, 4, 8, 16, 32)
PROMPT_LENGTHS = (32, 64, 128, 256, 512)
CONTEXT = 200  # tokens already in the cache while we time a decode step


def main() -> None:
    import torch
    from transformers import AutoModelForCausalLM

    torch.set_grad_enabled(False)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()
    generator = torch.Generator().manual_seed(0)

    def tokens(batch: int, length: int) -> torch.Tensor:
        return torch.randint(100, 40_000, (batch, length), generator=generator)

    # region: measure
    def time_decode(batch: int, steps: int = 20) -> float:
        """Median seconds for one step that adds one token to every request."""
        out = model(tokens(batch, CONTEXT), use_cache=True)
        seconds = []
        for _ in range(steps):
            start = time.perf_counter()
            out = model(tokens(batch, 1), past_key_values=out.past_key_values)
            seconds.append(time.perf_counter() - start)
        return median(seconds)

    # endregion

    def time_prefill(length: int, repeats: int = 7) -> float:
        seconds = []
        for _ in range(repeats):
            start = time.perf_counter()
            model(tokens(1, length), use_cache=True, logits_to_keep=1)
            seconds.append(time.perf_counter() - start)
        return median(seconds)

    time_decode(1)  # warm up
    result = {
        "model": MODEL,
        "hardware": f"{os.cpu_count()} CPU cores, no GPU",
        "threads": torch.get_num_threads(),
        "context": CONTEXT,
        "decode": [{"batch": b, "ms": round(1000 * time_decode(b), 1)} for b in BATCH_SIZES],
        "prefill": [{"tokens": n, "ms": round(1000 * time_prefill(n), 1)} for n in PROMPT_LENGTHS],
    }
    FILE.write_text(json.dumps(result, indent=2) + "\n")
    print(FILE.read_text())


if __name__ == "__main__":
    main()
