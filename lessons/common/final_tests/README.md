# Final tests: the training runs

The test "Training models" on the site shows six training runs that went wrong and asks what was
changed in each. This folder records them. All runs train the same small network on the same 8 × 8
pictures of digits. Each broken run differs from the healthy one by one thing, and two of them also run
for more steps, so that the effect has time to show.

```bash
uv run python -m lessons.common.final_tests.runs     # train all seven and print their numbers
uv run python -m lessons.common.final_tests.export   # write web/src/final-tests/runs.json
uv run pytest lessons/common/final_tests             # check what the test page says about them
```

Try it: add a `Setup` of your own to `runs.py`, with something else broken, and see whether a friend
can tell from the curve. The questions themselves are in `web/src/final-tests/`.
