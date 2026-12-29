"""Export the data that the "Memory" page shows.

    uv run python -m lessons.m08_agents.l03_memory.export

Writes to web/public/data/m08_agents/l03_memory/. Running it twice gives identical files.

The runs come from ``recordings.json`` (see ``record.py``). This script does not load a
model. It checks the recording against today's code (every tool result, every block of
every context) and refuses to export if they disagree.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l03_memory.memory import CLEARED, REMEMBER, SUMMARY_HEADER, SUMMARY_PROMPT
from lessons.m08_agents.l03_memory.task import (
    FACTS,
    READ_FILE,
    SYSTEM_PROMPT,
    USER_TURNS,
    read_file,
)

LESSON = "m08_agents/l03_memory"
SEED = 0
RECORDINGS = Path(__file__).with_name("recordings.json")

#: Title of each policy and what its run shows.
NOTES = {
    "keep_everything": (
        "Keep everything",
        "Nothing is forgotten, and the conversation ends the moment it no longer fits.",
    ),
    "sliding_window": (
        "Sliding window",
        "The oldest turns fall out. The budget and the size were in the first one.",
    ),
    "clear_tool_results": (
        "Clear old tool results",
        "File contents are blanked, questions and answers stay. The first message survives.",
    ),
    "compaction": (
        "Compaction",
        "The model writes a summary that replaces the old turns. One extra call each time.",
    ),
}


def load_recording() -> dict[str, Any]:
    return json.loads(RECORDINGS.read_text(encoding="utf-8"))


def remembers(answer: str) -> dict[str, bool]:
    """Does the last answer contain the two facts from the first message?"""
    return {
        "budget": FACTS["budget"] in answer,
        "size": re.search(r"\b(size S|S[- ]size|small)\b", answer) is not None,
    }


def check_recording(recording: dict[str, Any]) -> None:
    """Fail loudly if the recording no longer matches the task and the tools."""
    assert [run["policy"] for run in recording["runs"]] == list(NOTES)
    for run in recording["runs"]:
        transcript = run["transcript"]
        users = [m["content"] for m in transcript if m["role"] == "user"]
        assert users == list(USER_TURNS[: len(users)]), f"{run['policy']}: user turns changed"
        calls = {
            call["id"]: call for message in transcript for call in message.get("tool_calls", [])
        }
        for message in transcript:
            if message["role"] == "tool":
                call = calls[message["tool_call_id"]]
                expected = read_file(**call["arguments"]) if call["name"] == "read_file" else None
                assert message["content"] == expected, f"{run['policy']}: tool result changed"
        for turn in run["turns"]:
            for call in turn["calls"]:
                kinds = [block["kind"] for block in call["blocks"]]
                assert kinds[0] == "system"
                assert kinds.count("system") == 1
                assert sum(block["tokens"] for block in call["blocks"]) == call["inputTokens"]
                assert call["inputTokens"] <= recording["window"] - recording["reserve"]
                for block in call["blocks"]:
                    if "ref" in block:
                        role = transcript[block["ref"]]["role"]
                        assert role == ("tool" if block["kind"] == "cleared" else block["kind"])
                    if block["kind"] == "summary":
                        assert block["text"].startswith(SUMMARY_HEADER)


def to_messages(transcript: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The transcript in the shape the page draws: one entry per message, with its turn."""
    out: list[dict[str, Any]] = []
    turn = 0
    for message in transcript:
        turn += message["role"] == "user"
        entry: dict[str, Any] = {"role": message["role"], "turn": turn, "text": message["content"]}
        if message.get("tool_calls"):
            call = message["tool_calls"][0]
            entry["text"] = f"{call['name']}({json.dumps(call['arguments'])})"
            entry["role"] = "call"
        out.append(entry)
    return out


def calls_before_overflow(turn: dict[str, Any]) -> list[dict[str, Any]]:
    """The calls of the last turn that were sent before the one that did not fit.

    The first recording did not keep them (``record.py`` does now). They follow from the
    context that overflowed: every assistant message of the turn in progress was the reply
    to a call that was sent exactly the blocks before it.
    """
    if turn["calls"]:
        return turn["calls"]
    blocks = turn["overflow"]["blocks"]
    start = max(index for index, block in enumerate(blocks) if block["kind"] == "user")
    return [
        {"blocks": blocks[:index], "inputTokens": sum(b["tokens"] for b in blocks[:index])}
        for index in range(start + 1, len(blocks))
        if blocks[index]["kind"] == "assistant"
    ]


def to_run(run: dict[str, Any]) -> dict[str, Any]:
    title, takeaway = NOTES[run["policy"]]
    calls: list[dict[str, Any]] = []
    overflow = None
    for turn in run["turns"]:
        sent = calls_before_overflow(turn) if "overflow" in turn else turn["calls"]
        for call in sent:
            calls.append({"turn": turn["turn"], **call})
        if "overflow" in turn:
            blocks = turn["overflow"]["blocks"]
            overflow = {
                "turn": turn["turn"],
                "blocks": blocks,
                "tokens": sum(block["tokens"] for block in blocks),
            }
    answer = run["turns"][-1].get("answer", "")
    kept = remembers(answer)
    if run["outcome"] == "overflow":
        verdict = "failed"
    else:
        verdict = "remembered" if all(kept.values()) else "forgot"
    return {
        "id": run["policy"],
        "title": title,
        "takeaway": takeaway,
        "outcome": run["outcome"],
        "verdict": verdict,
        "remembers": kept,
        "finalAnswer": answer,
        "seconds": run["seconds"],
        "summaryCalls": len(
            {
                block["text"]
                for call in calls
                for block in call["blocks"]
                if block["kind"] == "summary"
            }
        ),
        "messages": to_messages(run["transcript"]),
        "calls": calls,
        "overflow": overflow,
    }


def to_visit(visit: dict[str, Any]) -> dict[str, Any]:
    return {
        "system": visit["system"],
        "messages": to_messages(visit["transcript"]),
        "answer": visit["answer"],
        "memoryAfter": visit["memoryAfter"],
        "remembers": remembers(visit["answer"]),
    }


def build() -> dict[str, Any]:
    """Compute everything the page needs. Separate from writing, so tests can call it."""
    seed_everything(SEED)
    recording = load_recording()
    check_recording(recording)
    return {
        "model": recording["model"],
        "hardware": recording["hardware"],
        "decoding": recording["decoding"],
        "window": recording["window"],
        "reserve": recording["reserve"],
        "limit": recording["window"] - recording["reserve"],
        "system": SYSTEM_PROMPT,
        "summaryPrompt": SUMMARY_PROMPT,
        "clearedText": CLEARED,
        "tools": [READ_FILE.name, REMEMBER.name],
        "userTurns": list(USER_TURNS),
        "facts": FACTS,
        "runs": [to_run(run) for run in recording["runs"]],
        "visits": {name: to_visit(visit) for name, visit in recording["visits"].items()},
    }


def main() -> None:
    path = write_json(LESSON, "context", build(), seed=SEED)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
