# 0006. How many agents produce one consistent codebase

Status: accepted · Date: 2026-12-29 · Decided by: FH, at the owner's request

## Context

The repository owner asked what people use in repositories written mostly by AI agents to keep the
code consistent, and asked for it to be put in place here and used by the agents that build the
course. About twenty agent threads write lessons in parallel; a later contributor, human or agent,
should produce work that fits without having been in the room.

What current practice converges on (sources below, read in December 2026):

1. **A short instruction file that is a map, not a manual.** Document only what cannot be
   inferred from the code; tie every line to a failure it prevents; nest files at real boundaries
   so rules load only where they apply. Long, generated context files make agents worse.
2. **Move rules from prose into tools.** A rule that agents keep breaking becomes a linter rule,
   a type check or a structural test. "Lint green" is the definition of done.
3. **Linters written for agents**: precise messages that say how to fix, autofix where possible,
   new rules as warnings first and errors once tuned, explicit and reviewed waivers.
4. **Guides before, sensors after.** Instructions, templates and a golden example steer the work;
   tests, linters, type checks and browser checks verify it after every pass, quiet on success
   and detailed on failure, instead of trusting the agent's own report.
5. **The same checks at every distance**: at edit time, at commit, in CI.
6. **An independent evaluator after the deterministic checks**: a reviewer that did not write the
   work, with least-privilege tools, a rubric and a way to fail the work.
7. **Every mistake becomes a permanent fix**: a rule, a check or a template change, so it is not
   made twice. The harness is versioned, reviewed and pruned like code.

## Decision

| Mechanism                                                      | Here                                                                                                                                                                                                                                                     |
| -------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Map, not manual; nested at boundaries                          | `AGENTS.md` (one screen), `lessons/AGENTS.md`, `web/AGENTS.md`; each `CLAUDE.md` only imports its `AGENTS.md`; details live in `docs/`                                                                                                                   |
| Golden example and scaffolder instead of prose about structure | the reference lesson `m01_learning_from_data/l01_linear_regression`; `pnpm new:lesson` creates every file from `scripts/templates/` and marks what is left with `TODO(scaffold)`                                                                         |
| One source of truth for structure                              | `curriculum.json` (ids, order, owning block); navigation is generated, no registry to edit                                                                                                                                                               |
| Custom linter with remediation messages                        | the lesson doctor, `scripts/check-lessons.mjs`: 29 rules on structure, ownership, colors, links, budgets, spelling; every finding says how to fix it; waivers are inline, need a reason, and are visible to reviewers; the doctor has its own test suite |
| Deterministic gate                                             | `pnpm check` and `pnpm check:lesson <id>`: ruff, prettier, pytest (offline), doctor, `astro check`, Vitest, site build, browser verify                                                                                                                   |
| Same checks at every distance                                  | after each edit (`.claude/settings.json` hook → `scripts/hooks/after-edit.mjs`), at commit (`lefthook.yml`, which also formats), in CI (`.github/workflows/ci.yml`)                                                                                      |
| Runtime sensors for visual work                                | `pnpm verify` (headless Chrome, console errors, screenshots in three variants) and `pnpm capture`; the builder must open the screenshots                                                                                                                 |
| Independent evaluators                                         | agents `lesson-reviewer` (runs the code, recomputes numbers) and `visual-reviewer` (looks at screenshots and frames), read-only tools, given the lesson id only                                                                                          |
| Explicit definition of done and stop conditions                | `docs/CONVENTIONS.md` section 8; at most five gate rounds per failure and three review rounds, leftovers recorded as known gaps                                                                                                                          |
| Procedures as skills                                           | `.claude/skills/`: `build-lesson`, `review-lesson`, `capture-media`                                                                                                                                                                                      |
| Ownership instead of coordination                              | disjoint paths per block, checked by the doctor (`--block`) and by the integrator's merge tool (decision 0005)                                                                                                                                           |
| Memory outside the conversation                                | `docs/status/<block>.md` per block, decision records here                                                                                                                                                                                                |
| Mistakes become rules                                          | a problem that reviewers find twice in different blocks becomes one line in `AGENTS.md` or a doctor rule, added by the integrator                                                                                                                        |

Two things were tried and scoped down:

- The edit-time hook only fires when a Claude Code session is started inside the repository
  folder. The commit hook and CI are the gate; the edit hook is a shortcut. It formats Python but
  only reports on other files, because reformatting a file under an agent makes its next edit miss.
- Skills and agents under `.claude/` are picked up when a session works inside the repository
  folder, but a session that starts one folder above may not have them at first. `AGENTS.md`
  therefore says to read the file and follow it when a skill or agent is not registered.

## Consequences

Most structural drift is caught by a tool within seconds and explained in the terminal. Review
effort goes to what tools cannot judge: correctness of explanations, whether a piece teaches, how
a page looks. The cost is a harness to maintain; rules that stop earning their place should be
removed, not accumulated.

## Revisit when

A doctor rule produces false positives twice (fix or remove it), or reviewers keep finding a kind
of problem no rule covers (add one).

## Sources

- Alvin Sng, Factory, "Using Linters to Direct Agents" (September 2025):
  <https://factory.com/news/using-linters-to-direct-agents>
- Jaya Simha Reddy Nandyala and Prabina Pani, Thoughtworks, "Engineering the harness: A practical
  pattern for reliable coding agents" (September 2026):
  <https://thoughtworks.com/insights/blog/architecture/engineering-the-harness-a-practical-pattern-for-reliable-coding-agents>
- Adobe, "AI repo harness guide", reading list:
  <https://opensource.adobe.com/ai-repo-harness-guide/READING/>. Through it: Gloaguen et al.,
  "Evaluating AGENTS.md" (2026), on generated context files lowering task success; OpenAI,
  "Harness Engineering", on the instruction file as a table of contents; Spotify, "Background
  Coding Agents: Predictable Results Through Strong Feedback Loops" (2025), on independent
  verifiers; Mitchell Hashimoto, "My AI Adoption Journey" (2026), on turning each agent mistake
  into a permanent fix. These four were read as summarized by the guide, not in the original.
- Claude Code documentation for hooks and subagents: <https://code.claude.com/docs/en/hooks.md>,
  <https://code.claude.com/docs/en/subagents.md>
