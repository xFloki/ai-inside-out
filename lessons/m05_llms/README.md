# Module 5: Large language models

How a network that guesses the next token becomes something you can talk to, and how it is made
cheaper, measured and looked into. Each lesson has runnable code here and an interactive page on
the site.

| Lesson                                                     | What it covers                                                         | Page                                                                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| [l01_pretraining](l01_pretraining/)                        | The training loop on raw text, run for 3,000 steps on a CPU            | [Pretraining](https://xfloki.github.io/ai-inside-out/llms/pretraining/)                          |
| [l02_base_to_chat](l02_base_to_chat/)                      | A chat template, the instruction-tuning mask and a real token stream   | [From base model to chat](https://xfloki.github.io/ai-inside-out/llms/base-to-chat/)             |
| [l03_fine_tuning_lora](l03_fine_tuning_lora/)              | LoRA from scratch: ten adapters against one full fine-tuning           | [Fine-tuning and LoRA](https://xfloki.github.io/ai-inside-out/llms/fine-tuning-lora/)            |
| [l04_learning_from_feedback](l04_learning_from_feedback/)  | DPO, a reward model and a policy gradient on six replies               | [Learning from feedback](https://xfloki.github.io/ai-inside-out/llms/learning-from-feedback/)    |
| l05 to l08                                                 | Reasoning, efficient inference, evaluation, interpretability           | see the course map                                                                               |

The first four lessons tell one story. Pretraining teaches a model to continue text, and nothing
else. Tuning it on conversations written in a fixed format gives it a role and a way to stop.
LoRA adds a skill without touching the pretrained parameters. Feedback, from people or from a
program that checks answers, then moves the model toward the replies we prefer.

```bash
uv run pytest lessons/m05_llms      # every test of the module, offline
```
