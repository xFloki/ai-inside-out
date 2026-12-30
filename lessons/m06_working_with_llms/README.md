# Module 6: Working with LLMs

How to get useful work out of a model you did not train: what to ask, how to get an answer a program
can read, what to keep in the context, and how to give the model tools. Each lesson has runnable code
here and an interactive page on the site.

| Lesson                                             | What you build                                                         | Page                                                                                                          |
| -------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| [l01_prompting](l01_prompting/)                    | A prompt from five parts, and a score for all 32 combinations          | [Prompting](https://xfloki.github.io/ai-inside-out/working-with-llms/prompting/)                              |
| [l02_structured_output](l02_structured_output/)    | A grammar that strikes out every token that would break the JSON       | [Structured output](https://xfloki.github.io/ai-inside-out/working-with-llms/structured-output/)              |
| [l03_tool_use](l03_tool_use/)                      | The loop of messages that lets a model call your functions             | [Tool use](https://xfloki.github.io/ai-inside-out/working-with-llms/tool-use/)                                |
| [l04_context_engineering](l04_context_engineering/) | A long chat replayed under different ways of managing its context      | [Context engineering](https://xfloki.github.io/ai-inside-out/working-with-llms/context-engineering/)          |
| [l05_prompting_claude](l05_prompting_claude/)      | A repaired request for a current Claude model, and checks for a prompt | [Prompting Claude](https://xfloki.github.io/ai-inside-out/working-with-llms/prompting-claude/)                |
| [l06_asking_a_database](l06_asking_a_database/) | How a model turns a question into SQL, why a query that runs can still be wrong, and how to check it. | [Asking a database](https://xfloki.github.io/ai-inside-out/working-with-llms/asking-a-database/) |

One idea runs through the module: the model only knows what is in its context, and you decide what
goes in. Lessons 1, 2 and 4 use answers recorded from a small open model, Qwen3-1.7B, so you can
reproduce them on a laptop, and nothing here needs an API key.

```bash
uv run pytest lessons/m06_working_with_llms      # every test of the module, no downloads
```
