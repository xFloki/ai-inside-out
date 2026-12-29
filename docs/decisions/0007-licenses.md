# 0007. MIT for code, CC BY 4.0 for content

Status: accepted, the repository owner may change it · Date: 2026-12-29 · Decided by: planning thread

## Context

An open-source course needs a license from the first commit. The owner was not available to
choose when the build started.

## Decision

- Source code (Python, TypeScript, Svelte, Astro, scripts, configuration): **MIT**, in `LICENSE`.
- Lesson text, figures, screenshots, GIFs and videos: **CC BY 4.0**, described in
  `LICENSE-CONTENT`, which links to the legal code instead of reproducing it.
- Third-party models and datasets keep their own licenses, and each lesson README names them.
  Models with restrictive or non-commercial licenses are not used (`docs/PLAN.md`, section 10).

## Consequences

Anyone can reuse the code and adapt the lessons with attribution, which fits a teaching project.

## Revisit when

The owner prefers another license; it is cheap to change before outside contributions arrive.
