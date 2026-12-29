"""Tests for the structured output lesson. Fast and offline: no model is loaded."""

from __future__ import annotations

import json

import numpy as np
import pytest

from lessons.common.seeds import make_rng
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
from lessons.m06_working_with_llms.l02_structured_output.extract import grade, parse, problems
from lessons.m06_working_with_llms.l02_structured_output.grammar import (
    TICKET_SCHEMA,
    allowed_characters,
    compile_schema,
)
from lessons.m06_working_with_llms.l02_structured_output.tickets import TICKETS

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
