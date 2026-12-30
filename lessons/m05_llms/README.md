# Module 5: Large language models

How a network that guesses the next token becomes something you can talk to, and how it is made
cheaper, measured and looked into. Each lesson has runnable code here and an interactive page on
the site.

| Lesson                                                     | What it covers                                                         | Page                                                                                             |
| ---------------------------------------------------------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| [l01_pretraining](l01_pretraining/)                        | The training loop on raw text, run for 3,000 steps on a CPU            | [Pretraining](https://xfloki.github.io/ai-inside-out/llms/pretraining/)                          |
| [l02_scaling](l02_scaling/) | Scaling laws, where the training text comes from, and training on thousands of GPUs. | [Scaling up](https://xfloki.github.io/ai-inside-out/llms/scaling/) |
| [l03_base_to_chat](l03_base_to_chat/)                      | A chat template, the instruction-tuning mask and a real token stream   | [From base model to chat](https://xfloki.github.io/ai-inside-out/llms/base-to-chat/)             |
| [l04_fine_tuning_lora](l04_fine_tuning_lora/)              | LoRA from scratch: ten adapters against one full fine-tuning           | [Fine-tuning and LoRA](https://xfloki.github.io/ai-inside-out/llms/fine-tuning-lora/)            |
| [l05_learning_from_feedback](l05_learning_from_feedback/)  | DPO, a reward model and a policy gradient on six replies               | [Learning from feedback](https://xfloki.github.io/ai-inside-out/llms/learning-from-feedback/)    |
| [l06_reasoning](l06_reasoning/) | Chain of thought, reasoning models and test-time compute. | [Reasoning](https://xfloki.github.io/ai-inside-out/llms/reasoning/) |
| [l07_efficient_inference](l07_efficient_inference/) | Quantization, distillation, speculative decoding, local runtimes and models in the browser. | [Efficient inference](https://xfloki.github.io/ai-inside-out/llms/efficient-inference/) |
| [l08_evaluation](l08_evaluation/) | Benchmarks, custom evals, LLM-as-judge, calibration and hallucination. | [Evaluation](https://xfloki.github.io/ai-inside-out/llms/evaluation/) |
| [l09_interpretability](l09_interpretability/) | Logit lens, probing, sparse autoencoders and circuits. | [Interpretability](https://xfloki.github.io/ai-inside-out/llms/interpretability/) |
| [l10_learning_from_the_prompt](l10_learning_from_the_prompt/) | In-context learning, and the attention heads that copy a pattern forward. | [Learning from the prompt](https://xfloki.github.io/ai-inside-out/llms/learning-from-the-prompt/) |

The first five lessons tell one story. Pretraining teaches a model to continue text, and nothing
else. Scaling asks how large that model should be. Tuning it on conversations written in a fixed format gives it a role and a way to stop.
LoRA adds a skill without touching the pretrained parameters. Feedback, from people or from a
program that checks answers, then moves the model toward the replies we prefer.

```bash
uv run pytest lessons/m05_llms      # every test of the module, offline
```
