# Module 15: AI engineering day to day

The decisions around a model: which one, how to teach it your facts, and how to change it safely. Each
lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_choosing_a_model](l01_choosing_a_model/) | Compare models on your own task: right answers against time, memory and price. | [Choosing a model](https://xfloki.github.io/ai-inside-out/ai-engineering/choosing-a-model/) |
| [l02_prompt_rag_or_fine_tune](l02_prompt_rag_or_fine_tune/) | Three ways to make a model do your job, and what each one can and cannot fix. | [Prompt, RAG or fine-tune](https://xfloki.github.io/ai-inside-out/ai-engineering/prompt-rag-or-fine-tune/) |
| [l03_changing_without_breaking](l03_changing_without_breaking/) | Change a prompt or a model and know what got worse before your users do. | [Changing without breaking](https://xfloki.github.io/ai-inside-out/ai-engineering/changing-without-breaking/) |
| [l04_a_loop_that_runs_without_you](l04_a_loop_that_runs_without_you/) | How to let an agent work while nobody watches: what starts it, how it checks itself, when it asks, and how you switch it off. | [A loop that runs without you](https://xfloki.github.io/ai-inside-out/ai-engineering/a-loop-that-runs-without-you/) |
| [l05_calls_that_hold](l05_calls_that_hold/) | What to do when a model is slow, busy or down, and how to know and limit what each task costs. | [Calls that hold](https://xfloki.github.io/ai-inside-out/ai-engineering/calls-that-hold/) |
<<<<<<< HEAD
| [l05_calls_that_hold](l05_calls_that_hold/) | What to do when a model is slow, busy or down, and how to know and limit what each task costs. | [Calls that hold](https://xfloki.github.io/ai-inside-out/ai-engineering/calls-that-hold/) |
=======
| [l04_a_loop_that_runs_without_you](l04_a_loop_that_runs_without_you/) | Let an agent work while nobody watches: checks, limits, and when it asks a person. | [A loop that runs without you](https://xfloki.github.io/ai-inside-out/ai-engineering/a-loop-that-runs-without-you/) |
>>>>>>> origin/claude/project-thread-w5v4py

The module comes last in the numbering because it was added last. You can take it as soon as you have
finished the modules on working with LLMs (6), RAG (7) and agents (8).

```bash
uv run pytest lessons/m15_ai_engineering      # every test of the module, offline
```
