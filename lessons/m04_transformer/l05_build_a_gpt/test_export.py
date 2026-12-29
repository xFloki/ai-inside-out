import json

import numpy as np

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import seed_everything
from lessons.m04_transformer.l05_build_a_gpt.data import CharTokenizer
from lessons.m04_transformer.l05_build_a_gpt.export import LESSON, export_all
from lessons.m04_transformer.l05_build_a_gpt.inference import forward, load_exported
from lessons.m04_transformer.l05_build_a_gpt.model import GPT, GPTConfig, save_checkpoint

TEXT = (
    "First Citizen:\nBefore we proceed any further, hear me speak.\n\nROMEO:\nSpeak, speak.\n" * 4
)


def make_checkpoints(folder):
    """Two checkpoints of a toy model and the log that train.py would have written."""
    seed_everything(0)
    tokenizer = CharTokenizer(TEXT)
    config = GPTConfig(tokenizer.vocab_size, block_size=64, n_layer=1, n_head=2, d_model=16)
    model = GPT(config)
    evals = []
    for step in (0, 5):
        with_noise = step * 0.01
        for parameter in model.parameters():
            parameter.data += with_noise
        save_checkpoint(model, folder / f"step_{step:05d}.pt", step=step)
        evals.append({"step": step, "train_loss": 3.0 - step * 0.1, "val_loss": 3.1 - step * 0.1})
    log = {
        "config": {"n_params": model.n_params()},
        "batch_size": 4,
        "max_steps": 5,
        "seconds": 1,
        "train_curve": {"step": [0], "loss": [3.0]},
        "evals": evals,
        "checkpoints": [0, 5],
    }
    (folder / "log.json").write_text(json.dumps(log), encoding="utf-8")
    return tokenizer, np.array(tokenizer.encode(TEXT))


def test_export_writes_weights_model_and_reference(tmp_path, tmp_data_dir):
    tokenizer, ids = make_checkpoints(tmp_path)
    info = export_all(tmp_path, tokenizer, ids)

    assert [c["name"] for c in info["checkpoints"]] == ["step_00000", "step_00005"]
    assert info["vocab"] == tokenizer.chars
    assert all(len(c["sample"]) == 240 + len(info["sample_prompt"]) for c in info["checkpoints"])

    arrays = read_tensors(LESSON, "step_00005")
    assert arrays["wte.weight"].dtype == np.int8
    assert arrays["wte.weight"].shape == (tokenizer.vocab_size, 16)

    # The reference numbers are what the exported (int8) weights really compute.
    params, _ = load_exported("final")
    reference = read_json(LESSON, "reference")
    prompt_ids = np.array(tokenizer.encode(reference["prompt"]))
    logits = forward(params, prompt_ids, 2)["logits"][-1]
    final = reference["checkpoints"][-1]
    assert final["name"] == "step_00005"
    assert len(final["greedy"]) == 48
    assert np.allclose(final["logits_last"], logits, atol=1e-4)
    assert np.array(final["attention_last"]).shape == (1, 2, len(prompt_ids))


def test_export_is_byte_identical_when_run_twice(tmp_path, tmp_data_dir):
    tokenizer, ids = make_checkpoints(tmp_path)
    export_all(tmp_path, tokenizer, ids)
    first = {p.name: p.read_bytes() for p in sorted((tmp_data_dir / LESSON).iterdir())}
    export_all(tmp_path, tokenizer, ids)
    second = {p.name: p.read_bytes() for p in sorted((tmp_data_dir / LESSON).iterdir())}
    assert first == second
    assert {"model.json", "reference.json", "step_00000.bin", "step_00005.tensors.json"} <= set(
        first
    )


def test_export_writes_the_anatomy_of_the_last_checkpoint(tmp_path, tmp_data_dir):
    tokenizer, ids = make_checkpoints(tmp_path)
    export_all(tmp_path, tokenizer, ids)

    anatomy = read_json(LESSON, "anatomy")
    assert len(anatomy["heads"]) == 1 * 2  # one layer, two heads
    assert [stop["label"] for stop in anatomy["stops"]] == [
        "embedding",
        "block 1 attention",
        "block 1 MLP",
    ]
    for head in anatomy["heads"]:
        assert 0 <= sum(head["by_offset"]) <= 1 + 1e-3
