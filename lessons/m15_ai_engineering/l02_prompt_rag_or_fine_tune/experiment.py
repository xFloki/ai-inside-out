"""Score the recorded answers. Instant, offline: reads ``recorded/qwen3_0_6b.json``.

    uv run python -m lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.experiment

For every method and wording it counts right answers, answers in the house format, and
wrong answers that do not decline. It also reports what each
method costs per question, what happens after the shop changes six facts, and how the
fine-tune did on questions about the world.
"""

from __future__ import annotations

import json
from statistics import median

from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.helpdesk import (
    CHANGES,
    FACTS,
    GENERAL,
    facts_after_change,
    is_right,
)
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.methods import METHODS, parse_reply
from lessons.m15_ai_engineering.l02_prompt_rag_or_fine_tune.record import RECORDED

LABELS = {
    "prompt": "prompt only",
    "whole_page": "whole page in the prompt",
    "rag": "RAG, 3 facts",
    "fine_tune": "fine-tune",
    "fine_tune_rag": "fine-tune + RAG",
    "careful_fine_tune": "careful fine-tune",
    "careful_fine_tune_rag": "careful fine-tune + RAG",
}
VARIANTS = (*METHODS, "careful_fine_tune", "careful_fine_tune_rag")


def load_recorded() -> dict:
    return json.loads(RECORDED.read_text())


# region: score
def score(rows: list[dict], facts) -> dict:
    """Count right answers, wrong ones that do not decline, and the house format, per wording."""
    by_id = {f.id: f for f in facts}
    out = {}
    for wording in ("question", "paraphrase"):
        picked = [r for r in rows if r["wording"] == wording]
        right = wrong = valid = found = 0
        for row in picked:
            fact = by_id[row["fact"]]
            reply = parse_reply(row["output"])
            ok = is_right(reply["reply"], fact.answers)
            right += ok
            wrong += not ok and not reply["declines"]
            valid += reply["valid"]
            found += fact.id in row.get("retrieved", [])
        out[wording] = {
            "n": len(picked),
            "right": right,
            "wrong": wrong,
            "format": valid,
            "found": found,
        }
    return out


# endregion


def cost(rows: list[dict]) -> dict:
    return {
        "prompt_tokens": median(r["prompt_tokens"] for r in rows),
        "seconds": round(median(r["seconds"] for r in rows), 2),
    }


def stale(rows: list[dict]) -> dict:
    """After the change: replies with the new answer, and replies still giving the old one."""
    old = {f.id: f for f in FACTS}
    new = {f.id: f for f in facts_after_change()}
    fresh = still_old = 0
    for row in rows:
        reply = parse_reply(row["output"])["reply"]
        fresh += is_right(reply, new[row["fact"]].answers)
        still_old += is_right(reply, old[row["fact"]].answers)
    return {"n": len(rows), "new": fresh, "old": still_old}


def general(rows: list[dict]) -> int:
    answers = dict(GENERAL)
    return sum(is_right(r["output"], answers[r["question"]]) for r in rows)


def shop_format(rows: list[dict]) -> int:
    """Replies to questions about the world that came back in the shop's JSON format."""
    return sum(parse_reply(r["output"])["valid"] for r in rows)


def training(run: dict, settings: dict) -> dict:
    return {
        "seconds": run["seconds"],
        "trainable": run["trainable"],
        "examples": run.get("examples", 30),
        "steps": len(run["losses"]),
        "losses": run["losses"],
        **{k: settings[k] for k in ("rank", "epochs", "lr")},
    }


def summarize(record: dict) -> dict:
    parts = record["parts"]
    methods = []
    for m in VARIANTS:
        entry = {"id": m, "label": LABELS[m], **score(parts[m], FACTS), **cost(parts[m])}
        if f"{m}_changed" in parts:
            entry["changed"] = stale(parts[f"{m}_changed"])
        methods.append(entry)
    return {
        "model": record["model"],
        "embedder": record["embedder"],
        "facts": len(FACTS),
        "changes": len(CHANGES),
        "methods": methods,
        "training": training(record["training"], record["train"]),
        "careful_training": training(record["careful_training"], record["careful"]),
        "general": {
            "n": len(GENERAL),
            "base": general(parts["general_base"]),
            "fine_tuned": general(parts["general_fine_tuned"]),
            "careful": general(parts["careful_general_fine_tuned"]),
            "shop_format": shop_format(parts["general_fine_tuned"]),
            "careful_shop_format": shop_format(parts["careful_general_fine_tuned"]),
        },
    }


def main() -> None:
    summary = summarize(load_recorded())
    print(
        f"Recorded run: {summary['model']}, {summary['facts']} facts, each asked in two wordings\n"
    )
    print(
        f"{'method':26} {'seen wording':>13} {'new wording':>12} {'wrong':>8} {'format':>7} {'tokens':>7}"
    )
    for m in summary["methods"]:
        q, p = m["question"], m["paraphrase"]
        print(
            f"{m['label']:26} {q['right']:>10}/30 {p['right']:>9}/30 {q['wrong'] + p['wrong']:>8}"
            f" {q['format'] + p['format']:>4}/60 {m['prompt_tokens']:>7}"
        )
    print("\nAfter the shop changes six facts (12 questions):")
    for m in summary["methods"]:
        if "changed" in m:
            c = m["changed"]
            print(f"  {m['label']:26} new answer {c['new']:>2}, old answer {c['old']:>2}")
    g = summary["general"]
    print(
        f"\nQuestions about the world: {g['base']}/{g['n']} before any fine-tune,"
        f" {g['fine_tuned']}/{g['n']} after the first, {g['careful']}/{g['n']} after the careful one"
    )


if __name__ == "__main__":
    main()
