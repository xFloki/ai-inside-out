# Structured output

How can an API promise JSON that always parses? A language model writes one token at a time. Between
its scores and the choice, a grammar strikes out every token that would break the format. This
lesson builds that from scratch: a JSON Schema compiled to a state machine, a mask over the
vocabulary, and a decoding loop that runs on a 12-token toy and on Qwen3-1.7B.

![A model writes a support ticket token by token; at each step the grammar strikes out the tokens that would break the JSON](../../../web/public/media/m06_working_with_llms/l02_structured_output/grammar-mask.gif)

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/working-with-llms/structured-output/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m06_working_with_llms.l02_structured_output.grammar     # a schema as a state machine
uv run python -m lessons.m06_working_with_llms.l02_structured_output.constrain   # the toy model, token by token
uv run python -m lessons.m06_working_with_llms.l02_structured_output.extract     # the recorded results
uv run python -m lessons.m06_working_with_llms.l02_structured_output.export      # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l02_structured_output                # the tests
```

These take seconds and download nothing: the answers of the real model are committed in
`recorded/`. `record.py` repeats that run with Qwen3-1.7B (Apache-2.0, a download of about 4 GB, and about 30 minutes on 4 CPU
cores).

## Expected output

`extract` prints exactly this (a test compares this block with the real output):

```text
Recorded run: Qwen/Qwen3-1.7B, 24 messages per row

prompt               decoding     parses  valid  queue  urgent  order_id
asks for JSON        free             24     21     24       7        24
asks for JSON        constrained      24     24     24       7        24
never mentions it    free              0      0      0       0         0
never mentions it    constrained      24     24     19      15        20

One message: Someone signed in to my profile from another country. Lock it right now, please.
  free:        {\n  "queue": "account",\n  "urgent": true,\n  "order_id": null,\n  "summary": "Profile locked due to login from another country"\n}
  constrained: {"queue": "account", "urgent": true, "order_id": null, "summary": "Profile locked due to unauthorized access from another país"}
```

`parses` and `valid` are about the form. The other three compare each field with labels written by
hand.

## Files

| File                        | What it is                                                                                  |
| --------------------------- | ------------------------------------------------------------------------------------------- |
| `constrain.py`              | The mask, the decoding loop and the toy model. Start here.                                  |
| `grammar.py`                | Compiles a JSON Schema into a machine that reads one character at a time.                   |
| `extract.py`                | The prompt, and the checks: does it parse, does it fit the schema, is it right?             |
| `tickets.py`                | 24 customer messages with their labels.                                                     |
| `with_libraries.py`         | The same ticket through the Claude API, with a Pydantic class.                              |
| `real_model.py`             | Gives a Hugging Face model the two methods that `constrain.py` needs.                       |
| `record.py`                 | Runs Qwen3-1.7B on all messages, with and without the grammar.                              |
| `export.py`                 | Writes the data the interactive page shows.                                                 |
| `test_structured_output.py` | The machine, the mask, the recorded steps replayed through the grammar, the page's numbers. |

## What to notice

- **Valid is not right.** With the grammar all 24 tickets fit the schema, and `urgent` is right in 7.
- **A mask looks one token ahead.** The summary may hold 60 characters. With 6 left, the word
  "country" did not fit, and the model wrote "país".
- **The prompt still matters.** When it never mentions JSON, the grammar forces valid tickets out of
  the model, and four of them carry an order number that nobody gave: 12345.

The grammar covers a useful part of JSON Schema: flat or nested objects with fixed keys, enums,
booleans, integers, null and strings with a maximum length. Lists and recursive formats are left out.

## Go deeper

- [Efficient Guided Generation for Large Language Models](https://arxiv.org/abs/2307.09702), Willard and Louf (2023).
- [XGrammar](https://arxiv.org/abs/2411.15100), Dong et al. (2024).
- [Let Me Speak Freely?](https://arxiv.org/abs/2408.02442), Tam et al. (2024).
- [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs), Claude API documentation.
