# Reading a real model

> Module 4, The transformer · lesson 9 · [open the interactive page](https://xfloki.github.io/ai-inside-out/transformer/read-a-model/)

The configuration file of a published model, line by line: every part, every weight, all the memory.

## What is here

| File | What it does |
|---|---|
| `count.py` | Counts the parameters of four real models from their configuration alone |
| `models.json` | The lines of their `config.json` that decide something, and how many numbers each weight file holds |
| `parts.py` | RMSNorm and SwiGLU, the two parts of the block that changed since GPT-2 |
| `weight_file.py` | Reads the table of contents of a model's weight files on the web without downloading them |
| `qwen4_tensors.json` | The matrices of Qwen4-35B-A3B, read that way in December 2026 |
| `empty_model.py` | Builds a model with shapes and no memory, with `transformers` |
| `export.py` | Writes the data the page shows to `web/public/data/m04_transformer/l09_read_a_model/` |
| `test_read_a_model.py` | Tests: the count against the files, RMSNorm against PyTorch, SwiGLU against `transformers` |

## Run it

```bash
uv run python -m lessons.m04_transformer.l09_read_a_model.count         # offline
uv run python -m lessons.m04_transformer.l09_read_a_model.weight_file   # reads 40 kB of the web; takes any model name
uv run python -m lessons.m04_transformer.l09_read_a_model.empty_model   # downloads 1 kB
uv run python -m lessons.m04_transformer.l09_read_a_model.export        # regenerate the page's data
uv run pytest lessons/m04_transformer/l09_read_a_model                  # tests
```

Expected output of `count`:

```text
openai-community/gpt2        counted    124,439,808   in the file    137,022,720
                             left over: the causal mask, stored in every block
HuggingFaceTB/SmolLM3-3B     counted  3,075,098,624   in the file  3,075,098,624
                             left over: nothing
Qwen/Qwen3-0.6B              counted    596,049,920   in the file    751,632,384
                             left over: the shared token table, stored a second time
Qwen/Qwen3-30B-A3B           counted 30,532,122,624   in the file 30,532,122,624
                             left over: nothing
```

## How it works

The width of the stream, the number of blocks, the heads, the width of the MLP and the size of the
vocabulary fix the shape of every matrix. Multiply the sides and add:

- token table: `vocab_size × hidden_size`, and as much again for the output unless it is shared;
- attention, per block: `2 · d · heads · head_dim` for queries and output, and
  `2 · d · key_value_heads · head_dim` for keys and values;
- MLP, per block: `3 · d · intermediate_size`, because SwiGLU has three matrices. With experts, that
  many for each expert, plus a router;
- norms: `d` each. RMSNorm has a scale and no bias.

The result matches the weight files number by number. Where a file holds more, the script says what:
GPT-2's stores the causal mask in every block, and Qwen3 0.6B's stores the shared token table twice.
One part cannot be read in the file at all: Qwen3 normalizes queries and keys, and only the code of
that family says so.

Qwen4-35B-A3B has parts that `count` does not know, so its numbers come from the weight file. Its
name counts 35 billion parameters; a table of token pairs and triples, a block that guesses ahead and
a part that reads images bring the file to 56.8 billion.

## Go deeper

- Biao Zhang and Rico Sennrich, _Root Mean Square Layer Normalization_ (2019), [arXiv:1910.07467](https://arxiv.org/abs/1910.07467).
- Noam Shazeer, _GLU Variants Improve Transformer_ (2020), [arXiv:2002.05202](https://arxiv.org/abs/2002.05202).
- Qwen team, _Qwen4-35B-A3B_ (2026), [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B).
- Sebastian Raschka, [a roundup of new open models](https://magazine.sebastianraschka.com/p/roundup-looped-transformers-qwen4) (December 2026).
