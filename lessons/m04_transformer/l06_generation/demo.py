"""Every way of choosing the next token, tried on the trained character GPT.

    uv run python -m lessons.m04_transformer.l06_generation.demo

Prints, for one prompt, what each sampling setting does to the model's distribution,
then lets each setting write, then compares greedy decoding with beam search.
"""

from __future__ import annotations

from lessons.common.seeds import make_rng
from lessons.m04_transformer.l06_generation.beam_search import beam_search, sequence_log_prob
from lessons.m04_transformer.l06_generation.examples import build_examples
from lessons.m04_transformer.l06_generation.sampling import SamplingConfig, generate
from lessons.m04_transformer.l06_generation.tiny_gpt import TinyGPT

WRITERS = {
    "greedy": SamplingConfig(temperature=0.0),
    "temperature 0.5": SamplingConfig(temperature=0.5),
    "temperature 1.0": SamplingConfig(temperature=1.0),
    "temperature 1.5": SamplingConfig(temperature=1.5),
    "0.8, top-p 0.95, penalty 1.2": SamplingConfig(
        temperature=0.8, top_p=0.95, repetition_penalty=1.2
    ),
}
WRITE_PROMPT = "ROMEO:\n"
BEAM_PROMPT = "KING RICHARD III:\n"
SEED = 0


def show(text: str) -> str:
    """One line of text with line breaks made visible."""
    return text.replace("\n", "↵")


def distribution_table(example: dict) -> list[str]:
    lines = [f"{'setting':<24}{'in play':>8}{'bits':>7}   five most likely next characters"]
    for row in example["settings"]:
        best = "  ".join(f"{show(c['char'])} {c['prob']:4.0%}" for c in row["top"])
        lines.append(f"{row['setting']:<24}{row['in_play']:>8}{row['bits']:>7.2f}   {best}")
    return lines


def writing_samples(model: TinyGPT, length: int = 60) -> list[str]:
    prompt_ids = model.encode(WRITE_PROMPT)
    width = max(len(name) for name in WRITERS)
    lines = []
    for name, config in WRITERS.items():
        ids = generate(model.logits, prompt_ids, length, config, make_rng(SEED))
        lines.append(f"{name:<{width}}  {show(model.decode(ids[len(prompt_ids) :]))}")
    return lines


def beam_table(model: TinyGPT, length: int = 30) -> list[str]:
    prompt_ids = model.encode(BEAM_PROMPT)
    lines = [f"{'method':<22}{'log p':>8}   text"]
    for width in (1, 3):
        beams, _ = beam_search(model.logits, prompt_ids, width, length)
        tokens, score = beams[0]
        name = "greedy (1 beam)" if width == 1 else f"beam search, {width} beams"
        lines.append(f"{name:<22}{score:>8.2f}   {show(model.decode(tokens))}")
    config = SamplingConfig(temperature=0.8)
    ids = generate(model.logits, prompt_ids, length, config, make_rng(SEED))
    tokens = ids[len(prompt_ids) :]
    score = sequence_log_prob(model.logits, prompt_ids, tokens)
    lines.append(f"{'sampled at 0.8':<22}{score:>8.2f}   {show(model.decode(tokens))}")
    return lines


def report() -> str:
    model = TinyGPT.load()
    lines = []
    for example in build_examples(model):
        ending = show(example["prompt"][-10:])
        lines += [
            f'After "{ending}" the model is {example["name"]}. What each setting leaves of its distribution:',
            *distribution_table(example),
            "",
        ]
    lines += [
        f'60 characters after "{show(WRITE_PROMPT)}", the same dice for every setting',
        *writing_samples(model),
        "",
        f'30 characters after "{show(BEAM_PROMPT)}": how likely the model finds each text',
        *beam_table(model),
    ]
    return "\n".join(line.rstrip() for line in lines)  # no trailing spaces: editors strip them


if __name__ == "__main__":
    print(report())
