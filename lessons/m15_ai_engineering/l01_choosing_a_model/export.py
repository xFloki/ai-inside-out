"""Export the data that the "Choosing a model" page shows.

    uv run python -m lessons.m15_ai_engineering.l01_choosing_a_model.export

Reads the recorded runs and writes to web/public/data/m15_ai_engineering/l01_choosing_a_model/:

    models   every candidate on every message: answer, confidence, right or not, time, memory
    cascade  three small models in front of a large one, handing over 0 to 40 messages

Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m15_ai_engineering.l01_choosing_a_model.candidates import CANDIDATES, LFM
from lessons.m15_ai_engineering.l01_choosing_a_model.choosing_a_model import (
    average_ms,
    cascade,
    choose,
    read_answers,
    recorded,
    results,
)
from lessons.m15_ai_engineering.l01_choosing_a_model.messages import QUEUES, SETS

LESSON = "m15_ai_engineering/l01_choosing_a_model"
SMALL, LARGE = ("gemma-4-e2b-it", "qwen3.5-0.8b", "qwen3-1.7b"), "gemma-4-e4b-it"


def build_models(data: dict) -> dict:
    scores = {name: results(data, name) for name in SETS}
    models = []
    for i, c in enumerate(CANDIDATES):
        sets = {}
        for name, messages in SETS.items():
            answers = read_answers(data[c.id], "definitions", name)
            sets[name] = {
                "right": scores[name][i].right,
                "ms": round(scores[name][i].ms),
                "answers": [QUEUES.index(a.queue) if a.queue else -1 for a in answers],
                "confidence": [a.confidence for a in answers],
                "times": [a.ms for a in answers],
            }
            assert len(answers) == len(messages)
        models.append(
            {
                "id": c.id,
                "name": c.name,
                "maker": c.maker,
                "released": c.released,
                "license": c.license,
                "limited": c.license == LFM,
                "file_mb": data[c.id]["file_mb"],
                "memory_mb": data[c.id]["memory_mb"],
                "sets": sets,
                "with_examples": {name: results(data, name, "examples")[i].right for name in SETS},
            }
        )
    # What `choose` picks at every bar, so the page's port of it can be tested against Python.
    picks = {
        name: [(pick.model if (pick := choose(scores[name], bar)) else None) for bar in range(41)]
        for name in SETS
    }
    return {
        "queues": QUEUES,
        "messages": {
            name: [{"text": m.text, "queue": QUEUES.index(m.queue)} for m in messages]
            for name, messages in SETS.items()
        },
        "models": models,
        "picks": picks,
    }


def build_cascade(data: dict) -> dict:
    """The mixed messages through a small model first, handing over 0 to 40 messages."""
    messages = SETS["mixed"]
    large = read_answers(data[LARGE], "definitions", "mixed")
    curves = {}
    for name in SMALL:
        small = read_answers(data[name], "definitions", "mixed")
        curves[name] = []
        # Between two neighbors in the sorted list every threshold does the same, so 41 are enough.
        for threshold in [*sorted(a.confidence for a in small), 1.01]:
            answers = cascade(small, large, threshold)
            curves[name].append(
                {
                    "threshold": threshold,
                    "handed": sum(s.confidence < threshold for s in small),
                    "right": sum(
                        a.queue == m.queue for a, m in zip(answers, messages, strict=True)
                    ),
                    "ms": round(average_ms(answers)),
                }
            )
    return {"small": SMALL, "large": LARGE, "curves": curves}


def main() -> None:
    data = recorded()
    for name, content in (("models", build_models(data)), ("cascade", build_cascade(data))):
        print(f"wrote {write_json(LESSON, name, content, digits=8)}")


if __name__ == "__main__":
    main()
