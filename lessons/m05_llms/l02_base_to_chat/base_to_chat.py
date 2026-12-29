"""From base model to chat: the from-scratch implementation.

Instruction tuning, chat templates, special tokens and system prompts.

Run the demo from the repository root:

    uv run python -m lessons.m05_llms.l02_base_to_chat.base_to_chat
"""

from __future__ import annotations

import numpy as np

from lessons.common.seeds import seed_everything


# region: core
def example(x: np.ndarray) -> np.ndarray:
    """TODO(scaffold): replace with the mechanism this lesson explains."""
    return 2.0 * x


# endregion


def main() -> None:
    rng = seed_everything(0)
    x = rng.normal(size=4)
    print("input: ", np.round(x, 3))
    print("output:", np.round(example(x), 3))


if __name__ == "__main__":
    main()
