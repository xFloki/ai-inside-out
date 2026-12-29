"""Serving: simulate a language-model server and see where the time and the money go.

The server's speed is not invented: `step_ms` and `prefill_ms` interpolate timings of a
real 135M-parameter model, taken once by measure.py. Everything else is arithmetic on a clock.

Run the demo from the repository root:

    uv run python -m lessons.m12_production_and_responsibility.l01_serving.serving
"""

from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from lessons.common.seeds import seed_everything

MEASURED = json.loads(Path(__file__).with_name("measurements.json").read_text())


# region: speed
def step_ms(batch: int) -> float:
    """One decode step: every request in the batch gets one more token."""
    points = MEASURED["decode"]
    return float(np.interp(batch, [p["batch"] for p in points], [p["ms"] for p in points]))


def prefill_ms(prompt_tokens: int) -> float:
    """Read one prompt and produce the first token of its answer."""
    points = MEASURED["prefill"]
    return float(np.interp(prompt_tokens, [p["tokens"] for p in points], [p["ms"] for p in points]))


# endregion


# region: request
@dataclass
class Request:
    """One question to the server. Times are milliseconds on the same clock."""

    arrival: float
    prompt_tokens: int
    answer_tokens: int
    slot: int = -1
    start: float = 0.0  # it leaves the queue
    first: float = 0.0  # its first token is ready
    end: float = 0.0  # its last token is ready

    @property
    def time_to_first_token(self) -> float:
        return self.first - self.arrival

    @property
    def latency(self) -> float:
        return self.end - self.arrival


# endregion


def make_requests(rng: np.random.Generator, n: int, per_second: float) -> list[Request]:
    """Random arrivals at a steady average rate, with short and long answers mixed."""
    arrivals = np.round(np.cumsum(rng.exponential(1000, size=n)))  # ms, at one per second
    prompts = rng.integers(40, 201, size=n)
    answers = np.clip(rng.lognormal(np.log(40), 0.8, size=n), 8, 200).astype(int)
    return [
        Request(float(t - arrivals[0]) / per_second, int(p), int(a))
        for t, p, a in zip(arrivals, prompts, answers, strict=True)
    ]


# region: static
def serve_static(requests: list[Request], slots: int) -> list[Request]:
    """Take a group, finish all of it, only then take more."""
    queue = deque(requests)
    now = 0.0
    while queue:
        now = max(now, queue[0].arrival)
        batch = []
        while queue and len(batch) < slots and queue[0].arrival <= now:
            batch.append(queue.popleft())
        for slot, request in enumerate(batch):
            request.slot, request.start = slot, now
        for request in batch:
            now += prefill_ms(request.prompt_tokens)
            request.first = request.end = now
        for step in range(1, max(r.answer_tokens for r in batch)):
            now += step_ms(len(batch))  # finished rows are still computed
            for request in batch:
                if step < request.answer_tokens:
                    request.end = now
    return requests


# endregion


# region: continuous
def serve_continuous(requests: list[Request], slots: int):
    """Before every step, fill each free slot from the queue."""
    queue = deque(requests)
    running = {}  # slot -> [request, tokens left to write]
    now = 0.0
    while queue or running:
        if not running:
            now = max(now, queue[0].arrival)
        for slot in range(slots):
            waiting = queue and queue[0].arrival <= now
            if slot in running or not waiting:
                continue
            request = queue.popleft()
            request.slot, request.start = slot, now
            now += prefill_ms(request.prompt_tokens)
            request.first = request.end = now
            if request.answer_tokens > 1:
                running[slot] = [request, request.answer_tokens - 1]
        if running:
            now += step_ms(len(running))
        for slot, job in list(running.items()):
            job[1] -= 1
            if job[1] == 0:
                job[0].end = now
                del running[slot]
    return requests


# endregion


# region: metrics
def summarize(requests: list[Request], slots: int) -> dict[str, float]:
    """What a dashboard shows: how long people wait, how much the server writes."""
    first = [r.time_to_first_token for r in requests]
    latency = [r.latency for r in requests]
    total = max(r.end for r in requests)
    tokens = sum(r.answer_tokens for r in requests)
    working = sum(r.end - r.start for r in requests)
    return {
        "first_median": float(np.median(first)),
        "first_p95": float(np.percentile(first, 95)),
        "latency_median": float(np.median(latency)),
        "tokens_per_second": 1000 * tokens / total,
        "slots_busy": working / (slots * total),
        "total": total,
    }


def dollars_per_million(price_per_hour: float, batch: int, busy: float = 1.0) -> float:
    """The machine costs the same whether it writes one answer or thirty-two."""
    tokens_per_hour = batch * 1000 / step_ms(batch) * 3600 * busy
    return price_per_hour / tokens_per_hour * 1_000_000


# endregion


def main() -> None:
    print(f"{MEASURED['model']} on {MEASURED['hardware']}")
    print("batch   ms/step   tokens/s each   tokens/s total   $ per million at $0.20/hour")
    for batch in (1, 2, 4, 8, 16, 32):
        ms = step_ms(batch)
        cost = dollars_per_million(0.20, batch)
        print(f"{batch:5d} {ms:9.1f} {1000 / ms:15.1f} {batch * 1000 / ms:16.1f} {cost:12.2f}")

    print("\n30 requests, 2 per second, 6 slots")
    for name, serve in (("static", serve_static), ("continuous", serve_continuous)):
        requests = make_requests(seed_everything(0), 30, per_second=2.0)
        m = summarize(serve(requests, 6), 6)
        print(
            f"{name:>11}: first token {m['first_median'] / 1000:.1f} s (median), "
            f"{m['first_p95'] / 1000:.1f} s (p95), {m['tokens_per_second']:.0f} tokens/s, "
            f"slots busy {m['slots_busy']:.0%}, done in {m['total'] / 1000:.1f} s"
        )

    print("\n3,000 requests, 8 slots, continuous batching: the closer to full, the longer the wait")
    for per_second in (1.0, 1.5, 2.0, 3.0):
        done = serve_continuous(make_requests(seed_everything(0), 3000, per_second), 8)
        m = summarize(done, 8)
        print(
            f"{per_second:.1f} per second: slots busy {m['slots_busy']:4.0%}, "
            f"first token {m['first_median'] / 1000:6.1f} s (median)"
        )


if __name__ == "__main__":
    main()
