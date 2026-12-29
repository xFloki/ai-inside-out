"""Tests for the prompting lesson. Fast and offline: the model is scripted or recorded."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from lessons.common.export import read_json
from lessons.common.llm import ScriptedLLM
from lessons.m06_working_with_llms.l01_prompting import experiment, export
from lessons.m06_working_with_llms.l01_prompting.controls import CONTROLS, EMPTY, build_control
from lessons.m06_working_with_llms.l01_prompting.experiment import (
    MAX_TOKENS,
    load_recorded,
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
from lessons.m06_working_with_llms.l01_prompting.with_libraries import FULL, as_model_input, route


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


def test_the_recorded_run_has_the_scores_the_page_quotes():
    recorded = load_recorded()
    expected = {  # prompt -> (usable, correct)
        "bare": (0, 0),
        "instruction": (0, 0),
        "examples+format": (30, 23),
        "instruction+format": (40, 13),
        "instruction+examples+format": (39, 33),
        "instruction+definitions+format": (40, 37),
        FULL.key: (40, 38),
    }
    for key, numbers in expected.items():
        s = score([row["output"] for row in recorded["variants"][key]["rows"]])
        assert (s.usable, s.correct) == numbers, key


def test_the_export_is_what_is_on_disk():
    for name, build in (("grid", export.build_grid), ("label_order", export.build_label_order)):
        on_disk = read_json(export.LESSON, name)
        on_disk = on_disk.get("data", on_disk)
        assert json.loads(json.dumps(build())) == on_disk


class FakeTokenizer:
    """The chat template of Qwen models, written out."""

    def apply_chat_template(self, messages, *, tokenize, add_generation_prompt, enable_thinking):
        assert tokenize is False
        assert enable_thinking is False
        text = "".join(f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in messages)
        return text + "<|im_start|>assistant\n" * add_generation_prompt


def test_the_chat_template_ends_where_the_answer_starts():
    text = as_model_input(FakeTokenizer(), build_messages(FULL, "Hello"))
    assert text.startswith(f"<|im_start|>system\n{ROLE}")
    assert text.endswith("Queue:<|im_end|>\n<|im_start|>assistant\n")


def test_route_returns_the_queue_name():
    assert route(ScriptedLLM([" shipping\n"]), "My parcel is late.") == "shipping"


def test_the_readme_shows_the_real_output_of_the_demo(capsys, monkeypatch):
    monkeypatch.delenv("AIO_LLM", raising=False)
    experiment.main()
    readme = (Path(__file__).parent / "README.md").read_text(encoding="utf-8")
    assert capsys.readouterr().out.strip() in readme


def test_the_model_is_sure_of_its_wrong_answers():
    rows = load_recorded()["variants"]["instruction+format"]["rows"]
    wrong = [
        row for row, t in zip(rows, TICKETS, strict=True) if parse_label(row["output"]) != t.label
    ]
    assert len(wrong) == 27
    assert sum(row["first_tokens"][0]["p"] > 0.9 for row in wrong) == 25


def test_the_controls_have_the_scores_the_page_quotes():
    runs = load_recorded()["controls"]
    assert set(runs) == set(CONTROLS)
    right = {
        name: score([row["output"] for row in run["rows"]]).correct for name, run in runs.items()
    }
    assert right == {
        "empty lines": 34,
        "empty lines, billing last": 21,
        "definitions, billing last": 40,
        "four billing examples": 30,
    }


def test_a_control_only_replaces_the_definitions():
    normal = build_messages(PromptParts(instruction=True, definitions=True, format=True), "Hi")
    control = build_control("empty lines", "Hi")
    assert control[0].content == normal[0].content.replace(DEFINITIONS, EMPTY)
