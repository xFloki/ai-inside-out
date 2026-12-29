"""A real chat, timed with its cache kept between turns and with everything read again.

    uv run python -m lessons.m04_transformer.l08_kv_cache.chat

SmolLM2-360M (Apache-2.0, about 0.7 GB, downloaded the first time) reads the rules of a small
board game and answers six questions about it. Clock times change on every run, so they cannot be
part of a reproducible export: this script writes them once to ``measured.json``, which is
committed, and ``export.py`` copies them to the site.
"""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path

FILE = Path(__file__).with_name("measured.json")
MODEL = "HuggingFaceTB/SmolLM2-360M-Instruct"
MAX_NEW = 60
REPEATS = 3

RULES = """Lighthouse is a board game for two to four keepers. Each keeper looks after one lighthouse \
and tries to bring the most ships home before the storm ends.

Setup. Put the sea board in the middle of the table. Every keeper takes one lighthouse, five oil \
tokens and three rope cards. Shuffle the twenty storm cards and place them face down. Put one ship \
at each of the six edges of the sea. The keeper who last saw the sea goes first.

Your turn. A turn has three parts, always in this order. First, draw a storm card and do what it \
says. Most storm cards move every ship one space away from the coast. Three of them are fog cards, \
and in fog no lighthouse can shine until the next storm card is drawn. Second, spend as much oil \
as you like. Each oil token lets your lighthouse shine in one direction, and every ship in that \
direction moves two spaces toward you. Third, you may play one rope card. A rope pulls a single \
ship three spaces, even in fog, and then the card is out of the game.

Coming home. A ship that touches your part of the coast is yours. Take it off the board, keep it in \
front of you, and put a new ship at any edge of the sea. A ship carries one, two or three lanterns. \
Lanterns are points.

Oil. At the end of your turn take one new oil token. If you did not shine at all, take two. Nobody \
may hold more than seven oil tokens.

Collisions. If two ships land on the same space, both sink and nobody scores them. The keeper who \
moved the second ship loses one oil token.

The end. The storm ends when the last storm card has been drawn and that turn is over. Count your \
lanterns. The keeper with the most lanterns wins. In a tie, the keeper with more oil left wins, and \
if that is a tie too, the storm wins and you play again."""

QUESTIONS = [
    "How many oil tokens do I start with?",
    "What can I do in fog?",
    "What happens if two ships land on the same space?",
    "Who goes first?",
    "How does the game end?",
    "Give me one tip for my first turn.",
]


# region: real
def next_token(model, ids, cache=None):
    """The likeliest token after what is cached plus ids."""
    import torch

    with torch.no_grad():
        out = model(
            torch.tensor([ids]),
            cache=cache,  # past_key_values in older versions
            use_cache=cache is not None,
            logits_to_keep=1,
        )
    return int(out.logits[0, -1].argmax())


def write(model, prompt: list, n_new: int) -> list:
    from transformers import DynamicCache

    cache = DynamicCache()  # it fills up as tokens are read
    written = [next_token(model, prompt, cache)]
    while len(written) < n_new:
        written.append(next_token(model, written[-1:], cache))
    return written


# endregion


def seconds(call, repeats: int = REPEATS) -> float:
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        call()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def measure() -> dict:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

    tokenizer = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()
    c = model.config
    messages: list[dict] = []
    cache, cached = DynamicCache(), []
    turns = []
    for number, question in enumerate(QUESTIONS):
        content = f"{RULES}\n\n{question}" if number == 0 else question
        messages.append({"role": "user", "content": content})
        ids = tokenizer.apply_chat_template(messages, add_generation_prompt=True, return_dict=False)
        same = 0
        while same < min(len(cached), len(ids) - 1) and cached[same] == ids[same]:
            same += 1

        def forget(length, cache=cache):
            """Cut the cache back to ``length`` tokens."""
            if cache.get_seq_length() > length:
                cache.crop(length - cache.get_seq_length())

        def read_new(ids=ids, same=same, cache=cache):
            forget(same)
            return next_token(model, ids[same:], cache)

        read_all_s = seconds(lambda ids=ids: next_token(model, ids))
        read_new_s = seconds(read_new)
        token = read_new()
        same_token = token == next_token(model, ids)  # a cache must not change the answer

        reply, steps = [token], []
        while token != tokenizer.eos_token_id and len(reply) < MAX_NEW:
            start = time.perf_counter()
            token = next_token(model, [token], cache)
            steps.append(time.perf_counter() - start)
            reply.append(token)
        cached = (ids + reply)[: cache.get_seq_length()]
        n_bytes = sum(layer.keys.nbytes + layer.values.nbytes for layer in cache.layers)
        messages.append(
            {"role": "assistant", "content": tokenizer.decode(reply, skip_special_tokens=True)}
        )
        turns.append(
            {
                "question": question,
                "tokens": len(ids),
                "new_tokens": len(ids) - same,
                "read_all_s": round(read_all_s, 3),
                "read_new_s": round(read_new_s, 3),
                "step_s": round(statistics.median(steps), 4),
                "same_first_token": same_token,
                "reply_tokens": len(reply),
                "reply": messages[-1]["content"],
                "cached_tokens": len(cached),
                "cache_bytes": n_bytes,
            }
        )
        print({k: v for k, v in turns[-1].items() if k != "reply"}, flush=True)
    return {
        "model": MODEL,
        "shape": {
            "n_layer": c.num_hidden_layers,
            "n_head": c.num_attention_heads,
            "n_kv_head": c.num_key_value_heads,
            "d_head": c.hidden_size // c.num_attention_heads,
            "bytes_per_number": 4,
        },
        "machine": "4 CPU cores in the cloud, 32-bit floats",
        "turns": turns,
    }


def main() -> None:
    FILE.write_text(json.dumps(measure(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
