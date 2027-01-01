# 0010. `main` is the trunk, changed only by pull request

Status: accepted · Date: 2026-12-30 · Decided by: the repository owner

## Context

Decision [0005](0005-trunk-and-ownership.md) made a thread branch the trunk while the first version
was built, and said what ends it: that version reaching `main`. It did on 30 December 2026.

## Decision

- **The trunk is `main`**, and it is protected. It changes only through a pull request, and the
  GitHub check "pnpm check" must pass before the merge.
- Each piece of work has its own branch, started from `origin/main` and named after what it does
  (`feat/…`, `fix/…`). It takes `main` with a merge. Still no rebase and no force-push.
- Path ownership per block stays as in 0005. `check-lessons.mjs --block` compares the branch with
  `origin/main`.

## Consequences

The gate runs on GitHub before anything reaches the trunk, so no integrator has to merge branches by
hand. `scripts/integrate.mjs`, which did that, is not part of this flow.

## Revisit when

Several blocks are built in parallel again and pull requests become the bottleneck.
