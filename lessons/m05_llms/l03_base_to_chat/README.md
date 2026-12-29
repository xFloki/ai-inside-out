# From base model to chat

> Module 5, Large language models · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/llms/base-to-chat/)

A language model continues text. This lesson shows what turns that into an assistant: a chat
template that flattens the conversation into one token stream with special tokens, and a round
of fine-tuning on conversations written in that format.

![A chat on the left and the token stream the model reads on the right: each message is appended between markers, the assistant turn is left open, and the model adds one token at a time until it picks the end-of-turn token](../../../web/public/media/m05_llms/l03_base_to_chat/chat-stream.gif)

## What is here

| File                   | What it does                                                                                               |
| ---------------------- | ---------------------------------------------------------------------------------------------------------- |
| `base_to_chat.py`      | Four real chat formats rendered by hand (ChatML as SmolLM2 and Qwen3 use it, Phi-3, Zephyr), and the loss mask of instruction tuning |
| `with_transformers.py` | `apply_chat_template`, the token stream with each token's origin, a greedy generation loop, base model against chat model |
| `export.py`            | Writes the data the page shows to `web/public/data/m05_llms/l03_base_to_chat/`                             |
| `test_base_to_chat.py` | Hand-written expected strings, the loss mask, and the committed export against the from-scratch renderers  |

## Run it

```bash
uv run python -m lessons.m05_llms.l03_base_to_chat.base_to_chat        # demo, no download
uv run python -m lessons.m05_llms.l03_base_to_chat.with_transformers   # real models, about 30 s on a CPU
uv run python -m lessons.m05_llms.l03_base_to_chat.export              # regenerate the page's data
uv run pytest lessons/m05_llms/l03_base_to_chat                        # tests, offline
```

The second and third commands download, on the first run:

| Model                                 | What for                 | Size    | License    |
| ------------------------------------- | ------------------------ | ------- | ---------- |
| `HuggingFaceTB/SmolLM2-135M`          | the base model           | 270 MB  | Apache-2.0 |
| `HuggingFaceTB/SmolLM2-135M-Instruct` | the chat model           | 270 MB  | Apache-2.0 |
| `Qwen/Qwen3-0.6B`                     | tokenizer only (export)  | 11 MB   | Apache-2.0 |
| `microsoft/Phi-3-mini-4k-instruct`    | tokenizer only (export)  | 2 MB    | MIT        |
| `TinyLlama/TinyLlama-1.1B-Chat-v1.0`  | tokenizer only (export)  | 2 MB    | Apache-2.0 |

Expected output of `base_to_chat` (shortened):

```text
What a ChatML model reads (one string):
'<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\nWhat is the capital of France?<|im_end|>\n<|im_start|>assistant\n'

Labels for instruction tuning, on a stream of 9 tokens (ids are made up):
  token ids: [1, 20, 2, 3, 1, 30, 31, 2, 3]
  labels:    [-100, -100, -100, -100, -100, 30, 31, 2, -100]  (-100 = not graded)
```

Expected output of `with_transformers` (shortened):

```text
The token stream the model reads:
       1  '<|im_start|>' system     header   special
    9690  'system'       system     header
     198  '\n'           system     header
    2683  'You'          system     content
     ...
       1  '<|im_start|>' assistant  header   special
     520  'ass'          assistant  header
    9531  'istant'       assistant  header
     198  '\n'           assistant  header

The reply, token by token (greedy):
     504  'The'          p = 0.93
    3575  ' capital'     p = 1.00
     282  ' of'          p = 0.99
    4649  ' France'      p = 1.00
     314  ' is'          p = 0.98
    7042  ' Paris'       p = 0.99
      30  '.'            p = 0.85
       2  '<|im_end|>'   p = 0.51

Instruction tuning would grade 8 of these 36 tokens.

The same question as raw text, no template:
  base model continues: '\n\nThe capital of France is Paris.\n\nWhat is the capital of France?\n\nThe capital of France is Paris.\n\nWhat is the capital of France?\n\nThe capital'
  chat model continues: '<|im_end|>'
```

## How it works

A model reads one flat sequence of token ids. A chat template is the function that writes a
list of messages as that sequence. In ChatML, each turn is

```text
<|im_start|>{role}\n{content}<|im_end|>\n
```

and the prompt ends with an assistant turn left open, `<|im_start|>assistant\n`. `<|im_start|>`
and `<|im_end|>` are special tokens: one id each (1 and 2 in SmolLM2), reserved for this
job. If a user's text contains `<|im_start|>`, the tokenizer turns it into the real marker unless the
program prevents it. `render_chatml` is five lines, and the tests check it, character for
character, against what `tokenizer.apply_chat_template` produced for the exported conversations.

The model never "replies". It continues the stream after the open assistant turn, one token at
a time, and `generate_reply` stops when the token it picks is `<|im_end|>`. The model learned
to produce that token, and to stay in the assistant's role, during instruction tuning: more
next-token training, on conversations in this exact format, with the loss masked so that only
the assistant's tokens are graded,

$$
\mathcal{L} = -\frac{1}{|A|} \sum_{t \in A} \log p_\theta(x_t \mid x_{<t}),
\qquad A = \text{positions of the assistant's tokens.}
$$

`build_training_example` builds those labels: every position outside $A$ gets `-100`.

The format is a convention fixed when the model is fine-tuned, and each model family has its
own. Give the chat model raw text and it ends its turn at once (`'<|im_end|>'`); give the base
model the ChatML text and it produces noise, because it never saw those markers used this way.
Real templates also have quirks that a format string does not capture: SmolLM2 inserts a default
system prompt, Qwen3 writes an empty `<think>` block into a final assistant message, Phi-3
appends `<|endoftext|>` when there is no generation prompt. Use the tokenizer's own template.

## Go deeper

- Hugging Face, [Chat templates](https://huggingface.co/docs/transformers/chat_templating) (Transformers documentation). How templates are stored with the tokenizer and applied.
- Allal et al., _SmolLM2: When Smol Goes Big. Data-Centric Training of a Small Language Model_ (2025), [arXiv:2502.02737](https://arxiv.org/abs/2502.02737). How the two models used here were trained, including the instruction-tuning stage.
- Ouyang et al., _Training language models to follow instructions with human feedback_ (2022), [arXiv:2203.02155](https://arxiv.org/abs/2203.02155). Supervised fine-tuning on demonstrations is the first step of this recipe; the next lessons cover the rest.
