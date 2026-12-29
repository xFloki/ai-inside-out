"""Data parallelism with PyTorch's own tools: two processes, one CPU, the same gradient.

    uv run python -m lessons.m05_llms.l02_scaling.with_torch

Starts two processes that talk through the "gloo" backend (it runs on CPUs), wraps the same model
in ``DistributedDataParallel`` in both, and gives each half of one batch. After ``backward()``
each process already holds the averaged gradient. The script checks it against
``data_parallel_gradient`` of this lesson, computed in one process.
"""

from __future__ import annotations

import os
import tempfile

import torch
import torch.distributed as dist
import torch.multiprocessing as mp

from lessons.m05_llms.l02_scaling.data_parallel import data_parallel_gradient
from lessons.m05_llms.l02_scaling.gpt import GPT, GPTConfig
from lessons.m05_llms.l02_scaling.training import next_token_loss

WORLD = 2
CONFIG = GPTConfig(vocab_size=65, block_size=16, n_layer=1, n_head=4, d_model=32)


def model_and_batch() -> tuple[GPT, torch.Tensor, torch.Tensor]:
    """The same model and batch in every process: both come from fixed seeds."""
    torch.manual_seed(0)
    model = GPT(CONFIG)
    x = torch.randint(65, (8, 16))
    y = torch.randint(65, (8, 16))
    return model, x, y


# region: ddp
def worker(rank: int, init_file: str, results: str) -> None:
    dist.init_process_group("gloo", init_method=f"file://{init_file}", rank=rank, world_size=WORLD)
    model, x, y = model_and_batch()
    ddp = torch.nn.parallel.DistributedDataParallel(model)
    x_mine, y_mine = x.chunk(WORLD)[rank], y.chunk(WORLD)[rank]  # this process's half
    next_token_loss(ddp(x_mine), y_mine).backward()  # the all-reduce happens in here
    if rank == 0:
        torch.save([p.grad for p in model.parameters()], results)
    dist.destroy_process_group()


# endregion


def ddp_gradient() -> list[torch.Tensor]:
    """Run the two workers and return the gradient that process 0 ends with."""
    with tempfile.TemporaryDirectory() as tmp:
        init_file, results = os.path.join(tmp, "init"), os.path.join(tmp, "grads.pt")
        mp.spawn(worker, args=(init_file, results), nprocs=WORLD, join=True)
        return torch.load(results)


def main() -> None:
    grads = ddp_gradient()
    model, x, y = model_and_batch()
    ours = data_parallel_gradient(model, x, y, n_workers=WORLD)
    gap = max((a - b).abs().max().item() for a, b in zip(grads, ours))
    print(
        f"DistributedDataParallel against our average of two halves: largest difference {gap:.1e}"
    )


if __name__ == "__main__":
    main()
