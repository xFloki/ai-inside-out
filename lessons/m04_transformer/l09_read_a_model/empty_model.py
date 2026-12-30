"""Build a published model without its weights, to count or inspect it.

uv run python -m lessons.m04_transformer.l09_read_a_model.empty_model
"""

from __future__ import annotations


# region: empty
def parameters_without_download(config) -> int:
    """The "meta" device gives every matrix a shape and no memory."""
    import torch
    from transformers import AutoModelForCausalLM

    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config)
    return sum(p.numel() for p in model.parameters())


# endregion


def main() -> None:
    from transformers import AutoConfig

    config = AutoConfig.from_pretrained("Qwen/Qwen3-30B-A3B")  # 1 kB, not 61 GB
    print(f"{parameters_without_download(config):,}")


if __name__ == "__main__":
    main()
