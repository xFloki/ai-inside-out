"""LoRA with the `peft` library, on a pretrained model.

    uv run --with peft python -m lessons.m05_llms.l04_fine_tuning_lora.with_peft

`peft` is not a dependency of this repository: `--with peft` installs it for this run only. The
first run downloads `HuggingFaceTB/SmolLM2-135M` (Apache-2.0, about 270 MB).
"""

from __future__ import annotations

import torch

MODEL = "HuggingFaceTB/SmolLM2-135M"


# region: peft
def lora_model(model_id: str = MODEL, r: int = 8, alpha: int = 16):
    """A Hugging Face model with every parameter frozen except new LoRA matrices."""
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM

    base = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32)
    config = LoraConfig(
        r=r,
        lora_alpha=alpha,
        target_modules=["q_proj", "v_proj"],  # or "all-linear"
        task_type="CAUSAL_LM",
    )
    return get_peft_model(base, config)


# endregion


def main() -> None:
    model = lora_model()
    model.print_trainable_parameters()
    ids = torch.arange(1, 9)[None, :]
    with torch.no_grad():
        adapted = model(ids).logits
        with model.disable_adapter():
            plain = model(ids).logits
    print("before training, the adapter changes nothing:", torch.equal(adapted, plain))


if __name__ == "__main__":
    main()
