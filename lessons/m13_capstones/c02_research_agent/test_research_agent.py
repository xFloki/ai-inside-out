"""Tests for m13_capstones/c02_research_agent. Fast and offline: see lessons/AGENTS.md.

The MCP servers are real child processes. The model is a ``ScriptedLLM`` or the recording.
"""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.common.llm import INVALID_ARGUMENTS_KEY, Message, ScriptedLLM, ToolCall
from lessons.m13_capstones.c02_research_agent import export
from lessons.m13_capstones.c02_research_agent.agent import NOT_YET, REPEATED, Toolbox, research
from lessons.m13_capstones.c02_research_agent.app import DEMO_QUESTION, investigate
from lessons.m13_capstones.c02_research_agent.archive import (
    best_sentence,
    load_archive,
    resolve_id,
    search,
)
from lessons.m13_capstones.c02_research_agent.archive_server import archive_server
from lessons.m13_capstones.c02_research_agent.evaluate import (
    SYSTEMS,
    Question,
    evaluate,
    is_correct,
    load_questions,
)
from lessons.m13_capstones.c02_research_agent.mcp import Client
from lessons.m13_capstones.c02_research_agent.notebook_server import (
    notebook_server,
    quote_is_real,
)
from lessons.m13_capstones.c02_research_agent.recorded import NotRecordedError, RecordedLLM
from lessons.m13_capstones.c02_research_agent.report import (
    NOT_FOUND,
    Report,
    passage,
    write_report,
)

DOCUMENTS = load_archive()
BERNARD = "The developers call it Bernard."


def call(tool: str, **arguments: str) -> Message:
    return Message.assistant(tool_calls=[ToolCall("c", tool, arguments)])


def run_tool(server, name: str, **arguments: str) -> tuple[str, bool]:
    params = {"name": name, "arguments": arguments}
    result = server.handle({"id": 1, "method": "tools/call", "params": params})["result"]
    return result["content"][0]["text"], result["isError"]


@pytest.fixture
def servers():
    clients = [Client("archive_server"), Client("notebook_server")]
    yield clients
    for client in clients:
        client.close()


# ------------------------------------------------------------------------- the archive


def test_search_puts_rare_words_first_and_can_return_nothing():
    assert next(d.id for d, _ in search("goose Bernard", DOCUMENTS)) == "goose"
    assert search("copies sold", DOCUMENTS) == []


def test_best_sentence_is_the_one_that_shares_most_words():
    assert best_sentence("call Bernard developers", DOCUMENTS["goose"]) == BERNARD


@pytest.mark.parametrize("given", ["goose", "id: goose", "goose | wiki page, 2025-08-19"])
def test_forgiving_ids(given):
    assert resolve_id(given, DOCUMENTS) == "goose"


def test_ids_that_are_wrong_or_ambiguous_are_refused():
    with pytest.raises(ValueError, match="no document"):
        resolve_id("id: goose", DOCUMENTS, forgiving=False)
    with pytest.raises(ValueError, match="no document"):
        resolve_id("patch-1.2 or patch-1.3", DOCUMENTS)
    with pytest.raises(ValueError, match="Did you mean 'goose'"):
        resolve_id("gooses", DOCUMENTS)


def test_a_folder_without_headers_works(tmp_path):
    (tmp_path / "plan.md").write_text("The launch moves to June.\n", encoding="utf-8")
    document = load_archive(tmp_path)["plan"]
    assert (document.title, document.text) == ("plan", "The launch moves to June.")


# ------------------------------------------------------------------------- the servers


def test_notebook_only_accepts_words_that_are_in_the_document():
    notebook = notebook_server()
    assert run_tool(notebook, "save_quote", id="goose", quote="the developers  call it Bernard")[
        0
    ] == ("Saved as note 1, from goose.")
    text, failed = run_tool(notebook, "save_quote", id="goose", quote="The goose is a spy.")
    assert failed
    assert "Rejected" in text
    assert "already saved" in run_tool(notebook, "save_quote", id="goose", quote=BERNARD)[0]


def test_a_quote_needs_three_words():
    assert not quote_is_real("The goose", DOCUMENTS["goose"].text)


def test_plain_and_forgiving_results():
    assert " | " in run_tool(archive_server(plain=True), "search_archive", query="goose")[0]
    assert "id: goose\n" in run_tool(archive_server(), "search_archive", query="goose")[0]


def test_unknown_methods_get_a_protocol_error():
    assert archive_server().handle({"id": 7, "method": "tools/fly"})["error"]["code"] == -32601


def test_client_and_server_talk_over_a_pipe(servers):
    assert servers[0].request("server/discover")["capabilities"] == {"tools": {}}
    assert [t.name for t in servers[0].tools()] == ["search_archive", "read_document"]
    assert servers[1].call("save_quote", {"id": "goose", "quote": BERNARD}) == (
        "Saved as note 1, from goose.",
        False,
    )


def test_the_agent_can_use_the_official_sdk_server_instead():
    sdk, ours = Client("with_libraries"), Client("archive_server")
    try:
        assert [t.name for t in sdk.tools()] == [t.name for t in ours.tools()]
        for name, arguments in (
            ("read_document", {"id": "goose"}),
            ("search_archive", {"query": "goose Bernard"}),
        ):
            assert sdk.call(name, arguments)[0].strip() == ours.call(name, arguments)[0].strip()
        assert sdk.call("read_document", {"id": "swan"})[1]
    finally:
        sdk.close()
        ours.close()


# ---------------------------------------------------------------------------- the loop


def test_a_whole_run(servers):
    llm = ScriptedLLM(
        [
            call("search_archive", query="goose name"),
            call("read_document", id="goose"),
            call("save_quote", id="goose", quote=BERNARD),
            "DONE",
        ]
    )
    run = research(llm, Toolbox(servers), "What is the goose called?", lambda run: True)
    assert run.notes == [("goose", BERNARD)]
    assert (run.turns, run.outcome, [s.status for s in run.steps]) == (4, "done", ["ok"] * 3)


def test_the_loop_refuses_repeats_and_an_early_done(servers):
    seen = []
    llm = ScriptedLLM(
        [
            call("search_archive", query="goose"),
            call("search_archive", query="goose"),
            "DONE",
            lambda messages: seen.append(messages[-1].content) or "DONE",
            "DONE",
        ]
    )
    run = research(llm, Toolbox(servers), "?", lambda run: False)
    assert [(s.status, s.result == REPEATED) for s in run.steps] == [
        ("ok", False),
        ("repeat", True),
    ]
    assert seen == [NOT_YET]
    assert (run.sent_back, run.turns, run.outcome) == (2, 5, "done")


def test_the_loop_only_takes_the_first_call_of_a_reply(servers):
    first = ToolCall("a", "search_archive", {"query": "goose"})
    guess = ToolCall("b", "read_document", {"id": "1"})
    glued = {INVALID_ARGUMENTS_KEY: '{"name": "read_document", "arguments": {"id": "goose"}}\n{"na'}
    replies = [Message.assistant(tool_calls=[first, guess]), call("read_document", **glued), "DONE"]
    run = research(ScriptedLLM(replies), Toolbox(servers), "?", lambda run: True)
    assert [(s.tool, s.status) for s in run.steps] == [
        ("search_archive", "ok"),
        ("read_document", "ok"),
    ]
    run = research(ScriptedLLM(replies), Toolbox(servers), "?", lambda run: True, guard=False)
    assert [s.status for s in run.steps] == ["ok", "error", "error"]


def test_the_run_stops_at_the_turn_limit(servers):
    llm = ScriptedLLM([call("search_archive", query="goose")], loop=True)
    run = research(llm, Toolbox(servers), "?", lambda run: True, max_turns=3)
    assert (run.turns, run.outcome) == (3, "turn limit")


# -------------------------------------------------------------------------- the report


def test_the_writer_reads_the_paragraph_around_each_quote():
    text = passage(DOCUMENTS["interview-composer"], "The singers have forgiven me.")
    assert "swimming pool" in text
    assert "Two nights" not in text


def test_report_citations_and_empty_notebook():
    llm = ScriptedLLM(["Bernard [1], or so they say [4]."])
    assert write_report(llm, "?", [("goose", BERNARD)], DOCUMENTS).cited == [1]
    nothing = write_report(ScriptedLLM([]), "?", [], DOCUMENTS)  # no notes, no model call
    assert nothing.answer == NOT_FOUND
    assert not nothing.found


def test_scoring():
    two_facts = Question("q", "?", [["bernard"], ["tomas", "lind"]], 1)
    assert is_correct(two_facts, Report("Bernard, by Tomas Lind [1].", [1]))
    assert not is_correct(two_facts, Report("Bernard [1].", [1]))
    health = Question("q", "?", [["48,000"]], 1, wrong=["had 4,800"])
    assert is_correct(health, Report("It had 48,000 [1].", [1]))
    assert not is_correct(health, Report("It had 4,800 by mistake, not 48,000 [1].", [1]))
    no_answer = Question("q", "?", [], 0)
    assert is_correct(no_answer, Report(NOT_FOUND, []))
    assert not is_correct(no_answer, Report("Unity [1].", [1]))


# ----------------------------------------------------------------------- the recording


def test_the_demo_replays_offline():
    run, report = investigate(RecordedLLM(), DEMO_QUESTION)
    assert run.outcome == "done"
    assert "tortoise" in report.answer
    assert all(quote_is_real(quote, DOCUMENTS[id].text) for id, quote in run.notes)


def test_a_new_conversation_needs_a_live_model():
    with pytest.raises(NotRecordedError):
        investigate(RecordedLLM(), "Is the lamplighter lonely?")


@pytest.mark.parametrize("system", SYSTEMS, ids=lambda s: s.id)
def test_the_exported_scores_come_from_the_recording(system):
    exported = read_json(export.LESSON, "scores")["systems"]
    row = next(s for s in exported if s["id"] == system.id)
    some = load_questions()[::5]
    results = evaluate(system, RecordedLLM(), some)
    assert [row["results"][r.question.id]["answer"] for r in results] == [
        r.report.answer for r in results
    ]
