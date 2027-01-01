# Lesson code: rules for agents

Read the root [AGENTS.md](../AGENTS.md) first. This file adds what is specific to `lessons/`.
Lessons are Python, except module 14, which is Java: see [Java lessons](#java-lessons) at the end.

## Shape of a lesson folder

```
lessons/m04_transformer/l05_build_a_gpt/
├── __init__.py        one-line docstring
├── README.md          technical summary, how to run, expected output, GIF, link to the page
├── model.py …         the from-scratch implementation, in as few files as reads well
├── export.py          writes everything the page shows to web/public/data/<lessonId>/
└── test_*.py          fast, offline tests
```

Scaffold it with `pnpm new:lesson <lessonId>` instead of creating files by hand.

## Rules

- **Imports are absolute**: `from lessons.m04_transformer.l05_build_a_gpt.model import GPT`.
  Relative imports are a lint error. Import only from your own lesson, from `lessons.common`, and
  from third-party packages. Never import another lesson: if you need its model, export your own
  small version and link to that lesson.
- **Run things as modules from the repo root**: `uv run python -m lessons.<module>.<lesson>.export`.
- **Plumbing is shared, teaching code is repeated.** What a lesson teaches (a GPT, a chunker, a
  retriever) stays in its folder, even when another lesson has the same, so each one reads alone.
  What the reader need not study goes in `lessons/common`, which also offers `recorded` (replay a
  real model's replies), `browser_rng` (the site's random numbers) and `embedder` (MiniLM, cached).
- **Randomness** comes from `lessons.common.seeds`: `rng = seed_everything(0)` at the top of every
  script, then pass `rng` down. No `np.random.*` globals, no unseeded `torch` calls.
- **Exports** go through `lessons.common.export` (`write_json`, `write_tensors`). They enforce the
  budgets (5 MB per file, 15 MB per lesson), round floats, and stamp where the data came from.
  `export.py` exposes `main()` and runs under `if __name__ == "__main__":`. Running it twice gives
  byte-identical files. Commit the exported files.
- **Language models** go through `lessons.common.llm`. Tests use `ScriptedLLM` only. A demo that
  wants a real model calls `get_llm()` so `AIO_LLM=local` switches the backend.
- **Downloads** go through `lessons.common.data.fetch` with a SHA-256, land in `.cache/`, and are
  never needed by a default test run. Models come from Hugging Face by name; allowed ones are
  listed in `docs/PLAN.md` section 10.
- **Teaching code, not library code.** NumPy first; PyTorch when autograd or a real model is
  needed. Standard names from the papers (`logits`, `d_model`, `n_head`). Shape comments on tensor
  lines (`# (batch, time, d_model)`). Short functions in the order the lesson explains them. No
  cleverness that needs a paragraph to explain, no abstraction used once.
- **Regions.** Code shown on the page is pulled from the real file by the `CodeFromRepo` component.
  Mark it with `# region: name` and `# endregion`, keep a region under about 40 lines, and remember
  that renaming a region breaks the page (the doctor will tell you).
- **Tests** assert behavior a learner could check: shapes, a hand-computed value, a loss that goes
  down, agreement with the library version (`np.allclose` with PyTorch or scikit-learn). Whole
  lesson under 60 s; mark longer tests `@pytest.mark.slow`. Tests that write exports use the
  `tmp_data_dir` fixture.
- **Long training runs** (anything over a minute) happen in `train.py`, write checkpoints under
  `.cache/`, and `export.py` turns the checkpoint into site data. State the run time and hardware
  in the README.

## Java lessons

Module 14, "AI for Java programmers", teaches the same ideas from the JVM. Its lessons are marked
`"language": "java"` in `curriculum.json` and have no Python at all.

```
lessons/m14_java_ai/
├── pom.xml                      Maven parent and reactor: Java 21, JUnit, every version
├── common/                      helpers every Java lesson uses (aiinsideout.common)
└── l01_calling_models/          one Maven module per lesson
    ├── pom.xml  README.md
    ├── src/main/java/aiinsideout/m14_java_ai/l01_calling_models/   the code, and Export.java
    └── src/test/java/aiinsideout/m14_java_ai/l01_calling_models/   *Test.java
```

- **Scaffold** with `pnpm new:lesson <lessonId>`: it creates the module and adds it to the parent
  pom. `pnpm check:lesson <lessonId>` runs `mvn test` for that module in place of pytest.
- **The package is the lesson id**: `aiinsideout.m14_java_ai.l01_calling_models`. A lesson uses
  its own package, `aiinsideout.common` and third-party libraries, never another lesson.
- **Versions live in the parent pom** and nowhere else. A new dependency needs a reason in the
  status file, like everywhere else.
- **Exports** are a class named `Export` with a `main` that calls
  `aiinsideout.common.DataExport.writeJson(...)`. It writes the same `aio-data/1` files as the
  Python lessons, rounded and byte-reproducible. Commit the exported files.
- **Tests are JUnit, offline and under 60 s per lesson.** No test calls a real API: use a scripted
  model and recorded transcripts. A demo that calls a real service reads its key from the
  environment and says so in the README.
- **Regions** are marked `// region: name` and `// endregion`.
- **Teaching code**: records and plain classes, `java.net.http` before an SDK, the standard
  library before a framework, then the framework version next to it ("with real libraries").
- **Never commit `target/`.**
