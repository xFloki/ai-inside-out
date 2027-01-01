# Decision records

Short notes on choices that shape the repository: what was decided, why, and what would make us
revisit it. One file per decision, numbered in order, never rewritten: a decision that changes
gets a new record that supersedes the old one.

Template:

```markdown
# NNNN. Title

Status: accepted | superseded by NNNN · Date: YYYY-MM-DD · Decided by: who

## Context

## Decision

## Consequences

## Revisit when
```

| #                                   | Decision                                                     | Status                     |
| ----------------------------------- | ------------------------------------------------------------ | -------------------------- |
| [0001](0001-site-stack.md)          | Astro, MDX and Svelte 5 islands; plain CSS tokens            | accepted                   |
| [0002](0002-python-platform.md)     | One `uv` project, NumPy first, offline tests                 | accepted                   |
| [0003](0003-data-palette.md)        | One color per kind of thing, tokens only                     | accepted                   |
| [0004](0004-scenes-not-videos.md)   | Deterministic scenes captured to GIF and MP4; no video stack | accepted                   |
| [0005](0005-trunk-and-ownership.md) | Path ownership per block and a single integration trunk      | superseded by 0010         |
| [0006](0006-consistency-harness.md) | How many agents produce one consistent codebase              | accepted                   |
| [0007](0007-licenses.md)            | MIT for code, CC BY 4.0 for content                          | accepted, owner may change |
| [0008](0008-american-spelling.md)   | American spelling everywhere                                 | accepted                   |
| [0009](0009-java-lessons.md)        | Java lessons are pure Java, in one Maven reactor             | accepted                   |
| [0010](0010-main-is-the-trunk.md)   | `main` is the trunk, changed only by pull request            | accepted                   |
