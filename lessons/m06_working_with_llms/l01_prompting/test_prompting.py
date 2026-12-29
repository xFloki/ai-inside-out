"""Tests for the prompting lesson. Fast and offline: the model is scripted or recorded."""

from __future__ import annotations

from collections import Counter

from lessons.common.llm import ScriptedLLM
from lessons.m06_working_with_llms.l01_prompting.experiment import (
    MAX_TOKENS,
    mentioned_label,
    parse_label,
    run,
    score,
)
from lessons.m06_working_with_llms.l01_prompting.prompts import (
    DEFINITIONS,
    FORMAT,
    INSTRUCTION,
    ROLE,
    PromptParts,
    all_variants,
    build_messages,
    instruction,
)
from lessons.m06_working_with_llms.l01_prompting.tickets import EXAMPLES, LABELS, TICKETS

FULL = PromptParts(role=True, instruction=True, definitions=True, examples=True, format=True)


def test_the_dataset_is_balanced_and_examples_are_held_out():
    assert Counter(t.label for t in TICKETS) == dict.fromkeys(LABELS, 10)
    assert [e.label for e in EXAMPLES] == list(LABELS)
    assert not {e.text for e in EXAMPLES} & {t.text for t in TICKETS}


def test_the_bare_prompt_is_the_message_and_nothing_else():
    messages = build_messages(PromptParts(), "My parcel is late.")
    assert [(m.role, m.content) for m in messages] == [("user", "My parcel is late.")]


def test_the_full_prompt_has_every_part_in_order():
    system, user = build_messages(FULL, "My parcel is late.")
    assert (system.role, system.content) == ("system", ROLE)
    positions = [user.content.index(part) for part in (INSTRUCTION, DEFINITIONS, FORMAT)]
    positions.append(user.content.index(f"Message: {EXAMPLES[0].text}\nQueue: billing"))
    positions.append(user.content.index("Message: My parcel is late.\nQueue:"))
    assert positions == sorted(positions)
    assert user.content.endswith("Queue:")  # the prompt stops where the answer should start


def test_parts_switch_on_one_at_a_time():
    only_instruction = build_messages(PromptParts(instruction=True), "Hello")
    assert len(only_instruction) == 1
    assert only_instruction[0].content == f"{INSTRUCTION}\n\nMessage: Hello"
    assert build_messages(PromptParts(role=True), "Hello")[0].content == ROLE


def test_all_variants_are_the_32_combinations():
    keys = [parts.key for parts in all_variants()]
    assert len(keys) == len(set(keys)) == 32
    assert keys[0] == "bare"
    assert keys[-1] == FULL.key


def test_the_instruction_can_list_the_queues_in_another_order():
    assert instruction(("account", "billing")).endswith("message: account or billing.")
    assert INSTRUCTION.endswith("billing, shipping, technical or account.")


def test_parse_label_accepts_only_an_exact_queue_name():
    assert parse_label("billing") == "billing"
    assert parse_label(" shipping\n") == "shipping"
    assert parse_label("Billing") is None  # a program comparing strings would miss it
    assert parse_label("billing.") is None
    assert parse_label("The **billing** queue should handle this.") is None


def test_mentioned_label_reads_like_a_patient_human():
    assert mentioned_label("The **billing** queue should handle this.") == "billing"
    assert mentioned_label("Technical, not billing.") == "technical"
    assert mentioned_label("I'm sorry to hear that.") is None


def test_score_counts_usable_correct_and_mentions():
    tickets = TICKETS[:4]  # four billing messages
    outputs = ["billing", "shipping", "This is a billing question.", "Sorry about that."]
    s = score(outputs, tickets)
    assert (s.usable, s.correct, s.mentions, s.total) == (2, 1, 2, 4)


def test_run_sends_each_message_through_the_prompt():
    llm = ScriptedLLM(["billing", "account"])
    parts = PromptParts(instruction=True, format=True)
    outputs = run(llm, parts, TICKETS[:2])
    assert outputs == ["billing", "account"]
    assert len(llm.calls) == 2
    assert llm.calls[1].messages == tuple(build_messages(parts, TICKETS[1].text))
    assert llm.calls[0].options["max_tokens"] == MAX_TOKENS
