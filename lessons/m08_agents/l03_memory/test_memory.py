"""Tests for m08_agents/l03_memory. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.common.llm import Message, ScriptedLLM, ToolCall
from lessons.m08_agents.l03_memory import export
from lessons.m08_agents.l03_memory.memory import (
    CLEARED,
    REMEMBER,
    SUMMARY_HEADER,
    SUMMARY_PROMPT,
    ContextOverflowError,
    MemoryFile,
    Session,
    clear_tool_results,
    compact,
    fitted,
    join,
    keep_everything,
    sliding_window,
    split_turns,
)
from lessons.m08_agents.l03_memory.task import FILES, READ_FILE, USER_TURNS, read_file


def size(messages) -> int:
    """One token per word: small numbers a person can count."""
    return sum(len(m.content.split()) for m in messages)


def conversation() -> list[Message]:
    """A system message and three turns. Each turn reads a thirty-word file."""
    context = [Message.system("be brief")]  # 2 words
    for n in (1, 2, 3):
        call = ToolCall(id=f"call_{n}", name="read_file", arguments={"path": f"f{n}"})
        context += [
            Message.user(f"question {n}"),  # 2
            Message.assistant(tool_calls=[call]),  # 0
            Message.tool(call.id, " ".join([f"data{n}"] * 30)),  # 30
            Message.assistant(f"answer {n}"),  # 2
        ]
    return context  # 2 + 3 * 34 = 104 words


# ------------------------------------------------------------------------ short-term memory


def test_turns_split_at_user_messages_and_join_back():
    context = conversation()
    head, turns = split_turns(context)
    assert [m.content for m in head] == ["be brief"]
    assert [len(turn) for turn in turns] == [4, 4, 4]
    assert all(turn[0].role == "user" for turn in turns)
    assert join(head, turns) == context


def test_keep_everything_changes_nothing():
    context = conversation()
    assert keep_everything(context, size=size, limit=10) is context


def test_sliding_window_drops_the_oldest_whole_turns():
    context = conversation()
    assert sliding_window(context, size=size, limit=104) == context  # it fits: untouched
    kept = sliding_window(context, size=size, limit=70)  # room for the system prompt + 2 turns
    assert [m.content for m in kept if m.role == "user"] == ["question 2", "question 3"]
    assert kept[0].role == "system"
    assert size(kept) == 70
    # No tool result is left without the call that asked for it.
    asked = {call.id for m in kept for call in m.tool_calls}
    assert {m.tool_call_id for m in kept if m.role == "tool"} == asked
    # The turn in progress is never dropped, even when it does not fit by itself.
    assert len(sliding_window(context, size=size, limit=5)) == 5


def test_clearing_tool_results_keeps_every_question_and_answer():
    context = conversation()
    kept = clear_tool_results(context, size=size, limit=90)
    assert [m.content for m in kept if m.role in ("user", "assistant")] == [
        m.content for m in context if m.role in ("user", "assistant")
    ]
    results = [m.content for m in kept if m.role == "tool"]
    # One cleared result is enough here: 30 words become 4, and 104 - 26 = 78 fits in 90.
    assert results == [CLEARED, context[7].content, context[11].content]
    assert size(kept) == 78
    assert len(context[3].content.split()) == 30  # the caller's messages are not modified
    # With less room the next oldest goes too, but never the result of the turn in progress.
    tight = clear_tool_results(context, size=size, limit=10)
    assert [m.content for m in tight if m.role == "tool"] == [CLEARED, CLEARED, context[11].content]


def test_compaction_replaces_old_turns_with_a_summary_from_the_model():
    context = conversation()
    llm = ScriptedLLM(["- the user asked two questions"])
    assert compact(context, size=size, limit=104, llm=llm) is context  # fits: no model call
    assert llm.calls == []
    kept = compact(context, size=size, limit=70, llm=llm)
    assert [m.role for m in kept] == ["system", "user", "user", "assistant", "tool", "assistant"]
    assert kept[1].content == f"{SUMMARY_HEADER}\n- the user asked two questions"
    assert kept[2:] == context[9:]  # the turn in progress, untouched
    # The summarizer was sent the old turns as text, under the summary prompt.
    sent = llm.calls[0].messages
    assert sent[0].content == SUMMARY_PROMPT
    assert "User: question 1" in sent[1].content
    assert "Tool result: data2" in sent[1].content
    assert "question 3" not in sent[1].content


def test_a_context_that_still_does_not_fit_is_an_error():
    context = conversation()
    assert fitted(sliding_window, size=size, limit=70)(context) == sliding_window(
        context, size=size, limit=70
    )
    with pytest.raises(ContextOverflowError, match="104 tokens do not fit in 70"):
        fitted(keep_everything, size=size, limit=70)(context)
    with pytest.raises(ContextOverflowError):
        fitted(sliding_window, size=size, limit=5)(context)  # one turn is already too big


# ------------------------------------------------------------------------------ the session


def scripted(paths: list[str]) -> ScriptedLLM:
    replies: list = []
    for n, path in enumerate(paths, start=1):
        call = ToolCall(id=f"call_{n}", name="read_file", arguments={"path": path})
        replies += [Message.assistant(tool_calls=[call]), f"answer {n}"]
    return ScriptedLLM(replies)


def test_session_keeps_the_whole_transcript_while_the_context_shrinks():
    llm = scripted(["prices.json", "orders/march.csv", "nothing.txt"])
    fit = fitted(sliding_window, size=size, limit=80)
    session = Session(llm, fit, "be brief", {"read_file": (READ_FILE, read_file)})
    answers = [session.ask(text) for text in USER_TURNS[:3]]
    assert answers == ["answer 1", "answer 2", "answer 3"]
    assert [m.role for m in session.transcript] == ["user", "assistant", "tool", "assistant"] * 3
    assert session.transcript[2].content == FILES["prices.json"]
    assert session.transcript[10].content.startswith("Error: no file named 'nothing.txt'")
    # The model was called twice per turn, and never saw more than the limit.
    assert len(llm.calls) == len(session.calls) == 6
    assert all(size(call["sent"]) <= 80 for call in session.calls)
    # By the last call the first user message was gone from what the model saw.
    assert USER_TURNS[0] in [m.content for m in session.calls[0]["sent"]]
    assert USER_TURNS[0] not in [m.content for m in session.calls[-1]["sent"]]


def test_unknown_tools_and_bad_arguments_come_back_as_text():
    session = Session(ScriptedLLM([]), lambda c: c, "s", {"read_file": (READ_FILE, read_file)})
    assert "unknown tool" in session.run_tool(ToolCall(id="1", name="rm", arguments={}))
    bad = session.run_tool(ToolCall(id="2", name="read_file", arguments={"file": "x"}))
    assert bad.startswith("Error:")


# ------------------------------------------------------------------------- long-term memory


def test_memory_file_carries_a_note_into_the_next_session(tmp_path):
    memory = MemoryFile(tmp_path / "memory.md")
    assert memory.read() == ""
    assert memory.system_prompt("base") == "base"  # nothing remembered yet

    # First session: the model decides to save a note.
    save = ToolCall(id="call_1", name="remember", arguments={"note": "Ada's budget is 300 euros."})
    first = Session(
        ScriptedLLM([Message.assistant(tool_calls=[save]), "Noted."]),
        lambda context: context,
        memory.system_prompt("base"),
        {"remember": (REMEMBER, memory.remember)},
    )
    assert first.ask("I have 300 euros. Remember that.") == "Noted."
    assert first.transcript[2].content == "Saved."
    assert (tmp_path / "memory.md").read_text() == "- Ada's budget is 300 euros.\n"

    # Second session: a new context that starts with the note in its system prompt.
    llm = ScriptedLLM(["300 euros."])
    second = Session(llm, lambda context: context, memory.system_prompt("base"))
    second.ask("What was my budget?")
    assert "- Ada's budget is 300 euros." in llm.calls[0].messages[0].content
    assert len(llm.calls[0].messages) == 2  # nothing else came along from the first session


# ------------------------------------------------------------------------- recording, export


def test_recording_matches_the_code():
    recording = export.load_recording()
    export.check_recording(recording)
    assert set(recording["visits"]) == {"withoutMemory", "first", "second"}


def test_verdicts_follow_from_the_last_answer():
    assert export.remembers("Your budget was 300 euros and you need size S helmets.") == {
        "budget": True,
        "size": True,
    }
    assert export.remembers("Your budget was $100.") == {"budget": False, "size": False}
    assert export.remembers("Sizes were not mentioned.")["size"] is False


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "context.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    data = read_json(export.LESSON, "context")
    runs = {run["id"]: run for run in data["runs"]}
    assert list(runs) == ["keep_everything", "sliding_window", "clear_tool_results", "compaction"]
    assert runs["keep_everything"]["verdict"] == "failed"
    assert runs["keep_everything"]["overflow"]["tokens"] > data["limit"]
    # Seven calls were sent before the eighth did not fit. Every policy sent the same
    # first seven, because no policy acts until the limit is reached.
    sent = [[call["inputTokens"] for call in run["calls"]] for run in data["runs"]]
    assert len(sent[0]) == 7
    assert all(tokens[:7] == sent[0] for tokens in sent)
    assert runs["sliding_window"]["verdict"] == "forgot"
    assert runs["clear_tool_results"]["verdict"] == "remembered"
    assert runs["compaction"]["verdict"] == "remembered"
    assert runs["compaction"]["summaryCalls"] >= 1
    assert data["visits"]["second"]["remembers"] == {"budget": True, "size": True}
    assert data["visits"]["withoutMemory"]["remembers"] == {"budget": False, "size": False}
