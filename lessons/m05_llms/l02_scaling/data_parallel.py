"""Training on many GPUs, in miniature: data parallelism and the memory that forces it.

    uv run python -m lessons.m05_llms.l02_scaling.data_parallel

Four "workers" each get a quarter of the batch, compute their own gradient, and average them.
The average is the gradient of the whole batch, to rounding error, so every worker takes the
same step and the copies of the model stay identical. Real clusters do the averaging with one
collective operation, an all-reduce, over fast links between the GPUs.
"""

from __future__ import annotations

import torch

from lessons.m05_llms.l02_scaling.gpt import GPT, GPTConfig
from lessons.m05_llms.l02_scaling.training import next_token_loss


def gradient(model: GPT, x: torch.Tensor, y: torch.Tensor) -> list[torch.Tensor]:
    """The gradient of the loss on ``(x, y)`` for every parameter, as a list of tensors."""
    model.zero_grad()
    next_token_loss(model(x), y).backward()
    return [p.grad.detach().clone() for p in model.parameters()]


# region: all_reduce
def data_parallel_gradient(
    model: GPT, x: torch.Tensor, y: torch.Tensor, n_workers: int
) -> list[torch.Tensor]:
    """Split the batch into ``n_workers`` equal shards, take each gradient, then average them.

    On a cluster each shard is on its own GPU with its own copy of the model, and the averaging
    is an all-reduce. Because the loss is a mean over tokens, the mean of the shard gradients is
    the gradient of the full batch.
    """
    shards = zip(x.chunk(n_workers), y.chunk(n_workers))
    per_worker = [gradient(model, xs, ys) for xs, ys in shards]  # in parallel, on a cluster
    return [torch.stack(grads).mean(dim=0) for grads in zip(*per_worker)]  # the all-reduce


# endregion


# region: memory
def training_memory_gb(n_params: float) -> float:
    """Memory for the training state alone, with AdamW in mixed precision: 16 bytes a parameter.

    2 bytes for the 16-bit weights, 2 for their gradients, and 12 kept in 32 bits by the
    optimizer: a master copy of the weights and AdamW's two running averages. Activations,
    which grow with the batch and the context, come on top.
    """
    return n_params * (2 + 2 + 4 + 4 + 4) / 1e9


# endregion


def main() -> None:
    torch.manual_seed(0)
    model = GPT(GPTConfig(vocab_size=65))
    x = torch.randint(65, (32, 64))
    y = torch.randint(65, (32, 64))
    full = gradient(model, x, y)
    parallel = data_parallel_gradient(model, x, y, n_workers=4)
    gap = max((a - b).abs().max().item() for a, b in zip(full, parallel))
    print(f"largest difference between one batch and four averaged shards: {gap:.1e}")
    for name, n in (("this lesson", 354_336), ("GPT-3", 175e9), ("Llama 3 405B", 405e9)):
        gb = training_memory_gb(n)
        print(f"{name:>13}: {gb:,.3f} GB of training state, {gb / 80:,.1f} GPUs of 80 GB")


if __name__ == "__main__":
    main()
