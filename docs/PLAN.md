# AI Inside Out — build plan

Plan for the open-source, didactic AI repository `github.com/xFloki/ai-inside-out`.
Written 2026-12-29 ~00:45 Europe/Madrid. The night's deadline is ~10:00 Europe/Madrid.
Everything in the repository is in English (the project owner, 00:30). All times below are Europe/Madrid.

> **Amended 2026-12-29 01:00 (FH).** This is the repository copy of the plan and the one to follow. One change from the original: threads cannot push to `main`, so the git flow in 5.3 uses a trunk branch that the integrator merges into, and the project owner receives a single pull request to `main` in the morning. A machine-readable form of sections 7 and 8 is in `curriculum.json`.

**How to read this:** sections 1–6 are the contract every building thread works under. Section 7 is the curriculum. Section 8 splits it into blocks a single thread can own, in priority order. Section 9 is how refinement loops run. Section 10 lists what was verified in the cloud container tonight, so nobody has to rediscover it.

---

## 1. What we are building

A course that explains AI by opening it up: every concept comes with (a) a clear technical explanation, (b) small runnable code written from scratch, and (c) an interactive piece that shows what is happening inside, which can also be exported as a GIF or video.

Three surfaces, one source of truth each:

| Surface          | Where                                          | Role                                                                                                        |
| ---------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| Interactive site | `web/` (static, deployable to GitHub Pages)    | The main way to learn. Lesson pages with interactive pieces.                                                |
| Runnable code    | `lessons/` (Python, `uv`)                      | From-scratch implementations, tests, and the scripts that produce the data the site shows.                  |
| GitHub face      | `README.md` + one README per module and lesson | Course map, GIFs captured from the site, how to run. Technical summaries that link to the full lesson page. |

Principles that decide trade-offs:

1. **Play first.** The interactive piece appears near the top of a lesson, before the theory.
2. **Real numbers.** Everything a piece shows comes from code in this repo (a model that ran, an export script). Anything hand-made for clarity is labeled "illustrative" in the piece frame.
3. **From scratch, then for real.** First the minimal implementation that shows the mechanism, then how the same thing is done with today's libraries.
4. **One idea per lesson.** 900–1,800 words. If it needs more, it is two lessons.
5. **A coherent site at any stopping point.** Lessons that are not built yet show as "planned" in the course map, generated from the curriculum manifest. Nothing links to a missing page.

Decisions taken tonight that the project owner can reverse in the morning (none blocks the build):

- Licence: MIT for code, CC BY 4.0 for text and figures.
- Hosting: GitHub Pages through GitHub Actions. It starts working when the project owner makes the repo public and sets Settings → Pages → Source to "GitHub Actions". Base path is configurable, so Cloudflare or another host also works.
- Site name: "AI Inside Out".
- No separate video stack. Animations live on the site as seekable scenes, and a script captures them to MP4/GIF. Long narrated videos are a later phase.
- Each thread pushes to its own branch and the integrator merges those branches into one trunk branch (see 5.3). No per-lesson pull requests, because nobody is awake to review them and the ownership rules keep threads out of each other's files. `main` receives everything through a single pull request in the morning.

---

## 2. Stack (all verified in the container, see section 10)

**Site**

- Astro 7.5 (static output) + `@astrojs/mdx` 8 + Svelte 5 islands (`@astrojs/svelte` 9). Lessons are MDX in a content collection.
- Markdown through the `unified` processor from `@astrojs/markdown-remark` with `remark-math` + `rehype-katex`. Astro 7's default processor (Sätteri) does not render KaTeX on its own, and passing `remarkPlugins` directly to `markdown` fails the build.
- TypeScript pinned to `^6` (`@astrojs/check` rejects TypeScript 7).
- Svelte 5 runes (`$state`, `$derived`, `$props`), `Tween`/`Spring` from `svelte/motion`. SVG rendered by Svelte, Canvas 2D above ~2,000 marks. D3 only as math helpers (`d3-scale`, `d3-shape`, `d3-array`, `d3-interpolate`, `d3-force`), never for DOM manipulation.
- Plain CSS with custom properties and Svelte scoped styles. No Tailwind and no UI library, so the look is ours and threads cannot diverge through utility classes.
- Fonts self-hosted through Fontsource packages.
- `@huggingface/transformers` 4.4 (Transformers.js) for optional live models in the browser. Always loaded lazily after a click that states the download size, and always with a precomputed fallback so every piece works with no model download.
- Tests: Vitest for `web/src/lib/**`. Browser checks and media capture with `playwright-core` driving the installed Chrome (`executablePath: '/usr/bin/google-chrome'`, `--no-sandbox`).

Why Svelte rather than React: less code per animated SVG, built-in tweening, smaller islands, and it is what the best-known explainers (Transformer Explainer, CNN Explainer) use.

**Code**

- Python ≥ 3.11 managed with `uv`. One root `pyproject.toml`, package `lessons` (hatchling, editable).
- NumPy first, PyTorch when autograd or real models are needed, `transformers` / `sentence-transformers` / `tokenizers` for real models, `pytest`, `ruff` (lint + format).
- LLM-dependent lessons (RAG, tools, agents) go through `lessons/common/llm.py` with four backends: `ScriptedLLM` (deterministic, used by all tests), `LocalLLM` (Hugging Face model on CPU, default `Qwen/Qwen3-0.6B`, override with `AIO_LOCAL_MODEL`), `OpenAICompatibleLLM` (Ollama, llama.cpp server, any compatible endpoint), `AnthropicLLM` (Claude API; the thread that writes it must follow the `claude-api` skill for current model ids and usage). No thread has an API key tonight, so recorded traces come from `LocalLLM` (use `Qwen/Qwen3-1.7B` for recordings) or are labeled illustrative.

**Animation and video**

- Every star piece is a deterministic scene: its picture is a function of a time or step value, never of wall-clock timers. That gives play, pause, step and scrub for the learner, and exact frame capture for us.
- `pnpm capture <lessonId>` opens the piece in capture mode, seeks frame by frame, screenshots, and assembles MP4 + GIF + poster PNG with the system `ffmpeg`. (Playwright's own `recordVideo` does not work in the container.)
- READMEs embed the GIFs. Keep each GIF under 4 MB (≤ 8 s, 12 fps, 720 px wide).

---

## 3. Visual direction

The foundation web thread must load the `frontend-design` and `dataviz` skills, turn this into `docs/DESIGN.md` plus CSS tokens, and lock it before section threads start web work.

**Concept: paper and instruments.** Prose reads like a well-set technical book on warm paper. Every interactive piece sits inside an "instrument": a dark framed panel with a fine grid, a title strip, and physical-feeling controls, like a bench oscilloscope set into the page. The contrast between calm page and glowing instrument is the identity of the site, in both light and dark themes (in dark theme the page goes dark and instruments keep a distinct, slightly raised surface).

**The data palette.** One colour per kind of thing, used identically in every piece, figure and inline highlight across the whole course. This is the strongest consistency device we have: after two lessons the learner reads the colours without a legend.

| Token           | Meaning                                  | Starting hue |
| --------------- | ---------------------------------------- | ------------ |
| `--c-token`     | text, tokens, raw input                  | amber        |
| `--c-vector`    | embeddings, activations, hidden states   | cyan         |
| `--c-attention` | attention, connections, retrieval links  | magenta      |
| `--c-param`     | weights, parameters                      | blue         |
| `--c-grad`      | loss, error, gradients                   | red-orange   |
| `--c-prob`      | probabilities, outputs, predictions      | green        |
| `--c-tool`      | tools, external systems, agents' actions | violet       |

Exact values are chosen by the foundation thread and validated for contrast and colour-blind separation on both surfaces. Lesson components may only use tokens, never raw colour values (the lesson doctor enforces it).

**Type.** Fraunces (variable) for headings, Atkinson Hyperlegible Next for body, JetBrains Mono for code and for every number or label inside an instrument. All three exist as Fontsource packages.

**Layout.** Reading column of about 68 characters. Pieces may break out to 1,100 px. A scrollytelling layout (piece pinned, steps scroll past) is part of the kit. Every piece works at 360 px wide.

**Motion.** Movement explains a change of state or it is removed. Respect `prefers-reduced-motion`: scenes stay steppable.

**Every piece has:** a title, a one-line "try this" prompt, keyboard-reachable controls, a reset button, a badge that says "real data" or "illustrative", and a link to the code that produced its data.

---

## 4. Repository layout

One lesson id is used everywhere: `mNN_module/lNN_lesson`, for example `m04_transformer/l05_build_a_gpt`. The URL is derived from it by dropping the prefixes and turning `_` into `-`: `/transformer/build-a-gpt/`.

```
ai-inside-out/
├── README.md                      course map, GIFs, quick start
├── AGENTS.md  CLAUDE.md           instructions for AI agents (CLAUDE.md only imports AGENTS.md)
├── LICENSE  LICENSE-CONTENT  CONTRIBUTING.md
├── package.json                   root scripts only; delegates to web/ and uv   (owner: FH)
├── pyproject.toml                 one Python project for all lessons             (owner: FH)
├── lefthook.yml  .editorconfig  .gitignore  .gitattributes
├── .github/workflows/             ci.yml, pages.yml
├── .claude/                       settings.json (hooks), skills/, agents/
├── docs/
│   ├── PLAN.md                    copy of this file
│   ├── CONVENTIONS.md             sections 4–6 of this plan, kept current
│   ├── DESIGN.md                  visual system and kit reference
│   ├── WRITING.md                 voice, terminology, lesson anatomy
│   ├── decisions/NNNN-title.md    short decision records
│   └── status/<block>.md          one file per block, written only by its owner
├── scripts/                       check-lessons, new-lesson, check-links (owner: FH)
├── lessons/                       Python package
│   ├── common/                    llm.py, data.py, export.py, seeds.py
│   └── m04_transformer/
│       ├── README.md              module summary
│       └── l05_build_a_gpt/
│           ├── README.md          technical summary, how to run, expected output, GIF, link to page
│           ├── model.py …         from-scratch implementation
│           ├── export.py          writes the data the site shows
│           └── test_*.py
└── web/                           self-contained Astro project                   (owner: FW)
    ├── astro.config.mjs  package.json  tsconfig.json
    ├── scripts/                   verify.mjs, capture.mjs
    ├── public/data/<lessonId>/    exported JSON / binary
    ├── public/media/<lessonId>/   captured GIF / MP4 / PNG
    └── src/
        ├── content/lessons/m04_transformer/l05_build_a_gpt.mdx
        ├── lessons/m04_transformer/l05_build_a_gpt/*.svelte|ts   lesson-owned components
        ├── lessons/m04_transformer/_shared/                      module-owned shared code
        ├── kit/                   shared components (owner: FW)
        ├── lib/core/              rng, math, data loader, formatters (owner: FW)
        ├── data/curriculum.ts     manifest of all modules and lessons (owner: FW, from section 7)
        ├── layouts/  pages/  styles/
```

Python is run as `uv run python -m lessons.m04_transformer.l05_build_a_gpt.train` or by path; imports are absolute (`from lessons.m04_transformer.l05_build_a_gpt.model import GPT`). Folder names must be valid Python identifiers, which is why they use `m04_` and underscores. Do not name anything `code` (it shadows a standard-library module).

---

## 5. Conventions for parallel work

### 5.1 Ownership

- A block owns the lesson ids assigned to it in section 8, which means exactly these paths: `lessons/<lessonId>/**`, `web/src/content/lessons/<lessonId>.mdx`, `web/src/lessons/<lessonId>/**`, `web/public/data/<lessonId>/**`, `web/public/media/<lessonId>/**`, the module `_shared/` folder and module README if it is the first block listed for that module, and `docs/status/<block>.md`.
- Everything else is shared and belongs to a foundation thread (FW: `web/` outside lesson paths; FH: the rest). A section thread does not edit shared files.
- There is no registry to edit. Navigation, the course map and "next lesson" links are generated from the content collection and `curriculum.ts`. A lesson exists when its MDX exists with `draft: false`.
- Need something from the kit that is missing? Build it inside your lesson folder and list it under "Kit candidates" in your status file. The integrator promotes repeated ones. If a kit bug blocks you, make the smallest fix, commit it alone as `fix(kit): …`, and note it in your status file.
- No block waits on another block. If lesson A would like data from lesson B's model, lesson A exports its own small version and links to B.

### 5.2 Dependencies and generated files

- npm and Python dependencies are fixed by the foundation threads. Adding one needs a real reason; if you add one, write a line in your status file. On a lockfile conflict, take the trunk's version and re-run the install.
- `uv.lock` is committed by the integrator at the end, not by section threads.
- Data files: JSON for small data, `Float32`/`Int8` `.bin` plus a JSON manifest for weights. At most 5 MB per file and 15 MB per lesson. No Git LFS. Every data file is reproducible with `uv run python -m lessons.<id>.export` and seeded.

### 5.3 Git

- **The trunk is the branch `claude/project-thread-dj56k0`**, not `main`. Sessions may only push to their own branch, so nobody pushes to `main` tonight; the project owner merges the trunk into `main` with one pull request in the morning. Only the integrator (FH, later X1) pushes to the trunk.
- **Every other thread works on, and pushes to, its own session branch.** Start, and then again before each lesson and before each push, by taking the trunk: `git fetch origin claude/project-thread-dj56k0 && git merge --no-edit FETCH_HEAD`. That is how the harness and the kit reach you.
- **The integrator merges thread branches into the trunk** whenever a branch has a finished milestone or lesson, and at least at every checkpoint. It merges whatever is on your branch, so push only commits that pass the checks (5.5). Your first commit creates `docs/status/<block>.md`, which is how the integrator knows which branch belongs to which block.
- Merge, never rebase or force-push: rewritten history breaks the integrator's merges. Small commits, Conventional Commits with the block as scope: `feat(B04): sampling playground`, `fix(kit): …`, `docs(B04): …`. Push at least once per finished lesson so a thread that dies loses little.
- If GitHub access is missing in a thread: work in a local clone, then write `git bundle create /mnt/project-files/bundles/<block>.bundle HEAD` and say so in the thread. The integrator merges bundles.

### 5.4 Language and naming

- All prose, comments, identifiers and UI text in English. Standard ML names for standard things (`logits`, `embedding`, `attention`), so the code maps to papers and libraries.
- Voice: second person, direct, concrete numbers, no hype. Define a term the first time it appears and link it to the glossary with the `Term` component. Details in `docs/WRITING.md`.
- Claims about current products, models or prices must be checked with a web search and dated ("as of December 2026"). Papers are cited with title, authors and year, and an arXiv id only when verified.

### 5.5 Definition of done for a lesson

A lesson is done when all of these hold. The first five are checked by `pnpm check:lesson <lessonId>` from the repo root.

1. `ruff check` and `ruff format --check` pass; `pytest lessons/<lessonId>` passes without network and in under 60 s (mark longer tests `slow`).
2. `astro check`, Vitest and `astro build` pass.
3. The lesson doctor passes (structure, ownership, tokens-only colours, base-path-safe links, data budgets).
4. `pnpm verify <lessonId>` passes: the page loads in headless Chrome with no console errors, every island hydrates, and screenshots are written for desktop, 360 px mobile and dark theme.
5. Star pieces have captured media, and the lesson README embeds the GIF.
6. The thread has looked at the screenshots itself (open the PNGs) and fixed what looks wrong.
7. The review loop in section 9 ended with zero must-fix findings.
8. `docs/status/<block>.md` is updated.

---

## 6. Foundation phase

Two threads start at the same time. They own disjoint paths, so they do not wait for each other. **Section threads may start as soon as milestone F0 is pushed**: they work Python-first (implementation, tests, export scripts), and move to the web part when FW reaches W1.

### FH — harness and Python platform (owns everything outside `web/`)

Purpose: the mechanisms that keep twenty agents producing one consistent codebase. Research behind the choices is summarised in 6.3.

- **F0 (first 15 minutes, push immediately):** folder skeleton from section 4; `pyproject.toml` with the full dependency set (numpy, torch, matplotlib, scikit-learn, transformers, tokenizers, sentence-transformers, huggingface_hub, tqdm; groups `dev`: pytest, ruff; `api`: anthropic, openai; `mcp`: mcp); `lessons/common/llm.py` with the interface and `ScriptedLLM`; `lessons/common/{data,export,seeds}.py`; root `package.json` with the script names below; licences; `docs/PLAN.md`; `docs/CONVENTIONS.md`; a first `AGENTS.md`.
- **H1:** `AGENTS.md` kept short as a map: layout that cannot be inferred, exact commands with working directory, ownership rules, generated and restricted files, definition of done. It points to `docs/` instead of copying it. `CLAUDE.md` contains only `@AGENTS.md`. Nested `web/AGENTS.md` and `lessons/AGENTS.md` (each with a one-line `CLAUDE.md`) hold stack-specific rules, written together with FW for the web one.
- **H2:** `docs/WRITING.md` (voice, terminology list, lesson anatomy from 6.4) and `CONTRIBUTING.md`.
- **H3: lesson doctor** (`scripts/check-lessons.mjs`), a structural linter whose error messages say how to fix the problem. It checks: frontmatter schema; required sections in order; at least one piece; every `CodeFromRepo` region exists; a matching `lessons/<id>/` with README, tests and export script when data exists; data budgets; no raw colours in lesson components; internal links and asset URLs go through the base-path helpers; no imports across lesson folders except `_shared`, `kit` and `lib/core`; changed files stay inside the block's ownership globs (`--block B04` compares against the trunk); word count range; no link to a missing page.
- **H4:** `scripts/new-lesson.mjs <lessonId>` scaffolds all files of a lesson from templates (MDX, component folder, Python package, test, export, README). `pnpm check` (everything) and `pnpm check:lesson <id>` (scoped: only that lesson's tests plus build and doctor).
- **H5:** `lefthook.yml` pre-commit (ruff format, prettier, doctor on staged lessons). `.claude/settings.json` with a PostToolUse hook that formats the edited file; verify that it fires in a cloud thread, and if it does not, lefthook and CI remain the gate. `.github/workflows/ci.yml` runs `pnpm check`; `pages.yml` builds and deploys the site.
- **H6: project skills and agents** in `.claude/`: skill `build-lesson` (the step-by-step for a lesson, pointing at the reference lesson), skill `review-lesson` (the rubric of section 9), skill `capture-media`; agents `lesson-reviewer` and `visual-reviewer` for the refinement loops.
- **H7:** `docs/decisions/` seeded with the decisions in this plan (stack, palette, trunk-based git, no video stack).
- Afterwards FH becomes the **integrator** (block X1, section 8).

Root script names (fixed now so both threads agree): `setup`, `dev`, `build`, `check`, `check:lesson`, `new:lesson`, `verify`, `capture`, `test:py`, `test:web`, `lint`, `format`.

### FW — web platform, kit and reference lesson (owns `web/`)

- **W0 (first 30 minutes, push):** Astro project that builds with the config in section 10, content collection schema, base-path helpers (`href()`, `asset()`, `loadData()`), `curriculum.ts` generated from section 7, a lesson layout, a placeholder landing page with the course map.
- **W1 (target 02:30): design system and kit, locked.** CSS tokens, typography, light and dark themes, `docs/DESIGN.md`, and these components with a documented props API and a `/kit/` gallery page that shows each one:
  - Frame and time: `Piece` (the instrument frame), `Scene` + `Step` (timeline with play, pause, step, scrub, keyboard; registers itself for capture), `Scrolly`.
  - Data views: `Heatmap`, `TokenStrip`, `BarList`, `LineChart`, `Scatter` (canvas, pan, zoom, hover), `NetworkDiagram`, `FlowDiagram` (boxes with animated messages: pipelines, agent loops, protocols).
  - Controls: `Slider`, `Toggle`, `Segmented`, `Button`.
  - Prose: `Callout`, `Term`, `Figure`, `Quiz`, `Exercise`, `CodeFromRepo` (shows a named region of a real file under `lessons/`, read at build time, so page code cannot drift from tested code; regions are marked `# region: name` / `# endregion`).
- **W1 also:** `web/scripts/verify.mjs` and `capture.mjs`. Capture contract: a piece registers `window.__aio.pieces[id] = { duration, seek(t), ready }`; `?capture=<id>` renders only that piece at 1280×720.
- **W2 (with W1): the reference lesson**, `m01_learning_from_data/l01_linear_regression`, complete to the definition of done, exercising every part of the pipeline (Python, export, MDX, star piece, quiz, verify, capture, README with GIF). This is the golden example every section thread copies.
- **After W2:** landing page with a live hero piece, glossary page, kit maintenance from "Kit candidates", Pagefind search, then optional run-in-browser Python (Pyodide) for NumPy-only snippets.

### 6.3 Consistency mechanisms and why

What current practice in agent-built repositories converges on, and what we adopt:

| Mechanism                                                                                                                                           | Adopted as                                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| A short root instruction file that is a map, not a manual; nested files at real boundaries; rules a tool can enforce live in the tool, not in prose | `AGENTS.md` + `CLAUDE.md` import, nested in `web/` and `lessons/`               |
| Custom linters with remediation messages and structural tests                                                                                       | lesson doctor                                                                   |
| A golden example and a scaffolder instead of prose descriptions of structure                                                                        | reference lesson + `new:lesson`                                                 |
| Deterministic gates before any reviewer: format, lint, types, tests, build                                                                          | `pnpm check`, lefthook, CI                                                      |
| Runtime sensors: browser checks and screenshots for UI work                                                                                         | `verify`, `capture`                                                             |
| A separate evaluator that can fail the work, after deterministic checks                                                                             | reviewer agents and section 9 loops                                             |
| Explicit definition of done and stop conditions for loops                                                                                           | 5.5 and section 9                                                               |
| Decision records and doc gardening; repeated mistakes become a new short rule                                                                       | `docs/decisions/`, status files, integrator promotes learnings into `AGENTS.md` |
| Scheduled cleanup                                                                                                                                   | integrator passes at checkpoints                                                |

### 6.4 Lesson anatomy (the doctor checks the headings)

1. **Hook**: one question and the star piece, playable immediately.
2. **The idea in one sentence.**
3. **Intuition**: one concrete example with small numbers.
4. **Inside**: the mechanism step by step, with maths (KaTeX) and a scene or figure.
5. **Code**: from scratch (`CodeFromRepo`), then "with real libraries".
6. **Pitfalls**: common mistakes and nuances.
7. **Check yourself**: 3–5 `Quiz` / `Exercise` items.
8. **Go deeper**: verified papers and resources.

Frontmatter: `title`, `summary`, `module`, `order`, `block`, `level` (`intro` | `core` | `advanced`), `prerequisites` (lesson ids), `status` (`draft` | `ready` | `reviewed`), `updated`.

---

## 7. Curriculum

15 modules, 78 lessons, in learning order (69 in the original plan; nine added during the night on the project owner's request: prompting Claude, agent graphs, harnesses and loops, the secret word game, and a Java module of five lessons). ★ marks a star piece (a scene that gets the most care and is captured to video). For each lesson: **U** what the learner understands, **C** the runnable code, **P** the interactive piece.

### m00_start_here — orientation

- **l01_map_of_ai** — U: how AI, ML, deep learning and generative AI nest, and the turning points from perceptron to agents. C: none. P: zoomable map and timeline of the field.
- **l02_math_you_need** — U: vectors, dot product, matrices as transformations, derivatives as slopes, probability distributions. C: the same operations in NumPy. P: ★ vector and matrix playground (drag vectors, see dot product and a transformed grid).

### m01_learning_from_data — classic ML

- **l01_linear_regression** (reference lesson, FW) — U: a model is a function with knobs, loss measures error, gradient descent turns the knobs. C: regression and gradient descent in NumPy. P: ★ drag points, watch the fit, ball rolling on the loss surface, learning-rate slider that can diverge.
- **l02_classification** — U: logistic regression, decision boundaries, cross-entropy. C: from scratch on 2D data. P: boundary that moves as it trains.
- **l03_generalization** — U: overfitting, train/validation/test, bias–variance, regularisation. C: polynomial fits with a validation curve. P: ★ degree and regularisation sliders with train vs validation error.
- **l04_classic_algorithms** — U: k-NN, decision trees and ensembles, k-means, PCA, and when classic ML still wins. C: k-means and a decision tree from scratch, the rest with scikit-learn. P: k-means stepping, tree splitting the plane.

### m02_neural_networks

- **l01_neuron** — U: weighted sum plus activation, why non-linearity matters. C: neuron and activations in NumPy. P: one neuron with draggable weights.
- **l02_mlp** — U: layers compose simple features into complex ones. C: MLP forward pass and training in NumPy. P: ★ playground that trains an MLP live on 2D datasets, showing each neuron's learned shape.
- **l03_backprop** — U: the chain rule on a computation graph; autograd. C: a tiny autograd engine (scalar, then tensors). P: ★ computation graph with values flowing forward and gradients flowing back, step by step.
- **l04_training_in_practice** — U: SGD, momentum, Adam, initialisation, normalisation, dropout, schedules, batch size. C: optimisers from scratch. P: ★ optimiser race on loss surfaces.
- **l05_cnn** — U: convolution, filters, pooling, feature hierarchies. C: small CNN on MNIST in PyTorch, weights exported. P: ★ draw a digit and watch every feature map react (model runs in the browser).
- **l06_sequences** — U: RNN, LSTM, GRU, vanishing gradients, seq2seq and why attention appeared. C: character RNN. P: hidden state unrolled over time, gradient fading with distance.

### m03_text_to_numbers

- **l01_tokenization** — U: characters vs words vs subwords; BPE; why token counts matter. C: BPE trainer and encoder from scratch; comparison with real tokenizers. P: ★ BPE merges animated on a corpus, plus a live tokenizer playground.
- **l02_word_embeddings** — U: meaning as direction and distance; word2vec. C: skip-gram with negative sampling on a small corpus. P: ★ 2D map of real word vectors with neighbours and analogies.
- **l03_sentence_embeddings** — U: sentence vectors, cosine similarity, semantic search. C: embed and search with `all-MiniLM-L6-v2`. P: type a sentence, see nearest neighbours (precomputed set, optional live model, 23 MB).
- **l04_embeddings_in_practice** — U: choosing models and dimensions, Matryoshka truncation, quantisation, multimodal embeddings. C: measure recall as dimensions and precision are cut. P: quality vs size trade-off explorer.

### m04_transformer — the centre of the course

- **l01_attention_intuition** — U: each token asks a question and collects answers from the others (query, key, value). C: attention in 15 lines of NumPy. P: ★ hover a token, see what it attends to, on a real model (GPT-2 traces).
- **l02_self_attention** — U: the full computation, masking, multiple heads. C: multi-head attention from scratch. P: ★ step-through of the matrices with small numbers.
- **l03_position** — U: why order needs encoding; sinusoidal, learned, RoPE. C: all three. P: rotation view of RoPE and the sinusoidal pattern.
- **l04_transformer_block** — U: residual stream, normalisation, MLP; encoder, decoder and encoder–decoder families (BERT, GPT, T5). C: a block in PyTorch. P: the residual stream as a river that each layer writes into.
- **l05_build_a_gpt** — U: the whole model end to end, and what training changes. C: a character-level GPT (~0.8 M parameters) trained on Tiny Shakespeare in ~15 minutes on CPU; checkpoints and weights exported. P: ★★ **the flagship**: the same model running in the browser in TypeScript, with every activation, attention map and logit inspectable while it writes, and a slider through training checkpoints from noise to language.
- **l06_generation** — U: logits to text; temperature, top-k, top-p, repetition penalty, beam search. C: samplers from scratch. P: ★ sampling playground on the live model with the probability bars reshaping.
- **l07_modern_variants** — U: KV cache, grouped-query and latent attention, mixture of experts, flash and linear attention, long context. C: KV cache added to the mini GPT with a speed measurement. P: cache filling up vs recomputation.

### m05_llms — from model to assistant

- **l01_pretraining** — U: data, next-token objective, scale, compute. C: training-loop anatomy on the mini GPT, loss curves. P: loss curve linked to sample quality.
- **l02_base_to_chat** — U: instruction tuning, chat templates, special tokens, system prompts. C: apply real chat templates. P: ★ a conversation turning into the exact token stream the model sees.
- **l03_fine_tuning_lora** — U: full fine-tuning vs LoRA and QLoRA. C: LoRA from scratch on a small model. P: ★ low-rank update with a rank slider.
- **l04_learning_from_feedback** — U: RLHF, DPO, RL with verifiable rewards. C: DPO loss on a toy model. P: preference pairs pulling a distribution.
- **l05_reasoning** — U: chain of thought, reasoning models, test-time compute. C: self-consistency and budget experiments on a small model. P: accuracy vs thinking budget.
- **l06_efficient_inference** — U: quantisation, distillation, speculative decoding, local runtimes, models in the browser. C: quantise weights by hand and measure error. P: ★ quantisation explorer (bits slider, weight histogram, output drift).
- **l07_evaluation** — U: benchmarks, custom evals, LLM-as-judge, calibration, hallucination. C: a small eval harness. P: eval results explorer.
- **l08_interpretability** — U: logit lens, probing, sparse autoencoders, circuits. C: logit lens on GPT-2; a tiny SAE on mini-GPT activations. P: ★ logit lens through the layers.

### m06_working_with_llms

- **l01_prompting** — U: instructions, examples, roles, structure; what changes the output. C: prompt experiments with measured results. P: prompt variations side by side.
- **l02_structured_output** — U: JSON schemas and constrained decoding. C: grammar-constrained sampling from scratch. P: ★ tokens being masked by the grammar.
- **l03_context_engineering** — U: the context window as a budget; caching, compaction, cost. C: a context budgeter and cost calculator. P: ★ context window filling and compacting.
- **l04_tool_use** — U: function calling as a loop of structured messages. C: a tool-calling loop from scratch on `llm.py`. P: message flow between model and tools.
- **l05_prompting_claude** — U: prompting a current Claude model: clear instructions, XML tags, examples, system prompts and thinking, and testing a prompt instead of guessing. C: a prompt test bench that scores variants on a small eval set. P: a prompt built up layer by layer with the measured effect of each. _(Added 02:35 on the project owner's request.)_

### m07_rag

- **l01_rag_from_scratch** — U: chunk, embed, retrieve, generate. C: a complete RAG in ~100 lines. P: ★ ask a question and follow it through the pipeline over a real corpus.
- **l02_chunking** — U: size, overlap, structure-aware splitting. C: chunkers compared with retrieval metrics. P: chunk sliders on a document.
- **l03_vector_search** — U: brute force, IVF, HNSW, product quantisation. C: HNSW from scratch. P: ★ HNSW search hopping through the graph.
- **l04_hybrid_and_rerank** — U: BM25, fusion, cross-encoders, late interaction. C: BM25 from scratch, RRF, reranker. P: ranking changing across methods.
- **l05_advanced_rag** — U: query rewriting, HyDE, multi-hop, contextual retrieval, GraphRAG, agentic RAG. C: three patterns implemented and compared. P: pattern selector on the pipeline diagram.
- **l06_evaluating_rag** — U: recall@k, MRR, faithfulness, groundedness. C: evaluation harness. P: metric dashboard on real runs.

### m08_agents

- **l01_agent_loop** — U: an agent is a model, tools and a loop. C: a ReAct-style agent in ~100 lines. P: ★ trace player (think, act, observe) over recorded runs.
- **l02_mcp** — U: the Model Context Protocol: servers, clients, tools, resources. C: minimal MCP server and client. P: ★ protocol messages as an animated sequence diagram.
- **l03_memory** — U: short and long-term memory, memory files, compaction. C: memory layer added to the agent. P: what stays in context over a long task.
- **l04_patterns** — U: workflows vs agents: chaining, routing, parallelisation, orchestrator–workers, evaluator–optimiser. C: each pattern in a few lines. P: pattern gallery on `FlowDiagram`.
- **l05_multi_agent** — U: subagents, orchestration, agent-to-agent protocols, when it helps and when it hurts. C: orchestrator with workers. P: messages between agents over time.
- **l06_coding_and_computer_use** — U: coding agents, computer use, skills. C: a tiny coding agent in a sandbox. P: replay of an agent fixing a bug.
- **l07_agent_safety** — U: prompt injection, sandboxing, permissions, human approval, evaluating agents. C: an injection attempt and defences on a simulated tool. P: ★ injection demo with defences toggled.
- **l08_agent_graphs** — U: agents as graphs: nodes, edges, shared state, branches, cycles, checkpoints. C: a small graph runtime from scratch. P: ★ a graph that lights up as a recorded run moves through it. _(Added 02:35 on the project owner's request.)_
- **l09_harness_and_loops** — U: the harness around the model: instructions, tools, permissions, checks, feedback loops, and the evals that say whether the agent got better. C: a tiny harness with a check-and-retry loop and an eval suite. P: attempt, check, feedback, with the pass rate over rounds. _(Added 02:35 on the project owner's request.)_

### m09_generative_media

- **l01_autoencoders_vae** — U: latent spaces. C: VAE on MNIST with a 2D latent. P: ★ move through the latent space, decoder runs in the browser.
- **l02_gans** — U: generator vs discriminator, why training is unstable. C: GAN on 2D data. P: the two-player game over time.
- **l03_diffusion** — U: add noise, learn to remove it. C: DDPM on 2D points. P: ★ noise turning into a shape, with the schedule slider.
- **l04_latent_diffusion** — U: latent diffusion, classifier-free guidance, flow matching, diffusion transformers. C: guidance and flow matching on the 2D model. P: guidance scale bending the trajectories.
- **l05_vision_language** — U: ViT patches, CLIP, vision-language models. C: CLIP zero-shot classification. P: image cut into patch tokens; image–text similarity matrix.
- **l06_audio** — U: spectrograms, speech recognition (Whisper), speech synthesis. C: spectrogram from scratch; Whisper tiny. P: live spectrogram.
- **l07_video_and_world_models** — U: video generation and world models, at overview level. C: next-frame prediction on a toy world. P: predicted vs real rollout.

### m10_reinforcement_learning

- **l01_q_learning** — U: states, actions, rewards, exploration. C: Q-learning on a gridworld. P: ★ agent learning, Q-values as a heat map.
- **l02_policy_gradients** — U: REINFORCE, actor–critic. C: REINFORCE on a small control task. P: policy improving over episodes.
- **l03_search_and_self_play** — U: MCTS, self-play, from AlphaGo to RL for language models. C: MCTS for tic-tac-toe. P: the search tree growing.

### m11_beyond_transformers

- **l01_state_space_and_hybrids** — U: state-space models (Mamba), linear-attention hybrids, recurrent revivals. C: a minimal selective state-space layer. P: memory use vs sequence length.
- **l02_text_diffusion** — U: generating text by iterative unmasking. C: masked-diffusion sampler on characters. P: ★ a sentence appearing out of masks, next to left-to-right generation.
- **l03_frontier_tour** — U: small recursive reasoning models, JEPA, graph neural networks: what each bets on. C: a tiny recursive model on a puzzle. P: comparison map of the bets.

### m12_production_and_responsibility

- **l01_serving** — U: latency, throughput, batching, streaming, cost. C: a load simulation. P: cost and latency calculator.
- **l02_observability_and_guardrails** — U: tracing, production evals, guardrails. C: tracing wrapper and a guardrail. P: a trace waterfall.
- **l03_security** — U: jailbreaks, injection, poisoning, privacy. C: red-team harness on a toy app. P: attack-surface map.
- **l04_limits_and_safety** — U: bias, limits, alignment and safety as open problems. C: measuring a bias in embeddings. P: bias directions in an embedding space.

### m13_capstones

- **c01_chat_with_your_documents** — a local RAG app end to end.
- **c02_research_agent** — an agent with tools and MCP.
- **c03_train_your_own_llm** — data to a working model with BPE, evaluation and sampling.
- **c04_semantic_image_search** — CLIP-based search over a folder of images.
- **c05_secret_word** — U: several agents share a secret word and one does not: deduction, bluffing and voting between language models. C: a game engine, agents with private information, recorded matches. P: ★ the match replayed in a small Three.js world. _(Added 02:41 on the project owner's request; block B21.)_

### m14_java_ai

_Added 02:41 on the request of the project owner, a Java programmer. Pure Java, Maven, block B22 (decision 0009)._

- **l01_calling_models** — U: a model API is an HTTP call with a list of messages. C: a chat client on `java.net.http` with streaming, then an SDK. P: a request and its streamed response.
- **l02_embeddings_and_rag** — U: vectors, cosine similarity and retrieval in plain Java, then with libraries. C: an in-memory vector index and a RAG pipeline. P: a question followed through retrieval.
- **l03_tools_and_agents** — U: tool calling as a loop of typed messages. C: a tool-calling agent with records and annotations. P: ★ messages between the JVM and the model, step by step.
- **l04_mcp_server** — U: what an MCP server is on the wire. C: a minimal MCP server and client in Java. P: protocol messages.
- **l05_local_inference** — U: running a small model inside the JVM. C: a forward pass in plain Java, then on a JVM runtime. P: the numbers of the forward pass.

---

## 8. Blocks, phases and priority

One block is one thread. Each block needs only the foundation. Estimated effort per block: 3.5–4.5 hours for four lessons including its review loop. Launch blocks in this order, as many at once as capacity allows; any block can start as soon as F0 is pushed.

**Phase 0 — foundation (start now, in parallel)**

| Block | Scope                                                                             |
| ----- | --------------------------------------------------------------------------------- |
| FH    | Harness and Python platform (6), then integrator X1                               |
| FW    | Web platform, kit, reference lesson `m01/l01` (6), then landing, glossary, search |

**Phase 1 — the spine (must be complete and refined by morning)**

| Block | Lessons                  | Star pieces                                                                                                       |
| ----- | ------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| B04   | m04 l05–l06              | in-browser GPT, sampling playground (owns `web/src/lessons/m04_transformer/_shared/gpt.ts`)                       |
| B03   | m04 l01–l04              | attention hover, self-attention step-through                                                                      |
| B02   | m03 l01–l04              | BPE merges, embedding map                                                                                         |
| B01   | m02 l01–l03              | MLP playground, backprop graph                                                                                    |
| B05   | m07 l01–l04              | RAG pipeline, HNSW search                                                                                         |
| B06   | m06 l04, m08 l01–l03     | agent trace player, MCP sequence (also implements the real backends in `lessons/common/llm.py` as its first task) |
| B07   | m00 l01–l02, m01 l02–l03 | vector playground, generalisation sliders                                                                         |

**Phase 2 — depth**

| Block | Lessons          | Star pieces                          |
| ----- | ---------------- | ------------------------------------ |
| B09   | m05 l01–l04      | chat template stream, LoRA rank      |
| B10   | m05 l05–l08      | quantisation explorer, logit lens    |
| B11   | m06 l01–l03, l05 | constrained decoding, context budget |
| B08   | m02 l04–l06      | optimiser race, draw-a-digit CNN     |
| B12   | m09 l01–l04      | VAE latent space, 2D diffusion       |
| B14   | m08 l04–l09      | injection demo, agent graph          |
| B13   | m07 l05–l06, c01 | —                                    |

**Phase 3 — breadth**

| Block | Lessons              |
| ----- | -------------------- |
| B15   | m09 l05–l07          |
| B17   | m04 l07, m11 l01–l03 |
| B16   | m10 l01–l03          |
| B18   | m12 l01–l04          |
| B19   | m01 l04, c03, c04    |
| B20   | c02                  |

**Cross-cutting**

| Block | Scope                                                                                                                                                          |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| B21   | c05 secret word game (Three.js world) — added 02:41                                                                                                            |
| B22   | m14 l01–l05, Java — added 02:41                                                                                                                                |
| FV    | Visual layer: prose patterns, lesson shell, landing page, `docs/PATTERNS.md` — added 02:42                                                                     |
| X1    | Integrator and refiner (FH after its foundation work): checkpoints below, root README with GIFs, `uv.lock`, link check, module trailers, morning status report |

**Timeline for tonight**

| Time   | Event                                                                                                                            |
| ------ | -------------------------------------------------------------------------------------------------------------------------------- |
| ~00:50 | FH and FW start                                                                                                                  |
| ~01:10 | F0 pushed. Phase 1 blocks start, Python-first. Phase 2 blocks may start too if there is capacity                                 |
| ~02:30 | W1 + W2 pushed (kit locked, reference lesson done). Blocks move to web work                                                      |
| ~05:30 | Checkpoint 1 (X1): trunk green, cross-section pass on what exists, kit promotions. Freed threads take the next blocks            |
| ~08:30 | Checkpoint 2 (X1): second cross-section pass and learner walkthrough. No new block starts after 08:30; threads finish and refine |
| 09:30  | Freeze: only fixes. X1 writes README, captures, `uv.lock`, status report                                                         |
| 10:00  | Morning summary                                                                                                                  |

**What to expect by morning.** With about nine threads at once: Phase 1 complete and refined (26 lessons with the reference lesson) and a good part of Phase 2. With about sixteen or more at once: Phases 1 and 2 complete (51 lessons) and Phase 3 started. These are estimates, not measurements; the first lesson of each block will show the real pace. If a block runs late, it finishes its star pieces and current lesson properly and leaves the remaining lessons as "planned" rather than shipping thin pages.

**When a block finishes early:** run another refinement round on its own lessons (section 9), then take the next unstarted block.

**Brief for a section thread** (the coordinator can paste this with the block filled in):

> You own block Bxx of `github.com/xFloki/ai-inside-out`: lessons <ids>. Read `AGENTS.md`, `docs/PLAN.md` sections 4–9, `docs/CONVENTIONS.md`, and study the reference lesson `m01_learning_from_data/l01_linear_regression` before writing anything. Work on your own session branch and merge the trunk branch `claude/project-thread-dj56k0` into it often (5.3); never push to `main` or to the trunk. Start with the Python side (implementation, tests, export) while the web kit is being finished. Build each lesson with the `build-lesson` skill to the definition of done, run the review loop with the `lesson-reviewer` and `visual-reviewer` agents, push after each lesson, and keep `docs/status/Bxx.md` current. Edit only the paths you own. Nobody can answer questions tonight: choose the sensible option, note it in your status file, and continue.

---

## 9. Refinement loops

Deterministic checks first, then a reviewer that did not write the work, with explicit stop conditions.

**Loop A — gate loop (builder, per lesson).** Run `pnpm check:lesson <id>`, fix, repeat until green. If the same gate still fails after 5 rounds, stop, record it under "Known gaps" in the status file and move on. Never weaken or skip a test, a doctor rule or a budget to get green.

**Loop B — fresh-eyes review (per lesson, after Loop A).** The builder launches the `lesson-reviewer` agent with the lesson id and the rubric only, not its own reasoning. The reviewer reads the page as built, runs the code, recomputes at least one number shown in a piece, and returns findings marked must-fix, should-fix or nit. The `visual-reviewer` agent looks at the desktop, mobile and dark screenshots and at five frames of each captured scene. The builder fixes every must-fix and the cheap should-fixes, then reruns Loop A. At most 3 rounds; the lesson is `reviewed` when a round returns zero must-fix. Anything left goes to the status file.

Rubric (in the `review-lesson` skill):

1. **Correct**: every statement, formula and number is right; code runs and matches the text.
2. **Teaches**: one idea, in order, no term used before it is defined, the hook is answered by the end.
3. **The piece earns its place**: playing with it shows the mechanism, the "try this" works, nothing decorative.
4. **Looks right**: follows `docs/DESIGN.md`, data palette used with its meanings, readable at 360 px, no overflow, dark theme intact.
5. **Consistent**: anatomy, terminology, naming, ownership.
6. **Honest**: real vs illustrative labeled, sources verified, current claims dated.

**Loop C — cross-section pass (X1, at each checkpoint).** Across all lessons marked `ready` or `reviewed`: terminology and notation drift, the same concept explained twice in conflicting ways, missing cross-links and prerequisites, local components that appear in two or more lessons (promote to the kit), palette misuse, dead links, stale status files. Fix small things directly; send larger ones to the owning thread.

**Loop D — learner walkthrough (X1, at each checkpoint).** An agent reads the modules in order as a motivated beginner with basic Python and lists every place where it got lost, where a prerequisite was missing, or where a piece was unclear without reading the text. The list goes to the owning blocks.

**Learning from the loops.** A mistake the reviewers find twice in different blocks becomes one short rule in `AGENTS.md` or a new doctor check, added by X1. That keeps the instruction file short and earned.

---

## 10. Verified in the cloud container tonight

Versions (npm registry, 2026-12-29): astro 7.5.4, @astrojs/mdx 8.2.1, @astrojs/svelte 9.1.7, svelte 5.63.0, vite 8.4.6, typescript 7.1.2 (pin 6.0.3), @huggingface/transformers 4.4.0, katex 0.19.4, vitest 5.1.2, playwright 1.66.1, svelte-check 4.8.2. Container: Node 22.24, pnpm 10.28, Python 3.13, uv 0.11, ffmpeg, Chrome at `/usr/bin/google-chrome`, 4 CPUs, 15 GB RAM, no GPU.

**Astro config that builds** (MDX + Svelte island + KaTeX + Shiki, base path, 2 s build):

```js
import { defineConfig } from 'astro/config';
import mdx from '@astrojs/mdx';
import svelte from '@astrojs/svelte';
import { unified } from '@astrojs/markdown-remark';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';

export default defineConfig({
  site: process.env.SITE_URL ?? 'https://xfloki.github.io',
  base: process.env.BASE_PATH ?? '/ai-inside-out',
  integrations: [svelte(), mdx()],
  markdown: { processor: unified({ remarkPlugins: [remarkMath], rehypePlugins: [rehypeKatex] }) },
});
```

Packages: `astro @astrojs/mdx @astrojs/svelte @astrojs/markdown-remark svelte remark-math rehype-katex katex`, dev: `typescript@^6 @astrojs/check svelte-check playwright-core vitest`. Content collections use `src/content.config.ts` with `glob` from `astro/loaders` and `z` from `astro/zod`; pages use `getCollection` and `render` from `astro:content`.

Gotchas:

- Astro 7's `.astro` compiler is strict: unclosed tags are errors, and a newline between inline elements no longer adds a space.
- `import.meta.env.BASE_URL` has no trailing slash with this config. Always go through the helpers.
- `astro check` with TypeScript 6: 0 errors on the spike. With TypeScript 7 the language server reports an unmet peer.
- Islands hydrate and respond to clicks in headless Chrome through `playwright-core` (`executablePath: '/usr/bin/google-chrome'`, `args: ['--no-sandbox']`).
- Playwright `recordVideo` fails (it needs its own ffmpeg download, which is blocked). Screenshot-per-frame works at about 50 ms per frame, and system ffmpeg assembles MP4 and GIF.
- `svelte/motion` exports `Tween`, `Spring`, `prefersReducedMotion`.

Python:

- Layout with package `lessons`, hatchling editable install, `pytest --import-mode=importlib`: tests pass, and both `python -m lessons.x.y.demo` and `python lessons/x/y/demo.py` work under `uv run`.
- `torch` 2.16 installs from PyPI in ~20 s. The Linux wheel is the CUDA build (5.5 GB venv) and runs fine on CPU. `download.pytorch.org` is blocked, so do not configure the CPU index.
- A character-level GPT (4 layers, 4 heads, width 128, context 128, 835 k parameters, batch 32) trains at 7.8 iterations/s on the 4 CPUs. After 150 s validation loss was 2.04 and the output already looked like language. Plan 15–20 minutes of training for the flagship; weights are 3.3 MB as float32.

Network: reachable — npm, PyPI, `huggingface.co`, Google Fonts. Blocked — `cdn.jsdelivr.net`, `download.pytorch.org`, `www.gutenberg.org`, Playwright's CDNs. Web search works. Do not probe other hosts.

Open models and data confirmed on Hugging Face (ungated): `openai-community/gpt2` (MIT), `Qwen/Qwen3-0.6B` and `Qwen3-1.7B` (Apache-2.0), `HuggingFaceTB/SmolLM2-135M-Instruct` / `360M` (Apache-2.0), `sentence-transformers/all-MiniLM-L6-v2` and `Xenova/all-MiniLM-L6-v2` (Apache-2.0; ONNX int8 23 MB), `intfloat/multilingual-e5-small` (MIT; ONNX int8 118 MB), `Xenova/clip-vit-base-patch32`, `onnx-community/whisper-tiny`, `mixedbread-ai/mxbai-rerank-xsmall-v1` (Apache-2.0), dataset `karpathy/tiny_shakespeare`. Avoid Gemma and LFM2 weights (restrictive licences) and `jina-reranker-v2` (non-commercial). Browser-side language models are large (`onnx-community/Qwen3-0.6B-ONNX` is 570 MB at its smallest), which is one more reason the flagship uses our own tiny GPT.

---

## 11. For the project owner in the morning

- Make the repository public and enable Pages (Settings → Pages → Source: GitHub Actions) to get the live site.
- Confirm or change: licences (MIT + CC BY 4.0), site name, hosting.
- Later phases worth considering: narrated module videos, translations, run-in-browser Python everywhere, a "build your own" track with exercises and solutions.
