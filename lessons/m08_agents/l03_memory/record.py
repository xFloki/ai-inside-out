"""Record the long task with a real model under each memory policy.

This is the slow part of the lesson (about 15 minutes on 4 CPU cores with Qwen3-1.7B), so
its result is committed as ``recordings.json`` and ``export.py`` turns that into site data.
Run it again only when the task, the policies or the model change:

    uv run python -m lessons.m08_agents.l03_memory.record
"""

from __future__ import annotations

import json
import tempfile
import time
from pathlib import Path

from lessons.common.llm import LocalLLM, Message
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l03_memory.memory import (
    REMEMBER,
    SUMMARY_HEADER,
    ContextOverflowError,
    MemoryFile,
    Session,
    clear_tool_results,
    compact,
    fitted,
    keep_everything,
    sliding_window,
)
from lessons.m08_agents.l03_memory.task import READ_FILE, SYSTEM_PROMPT, USER_TURNS, read_file

MODEL = "Qwen/Qwen3-1.7B"
WINDOW = 1024  # tokens. Tiny on purpose: the real window of this model is 32,768.
RESERVE = 124  # room kept free for the reply
RECORDINGS = Path(__file__).parent / "recordings.json"

POLICIES = {
    "keep_everything": keep_everything,
    "sliding_window": sliding_window,
    "clear_tool_results": clear_tool_results,
    "compaction": compact,
}

FIRST_VISIT = (
    "Hi, I am Ada from the Riverside school cycling club. I have 300 euros to spend, and "
    "every helmet I buy must be size S. Please remember that for my next visit."
)
SECOND_VISIT = "Hi, it is Ada again. What was my budget, and which helmet size did I need?"


def blocks(llm: LocalLLM, sent: list[Message], transcript: list[Message]) -> list[dict]:
    """What one model call was sent, as blocks with their real size in tokens.

    The size of a block is how much the prompt grows when the message is added, measured
    with the model's tokenizer. The first block is the system prompt plus the tool list.
    """
    out: list[dict] = []
    before = 0
    for index, message in enumerate(sent):
        total = llm.count_tokens(sent[: index + 1], [READ_FILE])
        tokens, before = total - before, total
        if message.role == "system":
            out.append({"kind": "system", "tokens": tokens})
            continue
        ref = next((i for i, m in enumerate(transcript) if m is message), None)
        if ref is not None:
            out.append({"kind": message.role, "ref": ref, "tokens": tokens})
        elif message.role == "tool":  # a cleared copy of a tool result
            ref = next(
                i
                for i, m in enumerate(transcript)
                if m.role == "tool" and m.tool_call_id == message.tool_call_id
            )
            out.append({"kind": "cleared", "ref": ref, "tokens": tokens})
        else:
            assert message.content.startswith(SUMMARY_HEADER)
            out.append({"kind": "summary", "text": message.content, "tokens": tokens})
    return out


def record_policy(llm: LocalLLM, name: str) -> dict:
    def size(messages) -> int:
        return llm.count_tokens(messages, [READ_FILE])

    extra = {"llm": llm} if name == "compaction" else {}
    fit = fitted(POLICIES[name], size=size, limit=WINDOW - RESERVE, **extra)
    session = Session(llm, fit, SYSTEM_PROMPT, {"read_file": (READ_FILE, read_file)})
    turns: list[dict] = []
    outcome = "finished"
    started = time.perf_counter()
    for number, text in enumerate(USER_TURNS, start=1):
        first_call = len(session.calls)
        try:
            answer = session.ask(text)
        except ContextOverflowError as error:
            outcome = "overflow"
            would_send = blocks(llm, session.context, session.transcript)
            turns.append(
                {
                    "turn": number,
                    "calls": [],
                    "overflow": {"error": str(error), "blocks": would_send},
                }
            )
            break
        turns.append({"turn": number, "answer": answer, "calls": []})
        for call in session.calls[first_call:]:
            completion = call["completion"]
            turns[-1]["calls"].append(
                {
                    "blocks": blocks(llm, call["sent"], session.transcript),
                    "inputTokens": completion.usage.input_tokens,
                    "outputTokens": completion.usage.output_tokens,
                }
            )
    return {
        "policy": name,
        "outcome": outcome,
        "seconds": round(time.perf_counter() - started, 1),
        "transcript": [m.to_dict() for m in session.transcript],
        "turns": turns,
    }


def record_visit(llm: LocalLLM, memory: MemoryFile, text: str) -> dict:
    """One short conversation that starts from whatever the memory file holds."""
    system = memory.system_prompt(SYSTEM_PROMPT)
    session = Session(
        llm, lambda context: context, system, {"remember": (REMEMBER, memory.remember)}
    )
    answer = session.ask(text)
    return {
        "system": system,
        "transcript": [m.to_dict() for m in session.transcript],
        "answer": answer,
        "memoryAfter": memory.read(),
    }


def main() -> None:
    seed_everything(0)
    llm = LocalLLM(MODEL)
    recording = {
        "model": MODEL,
        "hardware": "4 CPU cores, no GPU",
        "decoding": "greedy, thinking off",
        "window": WINDOW,
        "reserve": RESERVE,
        "runs": [],
    }
    for name in POLICIES:
        print(f"recording {name} …", flush=True)
        recording["runs"].append(record_policy(llm, name))
        RECORDINGS.write_text(json.dumps(recording, indent=2) + "\n", encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        memory = MemoryFile(Path(folder) / "memory.md")
        print("recording the two visits …", flush=True)
        recording["visits"] = {
            "withoutMemory": record_visit(llm, MemoryFile(Path(folder) / "none.md"), SECOND_VISIT),
            "first": record_visit(llm, memory, FIRST_VISIT),
            "second": record_visit(llm, memory, SECOND_VISIT),
        }
    RECORDINGS.write_text(json.dumps(recording, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {RECORDINGS}")


if __name__ == "__main__":
    main()
