# Coding agents and computer use

> Module 8, Agents · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/agents/coding-and-computer-use/)

A tiny coding agent fixes a real bug in a sandboxed project, with real test runs deciding each
step, and a second agent drives a toy screen with screenshots and clicks. You will see that both
are the agent loop from lesson 1 with different tools, and what skills add to it.

## What is here

| File                              | What it does                                                                             |
| --------------------------------- | ---------------------------------------------------------------------------------------- |
| `agent.py`                        | The agent loop both agents share, with a step log and the context size after each step   |
| `sandbox.py`                      | `Workspace`: a temporary folder the agent cannot leave, and a test runner with a timeout |
| `tools.py`                        | `list_files`, `read_file`, `edit_file` (exact match, exactly once) and `run_tests`       |
| `project.py`                      | The buggy project: `paging.py`, its five tests, the tempting wrong fix and the right one |
| `skills.py`, `skills/`            | Agent Skills: metadata in the system prompt, instructions loaded on demand               |
| `coding_agent.py`                 | The coding agent's run: load a skill, reproduce, read, fix, rerun, fix again             |
| `computer_use.py`                 | A toy settings screen driven by `screenshot`, `left_click` and `type`                    |
| `export.py`                       | Writes both runs to `web/public/data/m08_agents/l06_coding_and_computer_use/`            |
| `test_coding_and_computer_use.py` | Path confinement, the edit contract, real test runs before and after, skills, clicks     |

## Run it

```bash
uv run python -m lessons.m08_agents.l06_coding_and_computer_use.coding_agent   # the coding agent
uv run python -m lessons.m08_agents.l06_coding_and_computer_use.computer_use   # the computer-use agent
uv run python -m lessons.m08_agents.l06_coding_and_computer_use.export         # regenerate the page's data
uv run pytest lessons/m08_agents/l06_coding_and_computer_use                   # tests
```

Expected output of `coding_agent`:

```text
 1  thought: Failing tests: there is a skill for that.
 1  load_skill(name='fix-failing-test')
      -> 5. **Repeat** from step 2 while anything fails. Stop when every test passes, and say wha   [context: 328 tokens]
 2  thought: The skill says to reproduce first. Running the tests.
 2  run_tests()
      -> 2 failed, 3 passed   [context: 588 tokens]
 3  thought: 2 tests fail: test_page_count_rounds_up and test_last_page_holds_the_leftovers. Let me see what is here.
 3  list_files()
      -> test_paging.py   [context: 623 tokens]
 4  thought: The tests import from paging.py. Reading it.
 4  read_file(path='paging.py')
      ->  17 |     return page(items, page_count(len(items), per_page), per_page)   [context: 793 tokens]
 5  thought: page_count floors the division, so 7 items at 3 per page give 2. Add a page.
 5  edit_file(path='paging.py', old='    return n_items // per_page', new='    return n_items // per_page + 1')
      -> Edited paging.py at line 6.   [context: 848 tokens]
 6  thought: Rerunning the whole suite.
 6  run_tests()
      -> 1 failed, 4 passed   [context: 1000 tokens]
 7  thought: The two failures are gone, but test_page_count_when_items_fill_the_pages now fails with `assert 3 == 2`. Adding 1 is wrong when the items fill the pages exactly. Round up instead.
 7  edit_file(path='paging.py', old='    return n_items // per_page + 1', new='    return (n_items + per_page - 1) // per_page')
      -> Edited paging.py at line 6.   [context: 1085 tokens]
 8  thought: Rerunning the whole suite.
 8  run_tests()
      -> 5 passed   [context: 1116 tokens]
 9  answer: Fixed: 5 tests pass, 0 fail. page_count used floor division, so a partly filled last page was not counted. It now rounds up.

paging.py now says: return (n_items + per_page - 1) // per_page
```

The model is scripted: each turn is a small function that reads the real result of the previous
tool call and picks the next action. The files are really edited and the tests really run, so
every observation in the log is genuine.

## How it works

A coding agent is the agent loop with four tools: list files, read a file, edit a file, run the
tests. Nothing about the model changes. What changes is the feedback: a failing test is a precise,
machine-checked description of what is wrong, and it goes straight back into the context.

The run shows why that matters. The first fix, `n_items // per_page + 1`, repairs both failing
tests and breaks one that passed (6 items at 3 per page became 3 pages). No amount of rereading its
own edit would tell the agent that. The second test run does, with `assert 3 == 2`. The fix that
holds is rounding up:

```text
pages = (n_items + per_page - 1) // per_page
```

Two details carry over to real coding agents. `edit_file` takes the exact text to replace and
refuses unless it matches exactly once, so an edit based on a misremembered line is refused. And the
workspace resolves every path and rejects anything outside its folder. That check is a convenience,
not a wall: real agents run in a container or a virtual machine.

Skills add instructions without spending context on them up front. The system prompt carries only
the names and descriptions of both skills (88 tokens). The body of the one the task needs (172
tokens) enters the context when the agent calls `load_skill`; the other never does.

Computer use is the same loop again. The observation is a screenshot and the actions are clicks at
pixel coordinates, so the agent can miss, and only the next screenshot shows it. Here the
screen reports itself as text with positions; a real model has to find the box in the pixels of an image.

## Go deeper

- John Yang, Carlos E. Jimenez, Alexander Wettig, Kilian Lieret, Shunyu Yao, Karthik Narasimhan and
  Ofir Press, _SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering_ (2024),
  [arXiv:2405.15793](https://arxiv.org/abs/2405.15793). How the design of the
  tools, with the same model, changes how many problems the agent solves.
- [Agent Skills specification](https://agentskills.io/specification). The `SKILL.md` format and the
  three levels of progressive disclosure used here.
- Anthropic, [Computer use tool](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool).
  The real action set and the safety guidance. As of December 2026 the newest version is the
  `computer_toolset_20260801` toolset with 17 member tools.
