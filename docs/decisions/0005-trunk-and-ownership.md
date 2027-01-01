# 0005. Path ownership per block and a single integration trunk

Status: superseded by [0010](0010-main-is-the-trunk.md) · Date: 2026-12-29 · Decided by: FH with the coordinator

## Context

The first version of the course is built in one night by about twenty agent threads working at
the same time, with nobody awake to review pull requests. Sessions may only push to their own
branch, and the repository owner did not authorize pushing to `main`.

## Decision

- Work is split into **blocks** that own disjoint paths (`docs/CONVENTIONS.md`, section 3). There
  is no shared registry file to edit: navigation is generated from the content.
- **The trunk is the branch `claude/project-thread-dj56k0`.** Every thread pushes to its own
  branch and merges the trunk into it often. One integrator merges thread branches into the trunk
  with `scripts/integrate.mjs`, which refuses a branch that touches paths outside its block or
  that fails the lesson doctor, and runs the gate after merging.
- Merge only: no rebase, no force-push.
- `main` receives the trunk through one pull request, reviewed by the owner.

## Consequences

No merge conflicts between lesson threads by construction; the only contended files are the
lockfiles, which only their owners commit. The integrator is a single point of flow, so it merges
often. After the first build is merged, `main` is the trunk and normal pull requests apply
(`CONTRIBUTING.md`).

## Revisit when

The initial build is merged into `main` (then this record is superseded by the usual
pull-request flow).
