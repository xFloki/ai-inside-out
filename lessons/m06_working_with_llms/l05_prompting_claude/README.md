# Prompting Claude

The general rules of prompting hold for every model. This lesson adds what Anthropic documents about
Claude, checked on 2026-12-29: what a request may contain, how to mark its parts, and which old
habits to drop. You repair one request with eight problems, and then you test a prompt with cases
and checks instead of trusting your impression.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/working-with-llms/prompting-claude/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.request   # the repaired request
uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.lint      # the eight problems, found by code
uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.checks    # six cases, four checks, two prompts
uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.export    # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l05_prompting_claude              # the tests
```

None of these calls a model. The replies that `checks` reads were **written by hand** to show how
the checks behave. To replace them with real replies from Claude, use your own API key. This sends
12 requests and costs $0.51 at most:

```bash
AIO_ANTHROPIC_KEY=... uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.record --spend
uv run python -m lessons.m06_working_with_llms.l05_prompting_claude.export
```

The second command puts the new replies on the page. The key is read from the environment and is not written anywhere.

## Expected output

`lint` prints exactly this (a test compares this block with the real output):

```text
before: 8 problems
  advice  role      the system prompt does not say who reads the answer or where it goes
  error   sampling  temperature, top_p and top_k are not accepted
  advice  reason    a rule in capitals, without a reason
  advice  positive  the format says only what not to do
  error   prefill   the last message can't be the start of Claude's answer
  advice  tags      documents and question are not marked
  advice  last      the question comes before the documents
  advice  examples  no examples of a good answer
repaired: 0 problems
```

And `checks`, with the handwritten replies:

```text
Replies: written by hand (illustrative)

before        short       plain       fact        no promise
broken        FAIL        ok          ok          ok
seven weeks   ok          ok          ok          ok
refund date   ok          ok          ok          ok
Norway        ok          ok          FAIL        FAIL
changed mind  ok          ok          FAIL        ok
no tracking   ok          FAIL        ok          ok
2 of 6 replies pass every check

after         short       plain       fact        no promise
broken        ok          ok          ok          ok
seven weeks   ok          ok          ok          FAIL
refund date   ok          ok          ok          ok
Norway        ok          ok          ok          ok
changed mind  ok          ok          ok          ok
no tracking   ok          ok          ok          ok
5 of 6 replies pass every check
```

## Files

| File                       | What it is                                                                    |
| -------------------------- | ----------------------------------------------------------------------------- |
| `request.py`               | The request, with a switch for each repair. Start here.                       |
| `lint.py`                  | Finds the eight problems without a model.                                     |
| `replies.py`               | Six cases, and two sets of handwritten replies (illustrative).                |
| `checks.py`                | Four checks in code, and the comparison of the two versions.                  |
| `with_libraries.py`        | Sends a request with the `anthropic` library and reads the answer.            |
| `record.py`                | Records real replies with your API key.                                       |
| `export.py`                | Writes `workshop.json` and `checks.json`, the data the interactive page uses. |
| `test_prompting_claude.py` | All 256 combinations of repairs, the checks, and the numbers the page quotes. |

## What to notice

- **Two problems are errors, six are advice.** Claude Opus 5.6 refuses a request with `temperature`,
  or with the start of the answer already written. The rest only changes how well it works, and you
  have to measure that.
- **The last failure is the check's.** "We can't offer a refund" contains a forbidden word and
  promises nothing. Read every failure before you change the prompt.

## Go deeper

- [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), Claude API documentation.
- [Prompting Claude Opus 5.6](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6), what changes with this model.
- [Claude Opus 5.6 migration guide](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide), which parameters return an error.
- [Effort](https://platform.claude.com/docs/en/build-with-claude/effort), what each level is for.
