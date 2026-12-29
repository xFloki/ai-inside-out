# Tokenization

> Module 3, Text to numbers · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/text-to-numbers/tokenization/)

A language model never sees letters. It sees token ids. This lesson builds the algorithm that
makes them, byte-pair encoding (BPE), from scratch, and then runs GPT-2's real vocabulary through it.

![Byte-pair encoding merging the most frequent pair of tokens in a four-word text, five merges in a row, until "low" is a single token](../../../web/public/media/m03_text_to_numbers/l01_tokenization/bpe-training.gif)

## What is here

| File          | What it does                                                                                         |
| ------------- | ---------------------------------------------------------------------------------------------------- |
| `bpe.py`      | Byte-level BPE from scratch: `train_bpe` learns the merges, `BPETokenizer` encodes and decodes       |
| `compare.py`  | Character and word baselines, GPT-2's merge table loaded into our tokenizer, the `tokenizers` library |
| `export.py`   | Writes the data the page shows to `web/public/data/m03_text_to_numbers/l01_tokenization/`            |
| `test_bpe.py` | Merges counted by hand, round trips on any Unicode text, exact agreement with GPT-2's ids            |

## Run it

```bash
uv run python -m lessons.m03_text_to_numbers.l01_tokenization.bpe       # demo, no download
uv run python -m lessons.m03_text_to_numbers.l01_tokenization.compare   # next to real tokenizers
uv run python -m lessons.m03_text_to_numbers.l01_tokenization.export    # regenerate the page's data
uv run pytest lessons/m03_text_to_numbers/l01_tokenization              # tests
```

`compare.py` and `export.py` download tokenizer files from Hugging Face the first time (a few MB):
`openai-community/gpt2` (MIT), `google-bert/bert-base-uncased` (Apache-2.0) and `Qwen/Qwen3-0.6B`
(Apache-2.0). The export also downloads Tiny Shakespeare (1.1 MB) and takes about 100 seconds on
one CPU core, nearly all of it training 1,000 merges in plain Python. The demo and the tests need
no download.

Expected output of the demo:

```text
Merges learned, in order:
  256: 'e' + 's' -> 'es'
  257: 'es' + 't' -> 'est'
  258: 'l' + 'o' -> 'lo'
  259: 'lo' + 'w' -> 'low'
  260: '·' + 'low' -> '·low'
  261: '·' + 'n' -> '·n'
  262: '·n' + 'e' -> '·ne'
  263: '·ne' + 'w' -> '·new'
'lowest'     -> [259, 257]  ['low', 'est']
' newer'     -> [263, 101, 114]  ['·new', 'e', 'r']
'slow 😀'     -> [115, 259, 32, 240, 159, 152, 128]  ['s', 'low', '·', '\\xf0', '\\x9f', '\\x98', '\\x80']
```

## How it works

Text is first turned into UTF-8 bytes, so the starting vocabulary is the 256 possible byte values
and no text can ever be "unknown". Training then repeats one step: count every pair of neighboring
tokens in the corpus, and merge the most frequent pair into a new token.

$$
(a, b)^\ast = \arg\max_{(a, b)} \operatorname{count}(a, b), \qquad \text{new token} = ab
$$

The ordered list of merges is the whole tokenizer. In the demo corpus, `e`+`s` occurs 9 times and
becomes token 256; then `es`+`t` becomes 257; a few steps later `low` and `·new` are single tokens.
Merge number `i` creates the token with id `256 + i`.

To encode new text, `BPETokenizer` replays the merges on it, always applying the earliest-learned
merge first. `lowest` was never in the corpus, yet it encodes as `low` + `est`. Text the corpus
never prepared for, such as an emoji, falls back to its bytes, so decoding always gives the
original text back.

Like GPT-2, the code cuts text into word-like chunks before merging (a chunk keeps its leading
space), and merges never cross a chunk border. Because the algorithm is the same, loading
GPT-2's published 50,000 merges into `BPETokenizer` reproduces the official tokens exactly, and the
same ids once the 256 single bytes are renumbered in GPT-2's order (`to_gpt2_ids`). `export.py`
refuses to write the data if they differ, and `test_bpe.py` checks it again offline.

Measured by `export.py`: 1,000 merges on Tiny Shakespeare cut the text from 1,115,394 tokens
(bytes) to 435,676, or 2.56 characters per token. GPT-2's tokenizer averages 3.29 characters per
token on the same kind of text. The same sentence that takes 33 GPT-2 tokens in English takes 172
in Russian, because GPT-2's merges were learned from mostly English text.

## Go deeper

- Sennrich, Haddow and Birch, _Neural Machine Translation of Rare Words with Subword Units_
  (2016). The paper that brought BPE to neural networks for text, there for machine translation.
- Radford et al., _Language Models are Unsupervised Multitask Learners_ (2019). GPT-2, which
  introduced the byte-level variant used here.
- Andrej Karpathy's [minbpe](https://github.com/karpathy/minbpe): a compact, well-commented BPE
  with exercises.
