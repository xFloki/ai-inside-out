"""Write the data the tokenization page shows.

    uv run python -m lessons.m03_text_to_numbers.l01_tokenization.export

Writes four files to ``web/public/data/m03_text_to_numbers/l01_tokenization/``:

* ``training_traces``  every merge, with its count, for the small corpora of the star piece
* ``shakespeare_bpe``  our tokenizer trained on Tiny Shakespeare, and how it compresses
* ``gpt2_bpe``         GPT-2's real merge table, so the page can run the real tokenizer
* ``comparison``       the same texts under several tokenizers, and token counts by language

Needs Tiny Shakespeare (1.1 MB) and the tokenizer files of GPT-2, BERT and Qwen3 (a few
MB, all cached). Takes about 100 seconds, nearly all of it training on Shakespeare.
"""

from __future__ import annotations

from collections import Counter

from tokenizers import Tokenizer

from lessons.common.data import tiny_shakespeare
from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m03_text_to_numbers.l01_tokenization.bpe import (
    BPETokenizer,
    Pair,
    count_pairs,
    merge_pair,
    pretokenize,
    show,
    to_bytes,
)
from lessons.m03_text_to_numbers.l01_tokenization.compare import (
    BERT,
    GPT2,
    QWEN3,
    char_tokens,
    gpt2_byte_order,
    library_tokens,
    load_gpt2_merges,
    readable,
    to_gpt2_ids,
    word_tokens,
)

LESSON = "m03_text_to_numbers/l01_tokenization"
SEED = 0
SHAKESPEARE_MERGES = 1000

TOY_CORPUS = (
    "low low low low low lower lower newest newest newest newest newest newest widest widest widest"
)
PEPPER_CORPUS = (
    "Peter Piper picked a peck of pickled peppers. A peck of pickled peppers Peter Piper "
    "picked. If Peter Piper picked a peck of pickled peppers, where's the peck of pickled "
    "peppers Peter Piper picked?"
)

SAMPLES = [
    ("english", "Plain English", "The tokenizer splits text into pieces."),
    ("rare", "A rare word", "antidisestablishmentarianism"),
    ("typo", "A typo", "The tokenzier splits txet into peices."),
    ("numbers", "Numbers", "3.14159 * 1000000 = 3141590"),
    ("python", "Code", "for i in range(10):\n    print(i ** 2)"),
    ("spanish", "Spanish", "El pingüino pequeño comió muchísimas sardinas."),
    ("chinese", "Chinese", "我喜欢学习人工智能。"),
    ("emoji", "Emoji", "I ❤️ tokens 😀👍"),
    ("case", "Case and spaces", "hello Hello HELLO  hello"),
]

# Article 1 of the Universal Declaration of Human Rights: the same meaning in eight
# languages (official translations, un.org), to compare what a sentence costs in tokens.
ARTICLE_1 = [
    (
        "English",
        "All human beings are born free and equal in dignity and rights. They are endowed "
        "with reason and conscience and should act towards one another in a spirit of "
        "brotherhood.",
    ),
    (
        "Spanish",
        "Todos los seres humanos nacen libres e iguales en dignidad y derechos y, dotados "
        "como están de razón y conciencia, deben comportarse fraternalmente los unos con "
        "los otros.",
    ),
    (
        "French",
        "Tous les êtres humains naissent libres et égaux en dignité et en droits. Ils sont "
        "doués de raison et de conscience et doivent agir les uns envers les autres dans un "
        "esprit de fraternité.",
    ),
    (
        "German",
        "Alle Menschen sind frei und gleich an Würde und Rechten geboren. Sie sind mit "
        "Vernunft und Gewissen begabt und sollen einander im Geiste der Brüderlichkeit "
        "begegnen.",
    ),
    (
        "Russian",
        "Все люди рождаются свободными и равными в своем достоинстве и правах. Они наделены "
        "разумом и совестью и должны поступать в отношении друг друга в духе братства.",
    ),
    (
        "Arabic",
        "يولد جميع الناس أحراراً متساوين في الكرامة والحقوق. وقد وهبوا عقلاً وضميراً وعليهم "
        "أن يعامل بعضهم بعضاً بروح الإخاء.",
    ),
    (
        "Chinese",
        "人人生而自由，在尊严和权利上一律平等。他们赋有理性和良心，并应以兄弟关系的精神相对待。",
    ),
    (
        "Japanese",
        "すべての人間は、生れながらにして自由であり、かつ、尊厳と権利とについて平等である。"
        "人間は、理性と良心とを授けられており、互いに同胞の精神をもって行動しなければならない。",
    ),
]

# Texts for the offline tests: our encoder must give the ids the real GPT-2 tokenizer gives.
GPT2_CHECKS = [
    "Hello, world!",
    "The tokenizer splits text into pieces.",
    "antidisestablishmentarianism",
    "I ❤️ tokens 😀👍",
    "El pingüino pequeño comió muchísimas sardinas.",
    "for i in range(10):\n    print(i ** 2)",
    "It's 2026, isn't it?  Two  spaces, and a tab\there.",
    "我喜欢学习人工智能。",
]


def trace_training(text: str, num_merges: int) -> dict:
    """``train_bpe`` again, but recording what happened at every step.

    Same loop as ``bpe.train_bpe`` (a test checks the merges are identical). For each
    merge it keeps the count of the winning pair, the runners-up, and the number of
    tokens the corpus takes afterwards.
    """
    counts = Counter(pretokenize(text))
    words = {word: to_bytes(word) for word in counts}
    merges: list[Pair] = []
    steps = []
    total = sum(len(tokens) * counts[word] for word, tokens in words.items())
    start_tokens = total
    for _ in range(num_merges):
        pairs = count_pairs(words, counts)
        if not pairs:
            break
        best = max(pairs, key=pairs.get)
        merges.append(best)
        words = {word: merge_pair(tokens, best) for word, tokens in words.items()}
        total = sum(len(tokens) * counts[word] for word, tokens in words.items())
        steps.append(
            {
                "count": pairs[best],
                "top": [[show(a), show(b), n] for (a, b), n in pairs.most_common(5)],
                "tokens": total,
            }
        )
    return {"merges": merges, "steps": steps, "start_tokens": start_tokens}


def merges_as_ids(merges: list[Pair]) -> list[list[int]]:
    """Merges as pairs of token ids: [116, 104] is "t" + "h"; merge i creates id 256 + i."""
    token_to_id = BPETokenizer(merges).token_to_id
    return [[token_to_id[a], token_to_id[b]] for a, b in merges]


def merges_from_ids(id_pairs: list[list[int]]) -> list[Pair]:
    """The inverse of ``merges_as_ids``: rebuild the byte pairs from pairs of token ids."""
    vocab = [bytes([b]) for b in range(256)]
    merges = []
    for left, right in id_pairs:
        merges.append((vocab[left], vocab[right]))
        vocab.append(vocab[left] + vocab[right])
    return merges


def export_training_traces() -> None:
    shakespeare_opening = tiny_shakespeare()[:1000].rsplit("\n\n", 1)[0]
    presets = [
        ("toy", "Four words", TOY_CORPUS, 12),
        ("peppers", "Tongue twister", PEPPER_CORPUS, 40),
        ("shakespeare", "Shakespeare", shakespeare_opening, 60),
    ]
    corpora = []
    for key, title, text, num_merges in presets:
        trace = trace_training(text, num_merges)
        corpora.append(
            {
                "id": key,
                "title": title,
                "text": text,
                "start_tokens": trace["start_tokens"],
                "merges": merges_as_ids(trace["merges"]),
                "steps": trace["steps"],
            }
        )
    write_json(LESSON, "training_traces", {"corpora": corpora}, seed=SEED)


def export_shakespeare_bpe() -> BPETokenizer:
    text = tiny_shakespeare()
    trace = trace_training(text, SHAKESPEARE_MERGES)
    tokenizer = BPETokenizer(trace["merges"])
    # How many tokens the whole corpus takes after 0, 1, 2, ... merges.
    curve_at = sorted({0, 1, 2, 5, 10, 20, 50, 100, 200, 300, 500, 750, SHAKESPEARE_MERGES})
    token_counts = [trace["start_tokens"]] + [step["tokens"] for step in trace["steps"]]
    curve = [
        {
            "merges": m,
            "vocab_size": 256 + m,
            "tokens": token_counts[m],
            "chars_per_token": len(text) / token_counts[m],
        }
        for m in curve_at
    ]
    payload = {
        "corpus": "Tiny Shakespeare",
        "corpus_chars": len(text),
        "distinct_chars": len(set(text)),
        "num_merges": len(trace["merges"]),
        "merges": merges_as_ids(trace["merges"]),
        "curve": curve,
        "first_merges": [show(a + b) for a, b in trace["merges"][:40]],
        "last_merges": [show(a + b) for a, b in trace["merges"][-20:]],
    }
    write_json(LESSON, "shakespeare_bpe", payload, seed=SEED)
    return tokenizer


def export_gpt2_bpe() -> BPETokenizer:
    merges = load_gpt2_merges()
    tokenizer = BPETokenizer(merges)
    checks = []
    for text in GPT2_CHECKS:
        expected, _ = library_tokens(GPT2, text)
        ours = to_gpt2_ids(tokenizer.encode(text))
        if ours != expected:
            raise AssertionError(f"Our encoder disagrees with GPT-2 on {text!r}")
        checks.append({"text": text, "ids": expected})
    payload = {
        "model": GPT2,
        "vocab_size": 256 + len(merges) + 1,  # bytes + merges + <|endoftext|>
        "byte_order": gpt2_byte_order(),
        "merges": merges_as_ids(merges),
        "checks": checks,
    }
    write_json(LESSON, "gpt2_bpe", payload, seed=SEED)
    return tokenizer


def export_comparison(ours: BPETokenizer) -> None:
    samples = []
    for key, title, text in SAMPLES:
        rows = [
            {"tokenizer": "Characters", "tokens": [show(c.encode()) for c in char_tokens(text)]},
            {"tokenizer": "Words", "tokens": word_tokens(text)},
            {
                "tokenizer": "Our BPE (Shakespeare)",
                "tokens": [show(token) for token in ours.tokenize(text)],
            },
        ]
        for label, model in [("GPT-2", GPT2), ("BERT WordPiece", BERT), ("Qwen3", QWEN3)]:
            _, tokens = library_tokens(model, text)
            rows.append({"tokenizer": label, "tokens": [readable(model, t) for t in tokens]})
        samples.append({"id": key, "title": title, "text": text, "rows": rows})

    languages = []
    for language, text in ARTICLE_1:
        languages.append(
            {
                "language": language,
                "text": text,
                "chars": len(text),
                "bytes": len(text.encode("utf-8")),
                "gpt2_tokens": len(library_tokens(GPT2, text)[0]),
                "qwen3_tokens": len(library_tokens(QWEN3, text)[0]),
            }
        )

    english = tiny_shakespeare()[:200_000]
    gpt2_count = len(library_tokens(GPT2, english)[0])
    payload = {
        "samples": samples,
        "languages": languages,
        "english_chars_per_token": {
            "text": "first 200,000 characters of Tiny Shakespeare",
            "gpt2": len(english) / gpt2_count,
            "ours": len(english) / len(ours.encode(english)),
        },
        # Counted from the tokenizer files, special tokens included.
        "vocab_sizes": {
            name: Tokenizer.from_pretrained(model).get_vocab_size(with_added_tokens=True)
            for name, model in (("GPT-2", GPT2), ("BERT WordPiece", BERT), ("Qwen3", QWEN3))
        },
        "qwen3_special_tokens": (
            Tokenizer.from_pretrained(QWEN3).get_vocab_size(with_added_tokens=True)
            - Tokenizer.from_pretrained(QWEN3).get_vocab_size(with_added_tokens=False)
        ),
    }
    write_json(LESSON, "comparison", payload, seed=SEED)


def main() -> None:
    seed_everything(SEED)
    export_training_traces()
    ours = export_shakespeare_bpe()
    export_gpt2_bpe()
    export_comparison(ours)
    print(f"Wrote data for {LESSON}")


if __name__ == "__main__":
    main()
