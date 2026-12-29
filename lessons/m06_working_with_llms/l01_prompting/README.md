# Prompting

A prompt is all you tell a model about your task. This lesson takes one task, sending customer messages
to one of four support queues, and builds the prompt from five parts: a role, an instruction,
definitions, examples and a format rule. All 32 combinations were run on the same 40 messages with
Qwen3-1.7B, so you can see what each part does to the answers instead of guessing.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/working-with-llms/prompting/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m06_working_with_llms.l01_prompting.prompts      # the smallest and the largest prompt
uv run python -m lessons.m06_working_with_llms.l01_prompting.experiment   # the recorded scores
uv run python -m lessons.m06_working_with_llms.l01_prompting.controls     # why the definitions helped
uv run python -m lessons.m06_working_with_llms.l01_prompting.export       # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l01_prompting                # the tests
```

These take a few seconds and download nothing: the answers are committed in `recorded/`. To run
three of the prompts live, with the same model (Apache-2.0, a download of about 4 GB):

```bash
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m06_working_with_llms.l01_prompting.experiment
```

`record.py` repeats the whole experiment, which takes about 40 minutes on 4 CPU cores.

## Expected output

`experiment` prints exactly this (a test compares this block with the real output):

```text
Recorded run: Qwen/Qwen3-1.7B, 40 messages per prompt

prompt                                             usable correct mentions
bare                                                    0       0        3
instruction                                             0       0        6
instruction+format                                     40      13       13
instruction+examples+format                            39      33       33
instruction+definitions+format                         40      37       37
role+instruction+definitions+examples+format           40      38       38

Set AIO_LLM=local to run three of the prompts live on your machine.
```

`usable` means the answer is exactly one queue name. `correct` means it is also the right one.
`mentions` counts answers whose first queue name is the right one, even inside a quote of the customer's message
(answers are cut at 16 tokens, so long explanations often end before they name a queue).

## Files

| File                | What it is                                                                       |
| ------------------- | -------------------------------------------------------------------------------- |
| `prompts.py`        | The five parts, and the function that assembles them. Start here.                |
| `tickets.py`        | 40 messages with the right queue, and 4 more that serve as examples.             |
| `experiment.py`     | Strict scoring, running a prompt over all messages, and the recorded results.    |
| `controls.py` | Four control prompts: is it the facts, or only the list? |
| `with_libraries.py` | The chat template that turns messages into text, and a router for any model.     |
| `record.py`         | Runs the 32 prompts, 4 orders of the queue names and the 4 controls, on Qwen3-1.7B.             |
| `export.py`         | Writes `grid.json` and `label_order.json`, the data the interactive page shows.  |
| `test_prompting.py` | The prompt builder, the scoring, and the numbers the page quotes.                |

## What to notice

- **Well formed is not right.** An instruction with a format rule gives 40 usable answers out of 40,
  and 27 are wrong: the model says `billing` to almost everything.
- **Check why something helped.** Four lines that define the queues take the score from 13 to 37. Four lines that say nothing get 34, until the order changes: with `billing` last they fall to 21, and the real definitions get 40 (`controls.py`).
- **Order matters when information is missing.** Listing the same four names in another order moves
  the score between 13 and 25.

The messages were written for this lesson, and the scores belong to one small model with greedy
decoding. The method carries over to other models. The numbers do not.

## Go deeper

- [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), Claude API documentation.
- [Language Models are Few-Shot Learners](https://arxiv.org/abs/2005.14165), Brown et al. (2020).
- [Calibrate Before Use](https://arxiv.org/abs/2102.09690), Zhao et al. (2021).
- [Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design](https://arxiv.org/abs/2310.11324), Sclar et al. (2023).
