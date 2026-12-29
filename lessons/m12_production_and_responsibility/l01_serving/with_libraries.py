"""Measure any server that speaks the OpenAI protocol: vLLM, Ollama, llama.cpp or a hosted one.

Start a server first, for example `vllm serve HuggingFaceTB/SmolLM2-135M-Instruct` or `ollama serve`, then:

    uv run python -m lessons.m12_production_and_responsibility.l01_serving.with_libraries \
        --url http://localhost:8000/v1 --model HuggingFaceTB/SmolLM2-135M-Instruct
"""

from __future__ import annotations

import argparse
import time


# region: client
def time_stream(client, model: str, prompt: str, clock=time.perf_counter):
    """The silence before the first token, and the pace after it."""
    start = clock()
    stream = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        stream=True,
    )
    times = []
    for chunk in stream:
        if chunk.choices and chunk.choices[0].delta.content:
            times.append(clock())
    writing = times[-1] - times[0]
    return {
        "first_token": times[0] - start,
        "latency": times[-1] - start,
        "pieces_per_second": (len(times) - 1) / writing if writing else 0.0,
    }


# endregion


def main() -> None:
    from openai import OpenAI

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:11434/v1")
    parser.add_argument("--model", default="smollm2:1.7b")
    parser.add_argument("--prompt", default="Greet a traveler, as a grumpy blacksmith.")
    args = parser.parse_args()
    client = OpenAI(base_url=args.url, api_key="not-needed")
    for name, value in time_stream(client, args.model, args.prompt).items():
        print(f"{name:>18}: {value:.2f}")


if __name__ == "__main__":
    main()
