"""Tests for the shared helpers. They also serve as usage examples."""

from __future__ import annotations

import json
import socket

import numpy as np
import pytest

from lessons.common import data, export, seeds
from lessons.common.llm import (
    Completion,
    Message,
    ScriptedLLM,
    ScriptExhaustedError,
    ToolCall,
    ToolSpec,
    get_llm,
)

LESSON = "m99_test/l01_example"


# ----------------------------------------------------------------------------- seeds


def test_seed_everything_is_reproducible():
    first = seeds.seed_everything(7).normal(size=5)
    second = seeds.seed_everything(7).normal(size=5)
    assert np.array_equal(first, second)
    assert not np.array_equal(first, seeds.seed_everything(8).normal(size=5))


def test_seed_everything_seeds_torch():
    import torch

    seeds.seed_everything(3)
    a = torch.rand(4)
    seeds.seed_everything(3)
    assert torch.equal(a, torch.rand(4))


# ------------------------------------------------------------------------------ data


def test_lesson_ids():
    assert data.validate_lesson_id("m04_transformer/l05_build_a_gpt")
    assert data.validate_lesson_id("m13_capstones/c01_chat_with_your_documents")
    for bad in [
        "transformer/gpt",
        "m4_x/l1_y",
        "m04_transformer",
        "m04_Transformer/l05_x",
        "../etc",
    ]:
        with pytest.raises(ValueError, match="Invalid lesson id"):
            data.validate_lesson_id(bad)


def test_lesson_id_of_file():
    file = data.repo_root() / "lessons" / "m04_transformer" / "l05_build_a_gpt" / "model.py"
    assert data.lesson_id_of(file) == "m04_transformer/l05_build_a_gpt"
    with pytest.raises(ValueError, match="not inside a lesson folder"):
        data.lesson_id_of(__file__)


@pytest.mark.parametrize("name", data.TOY_2D_DATASETS)
def test_toy_2d(name):
    X, y = data.toy_2d(name, 120, seed=1)
    assert X.shape == (120, 2)
    assert X.dtype == np.float32
    assert y.shape == (120,)
    assert set(np.unique(y)) == {0, 1}
    assert np.abs(X).max() < 2.0
    X2, y2 = data.toy_2d(name, 120, seed=1)
    assert np.array_equal(X, X2)
    assert np.array_equal(y, y2)


def test_fetch_uses_cache_and_checks_hash(tmp_path, monkeypatch):
    monkeypatch.setenv("AIO_CACHE_DIR", str(tmp_path))
    (tmp_path / "file.txt").write_text("hello")
    good = "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"
    # Already cached, so no network is needed (and the network is blocked in tests).
    assert (
        data.fetch("https://example.invalid/file.txt", "file.txt", sha256=good).read_text()
        == "hello"
    )
    with pytest.raises(RuntimeError, match="Checksum mismatch"):
        data.fetch("https://example.invalid/file.txt", "file.txt", sha256="0" * 64)


def test_network_is_blocked_in_tests():
    with socket.socket() as s, pytest.raises(RuntimeError, match="Tests must run offline"):
        s.connect(("203.0.113.1", 80))


# ---------------------------------------------------------------------------- export


def test_write_json_roundtrip_and_determinism(tmp_data_dir):
    payload = {"loss": np.array([1.0, 0.123456789, np.nan]), "step": np.int64(3), "ok": np.True_}
    path = export.write_json(LESSON, "curve", payload, seed=0)
    assert path == tmp_data_dir / LESSON / "curve.json"
    first = path.read_bytes()
    document = json.loads(first)
    assert document["meta"]["lesson"] == LESSON
    assert document["meta"]["seed"] == 0
    assert document["data"] == {"loss": [1.0, 0.12346, None], "step": 3, "ok": True}
    assert export.read_json(LESSON, "curve") == document["data"]
    export.write_json(LESSON, "curve", payload, seed=0)
    assert path.read_bytes() == first


def test_write_tensors_roundtrip(tmp_data_dir):
    rng = seeds.make_rng(0)
    tensors = {"w": rng.normal(size=(3, 5)), "b": rng.normal(size=(5,)), "scalar": np.float64(2.5)}
    manifest_path = export.write_tensors(LESSON, "weights", tensors, seed=0)
    manifest = json.loads(manifest_path.read_text())
    assert manifest["file"] == "weights.bin"
    assert manifest["tensors"]["w"] == {
        "dtype": "float32",
        "shape": [3, 5],
        "offset": 0,
        "byteLength": 60,
    }
    assert all(entry["offset"] % 4 == 0 for entry in manifest["tensors"].values())
    back = export.read_tensors(LESSON, "weights")
    assert np.allclose(back["w"], tensors["w"].astype(np.float32))
    assert back["scalar"].shape == ()
    assert float(back["scalar"]) == 2.5


def test_write_tensors_int8_is_padded(tmp_data_dir):
    export.write_tensors(LESSON, "q", {"a": np.arange(5), "b": np.arange(3)}, dtype="int8")
    back = export.read_tensors(LESSON, "q")
    assert back["a"].tolist() == [0, 1, 2, 3, 4]
    assert back["b"].tolist() == [0, 1, 2]
    assert (tmp_data_dir / LESSON / "q.bin").stat().st_size == 12


def test_export_budget(tmp_data_dir):
    too_big = np.zeros(export.MAX_FILE_BYTES // 4 + 1, dtype=np.float32)
    with pytest.raises(export.ExportBudgetError, match="budget"):
        export.write_tensors(LESSON, "big", {"x": too_big})


def test_export_rejects_bad_names_and_types(tmp_data_dir):
    with pytest.raises(ValueError, match="Invalid data name"):
        export.write_json(LESSON, "nested/name", {})
    with pytest.raises(TypeError, match="Cannot export"):
        export.write_json(LESSON, "bad", {"x": object()})


# ------------------------------------------------------------------------------- llm


def test_scripted_llm_replies_in_order():
    llm = ScriptedLLM(["one", "two"])
    assert llm.complete("first", system="be brief") == "one"
    assert llm.chat([Message.user("second")]).text == "two"
    assert [m.role for m in llm.calls[0].messages] == ["system", "user"]
    with pytest.raises(ScriptExhaustedError):
        llm.complete("third")


def test_scripted_llm_tool_calls():
    search = ToolSpec(
        "search", "Look something up.", {"type": "object", "properties": {"q": {"type": "string"}}}
    )
    llm = ScriptedLLM(
        [
            Message.assistant(
                tool_calls=[ToolCall("call_1", "search", {"q": "capital of France"})]
            ),
            lambda messages: f"The tool said: {messages[-1].content}",
        ]
    )
    history = [Message.user("What is the capital of France?")]
    first = llm.chat(history, tools=[search])
    assert first.stop_reason == "tool_use"
    assert first.tool_calls[0].arguments == {"q": "capital of France"}
    history += [first.message, Message.tool("call_1", "Paris")]
    second = llm.chat(history, tools=[search])
    assert second.stop_reason == "end"
    assert second.text == "The tool said: Paris"
    assert second.usage.input_tokens > 0


def test_scripted_llm_rejects_unknown_tool():
    llm = ScriptedLLM([Message.assistant(tool_calls=[ToolCall("c", "missing", {})])])
    with pytest.raises(ValueError, match="calls tool 'missing'"):
        llm.chat([Message.user("hi")])


def test_scripted_llm_rules_default_and_loop():
    llm = ScriptedLLM(rules={"France": "Paris."}, default="I don't know.")
    assert llm.complete("Capital of France?") == "Paris."
    assert llm.complete("Capital of Spain?") == "I don't know."
    looping = ScriptedLLM(["a", "b"], loop=True)
    assert [looping.complete("x") for _ in range(5)] == ["a", "b", "a", "b", "a"]


def test_message_dict_roundtrip():
    message = Message.assistant("thinking", [ToolCall("c1", "add", {"a": 1, "b": 2})])
    assert Message.from_dict(message.to_dict()) == message
    assert Message.from_dict(Message.tool("c1", "3").to_dict()) == Message.tool("c1", "3")


def test_get_llm(monkeypatch):
    monkeypatch.delenv("AIO_LLM", raising=False)
    assert isinstance(get_llm(), ScriptedLLM)
    assert isinstance(get_llm("scripted", replies=["x"]).chat([]), Completion)
    with pytest.raises(ValueError, match="Unknown LLM backend"):
        get_llm("telepathy")
