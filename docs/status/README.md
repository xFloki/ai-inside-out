# Status files

One file per block (`FH.md`, `FW.md`, `B04.md`, …), written only by the thread that owns the
block. The integrator reads them at every checkpoint, and they are how a new thread picks up a
block that another thread left. Create yours in your first commit, from this template:

```markdown
# B04 status

Branch: `claude/…` · Updated: 2026-12-29 03:10 Europe/Madrid

## Lessons

| Lesson                          | Python | Page        | Verify | Media    | Review              | State    |
| ------------------------------- | ------ | ----------- | ------ | -------- | ------------------- | -------- |
| m04_transformer/l05_build_a_gpt | done   | done        | pass   | captured | round 2, 0 must-fix | reviewed |
| m04_transformer/l06_generation  | done   | in progress | -      | -        | -                   | draft    |

## Decisions taken without asking

- …

## Dependencies added (and why)

- none

## Shared files touched (and why)

- none

## Kit candidates

- `ProbabilityBars` (in l06): animated bar list with a cutoff line. Also useful for sampling in m06.

## Known gaps

- …
```
