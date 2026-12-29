"""Our from-scratch BPE next to real tokenizers.

Three things happen here:

* the simplest tokenizers there are (characters, words), as a baseline;
* GPT-2's real merge table loaded into our own ``BPETokenizer``, which then produces
  the official tokens, and the official ids once the 256 single bytes are renumbered;
* the ``tokenizers`` library, which is what you would use in practice.

Needs the tokenizer files of a few models from Hugging Face (a few MB, cached):

    uv run python -m lessons.m03_text_to_numbers.l01_tokenization.compare
"""

from __future__ import annotations

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer

from lessons.m03_text_to_numbers.l01_tokenization.bpe import BPETokenizer, Pair, pretokenize, show

GPT2 = "openai-community/gpt2"
BERT = "google-bert/bert-base-uncased"
QWEN3 = "Qwen/Qwen3-0.6B"


# region: baselines
def char_tokens(text: str) -> list[str]:
    """One token per character. Tiny vocabulary, very long sequences."""
    return list(text)


def word_tokens(text: str) -> list[str]:
    """One token per word or punctuation mark. Short sequences, but the vocabulary
    never ends: every new word, typo or name is unknown to the model."""
    return [chunk.strip() for chunk in pretokenize(text) if chunk.strip()]


# endregion


# region: gpt2_alphabet
def gpt2_byte_order() -> list[int]:
    """The byte each of GPT-2's first 256 token ids stands for.

    GPT-2 lists the printable bytes first ("!" is id 0), then the rest. Its files also
    write every byte as one visible character, so a space appears as "Ġ" (chr(288)).
    """
    printable = [*range(ord("!"), ord("~") + 1), *range(0xA1, 0xAD), *range(0xAE, 0x100)]
    return printable + [b for b in range(256) if b not in printable]


def gpt2_symbol_to_bytes(symbol: str) -> bytes:
    """Turn a token as written in GPT-2's files ("Ġthe") back into bytes (b" the")."""
    order = gpt2_byte_order()
    visible = {chr(b) if i < 188 else chr(256 + i - 188): b for i, b in enumerate(order)}
    return bytes(visible[ch] for ch in symbol)


# endregion


# region: load_gpt2
def load_gpt2_merges() -> list[Pair]:
    """GPT-2's 50,000 merges, read from the file OpenAI published, as pairs of bytes."""
    path = hf_hub_download(GPT2, "merges.txt")
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")[1:-1]  # first line is a version header
    merges = []
    for line in lines:
        left, right = line.split(" ")
        merges.append((gpt2_symbol_to_bytes(left), gpt2_symbol_to_bytes(right)))
    return merges


def to_gpt2_ids(ids: list[int]) -> list[int]:
    """Our ids -> GPT-2's ids. Only the 256 single bytes are numbered differently."""
    position = {byte: i for i, byte in enumerate(gpt2_byte_order())}
    return [position[i] if i < 256 else i for i in ids]


# endregion


# region: library
def library_tokens(model: str, text: str) -> tuple[list[int], list[str]]:
    """Token ids and tokens from the real tokenizer of a model on the Hugging Face Hub."""
    tokenizer = Tokenizer.from_pretrained(model)
    encoding = tokenizer.encode(text, add_special_tokens=False)
    return encoding.ids, encoding.tokens


# endregion


def readable(model: str, token: str) -> str:
    """A library token as readable text (undo the byte alphabet of GPT-2-style files)."""
    if model == BERT:
        return token
    try:
        return show(gpt2_symbol_to_bytes(token))
    except KeyError:  # a special token such as <|endoftext|>
        return token


def main() -> None:
    text = "Tokenizers aren't magic: unbelievably simple! 🙂"
    print(f"text: {text!r}\n")
    print(f"characters ({len(char_tokens(text))}):", char_tokens(text)[:12], "...")
    print(f"words ({len(word_tokens(text))}):", word_tokens(text))

    ours = BPETokenizer(load_gpt2_merges())
    our_ids = to_gpt2_ids(ours.encode(text))
    gpt2_ids, gpt2_tokens = library_tokens(GPT2, text)
    print(f"\nGPT-2 merges in our BPETokenizer ({len(our_ids)}):", our_ids)
    print(f"GPT-2 from the tokenizers library ({len(gpt2_ids)}):", gpt2_ids)
    print("identical:", our_ids == gpt2_ids)
    print("tokens:", [readable(GPT2, t) for t in gpt2_tokens])

    for model in (BERT, QWEN3):
        ids, tokens = library_tokens(model, text)
        print(f"\n{model} ({len(ids)}):", [readable(model, t) for t in tokens])


if __name__ == "__main__":
    main()
