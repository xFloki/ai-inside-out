"""Find the copying heads of GPT-2, then switch them off.

    uv run python -m lessons.m05_llms.l10_learning_from_the_prompt.gpt2_heads

GPT-2 small has 12 layers of 12 heads. Feed it random tokens, twice in a row: text that nobody
ever wrote. For each head, measure how much it looks at the token that followed the last
appearance of the current one. Then remove heads and see what happens to the second copy.
"""

from __future__ import annotations

import torch
from torch.nn import functional as F

from lessons.common.seeds import seed_everything

MODEL_ID = "openai-community/gpt2"
N_COPY = 50  # random tokens before they repeat
N_ROWS = 8

Head = tuple[int, int]  # (layer, head), counted from 0


def load_gpt2():
    from transformers import GPT2LMHeadModel

    # "eager" attention returns its weights.
    return GPT2LMHeadModel.from_pretrained(MODEL_ID, attn_implementation="eager").eval()


# region: twice
def random_tokens_twice(n_vocab: int, start: int, rng: torch.Generator) -> torch.Tensor:
    """A start token, 50 random tokens, and the same 50 again."""
    copy = torch.randint(0, n_vocab, (N_ROWS, N_COPY), generator=rng)
    return torch.cat([torch.full((N_ROWS, 1), start), copy, copy], dim=1)


# endregion


# region: induction
@torch.no_grad()
def induction_scores(model, ids: torch.Tensor) -> torch.Tensor:
    """For every head: how much a token of copy 2 looks at what followed it in copy 1."""
    now = torch.arange(N_COPY + 1, 2 * N_COPY + 1)
    followed = now - N_COPY + 1
    layers = model(ids, output_attentions=True).attentions
    return torch.stack([w[:, :, now, followed].mean(dim=(0, 2)) for w in layers])


# endregion


@torch.no_grad()
def previous_scores(model, ids: torch.Tensor) -> torch.Tensor:
    """For every head: how much a token of copy 2 looks at the token right before it."""
    now = torch.arange(N_COPY + 1, 2 * N_COPY + 1)
    layers = model(ids, output_attentions=True).attentions
    return torch.stack([w[:, :, now, now - 1].mean(dim=(0, 2)) for w in layers])


# region: ablate
def switch_off(model, heads: list[Head]) -> list:
    """Make some heads write zeros. Returns the hooks; call ``remove()`` on each to undo it."""
    size = model.config.n_embd // model.config.n_head
    hooks = []
    for layer in {layer for layer, _ in heads}:
        off = [h for at, h in heads if at == layer]

        def silence(_module, args, off=off):
            written = args[0].clone()  # what the 12 heads found, side by side
            for h in off:
                written[..., h * size : (h + 1) * size] = 0
            return (written,)

        project = model.transformer.h[layer].attn.c_proj
        hooks.append(project.register_forward_pre_hook(silence))
    return hooks


# endregion


@torch.no_grad()
def copy_scores(model, ids: torch.Tensor, heads: list[Head] = ()) -> dict:
    """Loss on each copy, and how often the top guess is right in the second."""
    hooks = switch_off(model, list(heads))
    logits = model(ids).logits[:, :-1]
    for hook in hooks:
        hook.remove()
    target = ids[:, 1:]
    loss = F.cross_entropy(logits.transpose(1, 2), target, reduction="none")
    right = (logits.argmax(-1) == target).float()
    n = ids.shape[1] // 2
    # The first token of copy 2 comes as a surprise to any reader, so it does not count.
    return {
        "first_loss": loss[:, :n].mean().item(),
        "second_loss": loss[:, n + 1 :].mean().item(),
        "second_right": right[:, n + 1 :].mean().item(),
    }


def ranked(scores: torch.Tensor) -> list[Head]:
    """Heads from the strongest copier to the weakest."""
    n = scores.shape[1]
    order = scores.flatten().argsort(descending=True, stable=True)
    return [(i // n, i % n) for i in order.tolist()]


def main() -> None:
    seed_everything(0)
    model = load_gpt2()
    ids = random_tokens_twice(model.config.vocab_size, 50256, torch.Generator().manual_seed(0))
    scores = induction_scores(model, ids)
    best = ranked(scores)
    for layer, head in best[:5]:
        print(f"layer {layer:2d}, head {head:2d}: {scores[layer, head]:.0%}")
    for n in (0, 4, 8):
        s = copy_scores(model, ids, best[:n])
        print(f"{n} heads off: second copy {s['second_loss']:.2f}, {s['second_right']:.0%} right")
    before = previous_scores(model, ids)
    layer, head = ranked(before)[0]
    print(f"looks one token back: layer {layer}, head {head}, {before[layer, head]:.0%}")
    s = copy_scores(model, ids, ranked(before)[:8])
    print(f"8 such heads off: {s['second_right']:.0%} right")


if __name__ == "__main__":
    main()
