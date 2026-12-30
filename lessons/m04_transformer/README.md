# Module 4: The transformer

The center of the course: attention, the block, and a GPT you build and run. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_attention_intuition](l01_attention_intuition/) | Each token asks a question and collects answers from the others: query, key and value. | [Attention, intuitively](https://xfloki.github.io/ai-inside-out/transformer/attention-intuition/) |
| [l02_self_attention](l02_self_attention/) | The full computation, masking and multiple heads. | [Self-attention](https://xfloki.github.io/ai-inside-out/transformer/self-attention/) |
| [l03_position](l03_position/) | Why order needs encoding: sinusoidal, learned and rotary (RoPE) positions. | [Position](https://xfloki.github.io/ai-inside-out/transformer/position/) |
| [l04_transformer_block](l04_transformer_block/) | The residual stream, normalization and the MLP; encoder, decoder and encoder-decoder families. | [The transformer block](https://xfloki.github.io/ai-inside-out/transformer/transformer-block/) |
| [l05_build_a_gpt](l05_build_a_gpt/) | The whole model end to end, and what training changes. | [Build a GPT](https://xfloki.github.io/ai-inside-out/transformer/build-a-gpt/) |
| [l06_generation](l06_generation/) | From logits to text: temperature, top-k, top-p, repetition penalty and beam search. | [Generation](https://xfloki.github.io/ai-inside-out/transformer/generation/) |
| [l07_kv_cache](l07_kv_cache/) | Why the first word of an answer is slow and the rest is fast, and what may be reused from a text already read. | [The KV cache](https://xfloki.github.io/ai-inside-out/transformer/kv-cache/) |
| [l08_modern_variants](l08_modern_variants/) | Grouped-query and latent attention, mixture of experts, flash and linear attention, long context. | [Modern variants](https://xfloki.github.io/ai-inside-out/transformer/modern-variants/) |
| [l09_read_a_model](l09_read_a_model/) | The configuration file of a published model, line by line: every part, every weight, all the memory. | [Reading a real model](https://xfloki.github.io/ai-inside-out/transformer/read-a-model/) |

The center of the course. The lessons build one model a part at a time: attention, positions, the
block, and then a whole GPT that you train. Lesson 6 turns its output into text, lesson 7 shows how
it avoids doing the same work twice, lesson 8 opens the
changes that separate it from the models people use now, and lesson 9 reads those changes in the
file of a real one.

```bash
uv run pytest lessons/m04_transformer      # every test of the module, offline
```
