"""Tests for the structured output lesson. Fast and offline: no model is loaded."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lessons.common.export import read_json
from lessons.common.seeds import make_rng
from lessons.m06_working_with_llms.l02_structured_output import export, extract
from lessons.m06_working_with_llms.l02_structured_output.constrain import (
    TOY_SCHEMA,
    TOY_VOCAB,
    ToyModel,
    allowed_tokens,
    constrained_decode,
    free_decode,
    softmax,
    text_of,
)
from lessons.m06_working_with_llms.l02_structured_output.extract import (
    count,
    grade,
    load_recorded,
    parse,
    problems,
)
from lessons.m06_working_with_llms.l02_structured_output.grammar import (
    TICKET_SCHEMA,
    allowed_characters,
    compile_schema,
)
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS
from lessons.m06_working_with_llms.l02_structured_output.with_libraries import (
    SupportTicket,
    extract_ticket,
)

VALID = '{"queue": "billing", "urgent": false, "order_id": 48213, "summary": "Charged twice"}'


def test_the_machine_accepts_valid_tickets_and_only_those():
    machine = compile_schema(TICKET_SCHEMA)
    assert machine.accepts(VALID)
    assert machine.accepts(VALID.replace("48213", "null"))
    assert machine.accepts(VALID.replace("48213", "0"))
    for broken in (
        VALID.replace("billing", "returns"),  # not in the enum
        VALID.replace("false", '"no"'),  # a string where a boolean belongs
        VALID.replace("48213", '"48213"'),  # a string where an integer belongs
        VALID.replace("48213", "048213"),  # leading zero
        VALID[:-1],  # not finished
        VALID + "\n",  # something after the end
        "Sure! " + VALID,  # chatter before the JSON
    ):
        assert not machine.accepts(broken), broken


def test_everything_the_machine_accepts_is_json_that_fits_the_schema():
    """Walk the machine at random: whatever it lets through must parse and validate."""
    machine = compile_schema(TICKET_SCHEMA)
    rng = make_rng(0)
    alphabet = 'abcdefghijklmnopqrstuvwxyz0123456789 ,:{}"_ABC.-'
    for _ in range(25):
        state, text = machine.start, ""
        while state != machine.accept:
            options = [c for c in alphabet if machine.step(state, c) is not None]
            # prefer closing a free string so the walk ends
            char = '"' if '"' in options and rng.random() < 0.3 else str(rng.choice(options))
            state, text = machine.step(state, char), text + char
        assert problems(json.loads(text)) == []


def _one_field(rule: dict) -> tuple:
    """A machine for ``{"x": <rule>}`` and the state where the value begins."""
    machine = compile_schema({"type": "object", "properties": {"x": rule}})
    return machine, machine.walk(machine.start, '{"x": ')


def test_free_strings_stop_at_max_length():
    machine, _ = _one_field({"type": "string", "maxLength": 3})
    assert machine.accepts('{"x": "abc"}')
    assert machine.accepts('{"x": ""}')
    assert not machine.accepts('{"x": "abcd"}')
    assert not machine.accepts('{"x": "a\\"b"}')  # no escapes in this small machine


def test_a_union_offers_the_first_character_of_each_kind():
    machine, value = _one_field({"type": ["integer", "null"]})
    assert allowed_characters(machine, value) == "0123456789n"
    assert machine.accepts('{"x": null}')
    assert machine.accepts('{"x": 907}')
    assert not machine.accepts('{"x": nul}')
    with pytest.raises(ValueError, match="must be an object"):
        compile_schema({"type": "integer"})


def test_allowed_tokens_walks_whole_tokens():
    machine = compile_schema(TOY_SCHEMA)

    def allowed(state):
        return {TOY_VOCAB[i] for i in np.flatnonzero(allowed_tokens(machine, state, TOY_VOCAB))}

    assert allowed(machine.start) == {"{"}
    after_key = machine.walk(machine.start, '{"urgent')
    assert allowed(after_key) == {'"', '":'}  # a token may cover one grammar step or two
    before_value = machine.walk(machine.start, '{"urgent": ')
    assert allowed(before_value) == {"true", "false"}


def test_softmax_gives_zero_to_minus_infinity():
    probs = softmax(np.array([0.0, -np.inf, 0.0]))
    np.testing.assert_allclose(probs, [0.5, 0.0, 0.5])


def test_toy_model_without_grammar_is_chatty():
    model = ToyModel()
    probs = softmax(model.logits([]))
    assert TOY_VOCAB[int(np.argmax(probs))] == "Sure"
    # The numbers the page quotes for the first step.
    assert probs[TOY_VOCAB.index("Sure")] == pytest.approx(0.620, abs=0.001)
    assert probs[TOY_VOCAB.index("{")] == pytest.approx(0.228, abs=0.001)
    free = free_decode(model, [], stop_id=TOY_VOCAB.index("}"), max_tokens=8)
    assert "".join(TOY_VOCAB[i] for i in free).startswith("Sure!")


def test_constrained_decoding_on_the_toy_model():
    model, machine = ToyModel(), compile_schema(TOY_SCHEMA)
    steps = constrained_decode(model, machine, [])
    assert text_of(steps, TOY_VOCAB) == '{"urgent": true}'
    first = steps[0]
    assert first.kept_mass == pytest.approx(0.228, abs=0.001)  # the grammar overruled 77%
    assert first.constrained_probs[first.token_id] == pytest.approx(1.0)
    choice = steps[-2]  # true or false: the model still decides
    kept = {TOY_VOCAB[i]: p for i, p in enumerate(choice.constrained_probs) if p > 0}
    assert set(kept) == {"true", "false"}
    assert kept["true"] == pytest.approx(0.622, abs=0.001)
    for step in steps:
        assert step.constrained_probs.sum() == pytest.approx(1.0)
        assert step.constrained_probs[~step.mask].sum() == 0.0


def test_sampling_never_leaves_the_grammar():
    model, machine = ToyModel(), compile_schema(TOY_SCHEMA)
    rng = make_rng(0)
    seen = set()
    for _ in range(40):
        steps = constrained_decode(model, machine, [], temperature=1.5, rng=rng)
        text = text_of(steps, TOY_VOCAB)
        assert machine.accepts(text)
        seen.add(json.loads(text)["urgent"])
    assert seen == {True, False}  # the grammar fixes the form, not the answer


def test_parse_and_problems():
    assert parse("Sure! Here is the ticket") is None
    assert parse("```json\n" + VALID + "\n```") is None  # a code fence is not JSON
    assert parse("[1, 2]") is None
    ticket = parse(VALID)
    assert ticket is not None
    assert problems(ticket) == []
    assert problems({**ticket, "queue": "returns"}) == [
        "queue: 'returns' is not one of the allowed values"
    ]
    assert problems({**ticket, "order_id": "48213"}) == ["order_id: '48213' is not integer or null"]
    assert problems({**ticket, "urgent": 0}) == ["urgent: 0 is not boolean"]
    assert "missing key 'summary'" in problems({k: v for k, v in ticket.items() if k != "summary"})
    assert problems({**ticket, "note": "x"}) == ["unexpected key 'note'"]


def test_grade_separates_form_from_content():
    wrong_queue = VALID.replace("billing", "shipping")
    grades = grade(wrong_queue, TICKETS[0])
    assert grades == {
        "parses": True,
        "valid": True,
        "queue": False,
        "urgent": True,
        "order_id": True,
    }
    assert not any(grade("not json", TICKETS[0]).values())


def test_the_recorded_run_has_the_counts_the_page_quotes():
    runs = load_recorded()["runs"]
    keys = ("parses", "valid", "queue", "urgent", "order_id")
    expected = {
        ("told", "free"): (24, 21, 24, 7, 24),
        ("told", "constrained"): (24, 24, 24, 7, 24),
        ("not_told", "free"): (0, 0, 0, 0, 0),
        ("not_told", "constrained"): (24, 24, 19, 15, 20),
    }
    for (run, mode), numbers in expected.items():
        counts = count(runs[run], mode)
        assert tuple(counts[key] for key in keys) == numbers, (run, mode)


def test_the_recorded_masks_follow_the_grammar():
    """Replay every recorded token through the machine: each one had to be allowed."""
    recorded = load_recorded()
    machine = compile_schema(TICKET_SCHEMA)
    assert len(machine.edges) == recorded["states"]
    for rows in recorded["runs"].values():
        for row in rows:
            state = machine.start
            for step in row["constrained"]["steps"]:
                for wanted in step["wanted"]:
                    if wanted["token"]:
                        assert wanted["ok"] == (machine.walk(state, wanted["token"]) is not None)
                state = machine.walk(state, step["picked"])
            assert state == machine.accept


def test_the_export_is_what_is_on_disk():
    for name in ("decoding", "results", "toy"):
        on_disk = read_json(export.LESSON, name)
        on_disk = on_disk.get("data", on_disk)
        assert json.loads(json.dumps(getattr(export, f"build_{name}")())) == on_disk


def test_the_provider_call_only_trusts_a_finished_answer():
    ticket = SupportTicket(queue="account", urgent=True, order_id=None, summary="Stranger")

    def client(stop_reason):
        def parse_call(**request):
            assert request["output_format"] is SupportTicket
            return SimpleNamespace(stop_reason=stop_reason, parsed_output=ticket)

        return SimpleNamespace(messages=SimpleNamespace(parse=parse_call))

    assert extract_ticket(client("end_turn"), "Help") == ticket
    assert extract_ticket(client("max_tokens"), "Help") is None
    assert extract_ticket(client("refusal"), "Help") is None


def test_the_readme_shows_the_real_output_of_the_demo(capsys):
    extract.main()
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    assert capsys.readouterr().out.strip() in readme
