# AI Inside Out

**Learn how AI works by opening it up.** Every concept comes three ways: an interactive piece
that shows what happens inside, a clear technical explanation, and small runnable code written
from scratch. From a single neuron to transformers, RAG and agents.

<!-- gallery:start -->
<table>
<tr>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/"><img src="web/public/media/m01_learning_from_data/l01_linear_regression/gradient-descent.gif" alt="Linear regression: animated capture of the interactive piece" width="100%"></a><br><sub><b>Linear regression</b><br>A model is a function with knobs, loss measures error, and gradient descent turns the knobs.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/neural-networks/backprop/"><img src="web/public/media/m02_neural_networks/l03_backprop/backprop-graph.gif" alt="Backpropagation: animated capture of the interactive piece" width="100%"></a><br><sub><b>Backpropagation</b><br>The chain rule on a computation graph, and how autograd automates it.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/text-to-numbers/word-embeddings/"><img src="web/public/media/m03_text_to_numbers/l02_word_embeddings/word2vec-training.gif" alt="Word embeddings: animated capture of the interactive piece" width="100%"></a><br><sub><b>Word embeddings</b><br>Meaning as direction and distance; word2vec.</sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/transformer/attention-intuition/"><img src="web/public/media/m04_transformer/l01_attention_intuition/attention-explorer.gif" alt="Attention, intuitively: animated capture of the interactive piece" width="100%"></a><br><sub><b>Attention, intuitively</b><br>Each token asks a question and collects answers from the others: query, key and value.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/transformer/build-a-gpt/"><img src="web/public/media/m04_transformer/l05_build_a_gpt/gpt-lab.gif" alt="Build a GPT: animated capture of the interactive piece" width="100%"></a><br><sub><b>Build a GPT</b><br>The whole model end to end, and what training changes.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/llms/fine-tuning-lora/"><img src="web/public/media/m05_llms/l04_fine_tuning_lora/lora-ranks.gif" alt="Fine-tuning and LoRA: animated capture of the interactive piece" width="100%"></a><br><sub><b>Fine-tuning and LoRA</b><br>Full fine-tuning versus LoRA and QLoRA.</sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/rag/vector-search/"><img src="web/public/media/m07_rag/l04_vector_search/hnsw-search.gif" alt="Vector search: animated capture of the interactive piece" width="100%"></a><br><sub><b>Vector search</b><br>Brute force, IVF, HNSW and product quantization.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/agents/agent-graphs/"><img src="web/public/media/m08_agents/l08_agent_graphs/graph-runner.gif" alt="Agent graphs: animated capture of the interactive piece" width="100%"></a><br><sub><b>Agent graphs</b><br>Agents as graphs: nodes, edges, shared state, branches, cycles and checkpoints.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/generative-media/diffusion/"><img src="web/public/media/m09_generative_media/l03_diffusion/denoising-lab.gif" alt="Diffusion: animated capture of the interactive piece" width="100%"></a><br><sub><b>Diffusion</b><br>Add noise, then learn to remove it.</sub></td>
</tr>
<tr>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/reinforcement-learning/q-learning/"><img src="web/public/media/m10_reinforcement_learning/l01_q_learning/dungeon-agent.gif" alt="Q-learning: animated capture of the interactive piece" width="100%"></a><br><sub><b>Q-learning</b><br>States, actions, rewards and exploration.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/beyond-transformers/text-diffusion/"><img src="web/public/media/m11_beyond_transformers/l02_text_diffusion/unmasking.gif" alt="Text diffusion: animated capture of the interactive piece" width="100%"></a><br><sub><b>Text diffusion</b><br>A model that starts from a line of blanks and fills them in any order, several at a time.</sub></td>
<td width="33%" valign="top"><a href="https://xfloki.github.io/ai-inside-out/capstones/secret-word/"><img src="web/public/media/m13_capstones/c05_secret_word/unlit-table.gif" alt="The odd one out: agents with hidden information: animated capture of the interactive piece" width="100%"></a><br><sub><b>The odd one out: agents with hidden information</b><br>Several agents share a secret word and one does not: deduction, bluffing and voting between language models.</sub></td>
</tr>
</table>

<sub>Every animation above is a capture of a piece you can play with on the site, made with `pnpm capture`.</sub>
<!-- gallery:end -->

## What is in here

| | Where | What it is |
| --- | --- | --- |
| **The site** | [`web/`](web/) | The main way to learn. One page per lesson: you play with the piece first, then read how it works. Static, runs anywhere. |
| **The code** | [`lessons/`](lessons/) | A from-scratch implementation behind every lesson, in Python (NumPy first, PyTorch when it earns it), with tests. Module 14 is in Java. It also produces every number the site shows. |
| **The READMEs** | next to each lesson | A technical summary, how to run it, and what to expect. |

> **Who checked this.** AI agents wrote and reviewed every lesson, and automatic tests check the code
> and the pages. No person has reviewed the lessons yet. If something looks wrong,
> [open an issue](https://github.com/xFloki/ai-inside-out/issues).

Three rules shape every lesson:

1. **Play first.** The interactive piece comes before the theory.
2. **Real numbers.** What a page shows was computed by code in this repository: a model that ran,
   an export script you can rerun. Anything drawn by hand for clarity says "illustrative",
   and a run where a script plays the language model says "scripted model".
3. **From scratch, then for real.** First the smallest implementation that shows the mechanism,
   then the same thing with the libraries people use.

## Quick start

You need [Node](https://nodejs.org) 22.23.4 or newer, [pnpm](https://pnpm.io) 10+ and [uv](https://docs.astral.sh/uv/).
No GPU and no API key.

```bash
git clone https://github.com/xFloki/ai-inside-out.git
cd ai-inside-out
pnpm run setup      # site dependencies and the Python environment (includes PyTorch: a few GB)

pnpm dev            # the interactive site at http://localhost:4321/ai-inside-out/
uv run pytest       # the tests of every Python lesson
```

Until the site is published, the "open" links in the course map lead nowhere: use `pnpm dev`.

Module 14 also needs JDK 21 and Maven 3.9. Its tests run with `mvn -f lessons/m14_java_ai/pom.xml test`.

Run the code of any lesson directly:

```bash
uv run python -m lessons.m02_neural_networks.l03_backprop.export   # regenerate what its page shows
uv run pytest lessons/m02_neural_networks/l03_backprop             # its tests
```

Lessons that talk to a language model work out of the box with a scripted model, and with a small
open model on your CPU when you set `AIO_LLM=local`. Ollama, any OpenAI-compatible server and the
Claude API are also supported (see [`lessons/common/llm.py`](lessons/common/llm.py)).

## The course

<!-- stats:start -->
**94 of 94 lessons** have their interactive page (92 of them passed the full review loop), and 94 have runnable code and tests. Lessons not built yet are listed as planned. 4 more are nice to know: optional, last in their module.
<!-- stats:end -->

<!-- course-map:start -->
● built  ◐ in progress  ○ planned  ★ has a star piece (captured as an animation)

<details open>
<summary><b>0. Start here</b> · Orientation: the map of the field and the math you need. <sub>(3/3)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | A map of AI | How AI, machine learning, deep learning and generative AI nest, and the turning points from the perceptron to agents. | [open](https://xfloki.github.io/ai-inside-out/start-here/map-of-ai/) | [code](lessons/m00_start_here/l01_map_of_ai/) |
| ● | The math you need | Three ideas and almost no formulas: a list of numbers can stand for a thing, a slope says which way is down, and probabilities share out one whole. | [open](https://xfloki.github.io/ai-inside-out/start-here/math-you-need/) | [code](lessons/m00_start_here/l02_math_you_need/) |
| ● | Python for Java readers | The Python of this course for someone who writes Java: slices, broadcasting, matrix products, comprehensions, modules and backward. | [open](https://xfloki.github.io/ai-inside-out/start-here/python-for-java/) | [code](lessons/m00_start_here/l03_python_for_java/) |
| ● | ★ The math in depth (nice to know) | Matrices and what they do to space, derivatives with their formula, and softmax. For when a later lesson leans on them. | [open](https://xfloki.github.io/ai-inside-out/start-here/math-in-depth/) | [code](lessons/m00_start_here/l04_math_in_depth/) |

</details>

<details open>
<summary><b>1. Learning from data</b> · Classic machine learning: models, loss, and generalization. <sub>(5/5)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ Linear regression | A model is a function with knobs, loss measures error, and gradient descent turns the knobs. | [open](https://xfloki.github.io/ai-inside-out/learning-from-data/linear-regression/) | [code](lessons/m01_learning_from_data/l01_linear_regression/) |
| ● | Classification | Logistic regression, decision boundaries and cross-entropy. | [open](https://xfloki.github.io/ai-inside-out/learning-from-data/classification/) | [code](lessons/m01_learning_from_data/l02_classification/) |
| ● | ★ Generalization | Overfitting, train/validation/test splits, bias and variance, and regularization. | [open](https://xfloki.github.io/ai-inside-out/learning-from-data/generalization/) | [code](lessons/m01_learning_from_data/l03_generalization/) |
| ● | Judging a detector | When the thing you look for is rare: precision, recall, and a threshold set by what each mistake costs. | [open](https://xfloki.github.io/ai-inside-out/learning-from-data/judging-a-detector/) | [code](lessons/m01_learning_from_data/l04_judging_a_detector/) |
| ● | Classic algorithms | k-NN, decision trees and ensembles, k-means, PCA, and when classic ML still wins. | [open](https://xfloki.github.io/ai-inside-out/learning-from-data/classic-algorithms/) | [code](lessons/m01_learning_from_data/l05_classic_algorithms/) |

</details>

<details open>
<summary><b>2. Neural networks</b> · From one neuron to networks that see and remember. <sub>(6/6)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | The neuron | A weighted sum plus an activation, and why non-linearity matters. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/neuron/) | [code](lessons/m02_neural_networks/l01_neuron/) |
| ● | ★ Multilayer perceptrons | Layers compose simple features into complex ones. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/mlp/) | [code](lessons/m02_neural_networks/l02_mlp/) |
| ● | ★ Backpropagation | The chain rule on a computation graph, and how autograd automates it. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/backprop/) | [code](lessons/m02_neural_networks/l03_backprop/) |
| ● | ★ Training in practice | SGD, momentum, Adam, initialization, normalization, dropout, schedules and batch size. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/training-in-practice/) | [code](lessons/m02_neural_networks/l04_training_in_practice/) |
| ● | ★ Convolutional networks | Convolution, filters, pooling and feature hierarchies. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/cnn/) | [code](lessons/m02_neural_networks/l05_cnn/) |
| ● | Sequences | RNN, LSTM and GRU, vanishing gradients, seq2seq, and why attention appeared. | [open](https://xfloki.github.io/ai-inside-out/neural-networks/sequences/) | [code](lessons/m02_neural_networks/l06_sequences/) |

</details>

<details open>
<summary><b>3. Text to numbers</b> · Tokens and embeddings: how language becomes vectors. <sub>(4/4)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ Tokenization | Characters, words and subwords; byte-pair encoding; why token counts matter. | [open](https://xfloki.github.io/ai-inside-out/text-to-numbers/tokenization/) | [code](lessons/m03_text_to_numbers/l01_tokenization/) |
| ● | ★ Word embeddings | Meaning as direction and distance; word2vec. | [open](https://xfloki.github.io/ai-inside-out/text-to-numbers/word-embeddings/) | [code](lessons/m03_text_to_numbers/l02_word_embeddings/) |
| ● | Sentence embeddings | Sentence vectors, cosine similarity and semantic search. | [open](https://xfloki.github.io/ai-inside-out/text-to-numbers/sentence-embeddings/) | [code](lessons/m03_text_to_numbers/l03_sentence_embeddings/) |
| ● | Embeddings in practice | Choosing models and dimensions, Matryoshka truncation, quantization and multimodal embeddings. | [open](https://xfloki.github.io/ai-inside-out/text-to-numbers/embeddings-in-practice/) | [code](lessons/m03_text_to_numbers/l04_embeddings_in_practice/) |

</details>

<details open>
<summary><b>4. The transformer</b> · The center of the course: attention, the block, and a GPT you build and run. <sub>(9/9)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ Attention, intuitively | Each token asks a question and collects answers from the others: query, key and value. | [open](https://xfloki.github.io/ai-inside-out/transformer/attention-intuition/) | [code](lessons/m04_transformer/l01_attention_intuition/) |
| ● | ★ Self-attention | The full computation, masking and multiple heads. | [open](https://xfloki.github.io/ai-inside-out/transformer/self-attention/) | [code](lessons/m04_transformer/l02_self_attention/) |
| ● | Position | Why order needs encoding: sinusoidal, learned and rotary (RoPE) positions. | [open](https://xfloki.github.io/ai-inside-out/transformer/position/) | [code](lessons/m04_transformer/l03_position/) |
| ● | The transformer block | The residual stream, normalization and the MLP; encoder, decoder and encoder-decoder families. | [open](https://xfloki.github.io/ai-inside-out/transformer/transformer-block/) | [code](lessons/m04_transformer/l04_transformer_block/) |
| ● | ★ Build a GPT | The whole model end to end, and what training changes. | [open](https://xfloki.github.io/ai-inside-out/transformer/build-a-gpt/) | [code](lessons/m04_transformer/l05_build_a_gpt/) |
| ● | ★ Generation | From logits to text: temperature, top-k, top-p, repetition penalty and beam search. | [open](https://xfloki.github.io/ai-inside-out/transformer/generation/) | [code](lessons/m04_transformer/l06_generation/) |
| ● | The KV cache | Why the first word of an answer is slow and the rest is fast, and what may be reused from a text already read. | [open](https://xfloki.github.io/ai-inside-out/transformer/kv-cache/) | [code](lessons/m04_transformer/l07_kv_cache/) |
| ● | Modern variants | Grouped-query and latent attention, mixture of experts, flash and linear attention, long context. | [open](https://xfloki.github.io/ai-inside-out/transformer/modern-variants/) | [code](lessons/m04_transformer/l08_modern_variants/) |
| ● | Reading a real model | The configuration file of a published model, line by line: every part, every weight, all the memory. | [open](https://xfloki.github.io/ai-inside-out/transformer/read-a-model/) | [code](lessons/m04_transformer/l09_read_a_model/) |

</details>

<details open>
<summary><b>5. Large language models</b> · From a trained model to an assistant. <sub>(10/10)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Pretraining | Data, the next-token objective, scale and compute. | [open](https://xfloki.github.io/ai-inside-out/llms/pretraining/) | [code](lessons/m05_llms/l01_pretraining/) |
| ● | Scaling up | Scaling laws, where the training text comes from, and training on thousands of GPUs. | [open](https://xfloki.github.io/ai-inside-out/llms/scaling/) | [code](lessons/m05_llms/l02_scaling/) |
| ● | ★ From base model to chat | Instruction tuning, chat templates, special tokens and system prompts. | [open](https://xfloki.github.io/ai-inside-out/llms/base-to-chat/) | [code](lessons/m05_llms/l03_base_to_chat/) |
| ● | ★ Fine-tuning and LoRA | Full fine-tuning versus LoRA and QLoRA. | [open](https://xfloki.github.io/ai-inside-out/llms/fine-tuning-lora/) | [code](lessons/m05_llms/l04_fine_tuning_lora/) |
| ● | Learning from feedback | RLHF, DPO and reinforcement learning with verifiable rewards. | [open](https://xfloki.github.io/ai-inside-out/llms/learning-from-feedback/) | [code](lessons/m05_llms/l05_learning_from_feedback/) |
| ● | Reasoning | Chain of thought, reasoning models and test-time compute. | [open](https://xfloki.github.io/ai-inside-out/llms/reasoning/) | [code](lessons/m05_llms/l06_reasoning/) |
| ● | ★ Efficient inference | Quantization, distillation, speculative decoding, local runtimes and models in the browser. | [open](https://xfloki.github.io/ai-inside-out/llms/efficient-inference/) | [code](lessons/m05_llms/l07_efficient_inference/) |
| ● | Evaluation | Benchmarks, custom evals, LLM-as-judge, calibration and hallucination. | [open](https://xfloki.github.io/ai-inside-out/llms/evaluation/) | [code](lessons/m05_llms/l08_evaluation/) |
| ● | ★ Interpretability | Logit lens, probing, sparse autoencoders and circuits. | [open](https://xfloki.github.io/ai-inside-out/llms/interpretability/) | [code](lessons/m05_llms/l09_interpretability/) |
| ● | Learning from the prompt | In-context learning, and the attention heads that copy a pattern forward. | [open](https://xfloki.github.io/ai-inside-out/llms/learning-from-the-prompt/) | [code](lessons/m05_llms/l10_learning_from_the_prompt/) |

</details>

<details open>
<summary><b>6. Working with LLMs</b> · Prompts, structure, context and tools. <sub>(5/5)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Prompting | Instructions, examples, roles and structure, and what actually changes the output. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/prompting/) | [code](lessons/m06_working_with_llms/l01_prompting/) |
| ● | ★ Structured output | JSON schemas and constrained decoding. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/structured-output/) | [code](lessons/m06_working_with_llms/l02_structured_output/) |
| ● | Tool use | Function calling as a loop of structured messages. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/tool-use/) | [code](lessons/m06_working_with_llms/l03_tool_use/) |
| ● | ★ Context engineering | The context window as a budget: caching, compaction and cost. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/context-engineering/) | [code](lessons/m06_working_with_llms/l04_context_engineering/) |
| ● | Prompting Claude | Prompting a current Claude model: clear instructions, XML tags, examples, system prompts and thinking, and how to test a prompt instead of guessing. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/prompting-claude/) | [code](lessons/m06_working_with_llms/l05_prompting_claude/) |
| ● | Asking a database (nice to know) | How a model turns a question into SQL, why a query that runs can still be wrong, and how to check it. | [open](https://xfloki.github.io/ai-inside-out/working-with-llms/asking-a-database/) | [code](lessons/m06_working_with_llms/l06_asking_a_database/) |

</details>

<details open>
<summary><b>7. Retrieval-augmented generation</b> · Giving a model knowledge it was not trained on. <sub>(9/9)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ RAG from scratch | Chunk, embed, retrieve, generate. | [open](https://xfloki.github.io/ai-inside-out/rag/rag-from-scratch/) | [code](lessons/m07_rag/l01_rag_from_scratch/) |
| ● | Text from files | What a PDF really contains, and how to get clean text out of it before you cut it into chunks. | [open](https://xfloki.github.io/ai-inside-out/rag/text-from-files/) | [code](lessons/m07_rag/l02_text_from_files/) |
| ● | Chunking | Size, overlap and structure-aware splitting. | [open](https://xfloki.github.io/ai-inside-out/rag/chunking/) | [code](lessons/m07_rag/l03_chunking/) |
| ● | ★ Vector search | Brute force, IVF, HNSW and product quantization. | [open](https://xfloki.github.io/ai-inside-out/rag/vector-search/) | [code](lessons/m07_rag/l04_vector_search/) |
| ● | Hybrid search and reranking | BM25, fusion, cross-encoders and late interaction. | [open](https://xfloki.github.io/ai-inside-out/rag/hybrid-and-rerank/) | [code](lessons/m07_rag/l05_hybrid_and_rerank/) |
| ● | Advanced RAG | Query rewriting, HyDE, multi-hop, contextual retrieval, GraphRAG and agentic RAG. | [open](https://xfloki.github.io/ai-inside-out/rag/advanced-rag/) | [code](lessons/m07_rag/l06_advanced_rag/) |
| ● | Evaluating RAG | Recall@k, MRR, faithfulness and groundedness. | [open](https://xfloki.github.io/ai-inside-out/rag/evaluating-rag/) | [code](lessons/m07_rag/l07_evaluating_rag/) |
| ● | A vector database in use | What changes when documents have owners and dates and the index changes every day: filters, updates and deletions. | [open](https://xfloki.github.io/ai-inside-out/rag/vector-database-in-use/) | [code](lessons/m07_rag/l08_vector_database_in_use/) |
| ● | Knowing when not to answer | How to let a system say "I do not know", and what each saved mistake costs in answers you lose. | [open](https://xfloki.github.io/ai-inside-out/rag/knowing-when-not-to-answer/) | [code](lessons/m07_rag/l09_knowing_when_not_to_answer/) |
| ● | GraphRAG (nice to know) | An index of things and how they relate, the questions it helps with, and what it costs to build. | [open](https://xfloki.github.io/ai-inside-out/rag/graph-rag/) | [code](lessons/m07_rag/l10_graph_rag/) |

</details>

<details open>
<summary><b>8. Agents</b> · Models that act: loops, tools, memory and safety. <sub>(9/9)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ The agent loop | An agent is a model, tools and a loop. | [open](https://xfloki.github.io/ai-inside-out/agents/agent-loop/) | [code](lessons/m08_agents/l01_agent_loop/) |
| ● | ★ Model Context Protocol | The Model Context Protocol: servers, clients, tools and resources. | [open](https://xfloki.github.io/ai-inside-out/agents/mcp/) | [code](lessons/m08_agents/l02_mcp/) |
| ● | Memory | Short and long-term memory, memory files and compaction. | [open](https://xfloki.github.io/ai-inside-out/agents/memory/) | [code](lessons/m08_agents/l03_memory/) |
| ● | Agent patterns | Workflows versus agents: chaining, routing, parallelization, orchestrator-workers and evaluator-optimizer. | [open](https://xfloki.github.io/ai-inside-out/agents/patterns/) | [code](lessons/m08_agents/l04_patterns/) |
| ● | Multi-agent systems | Subagents, orchestration and agent-to-agent protocols; when they help and when they hurt. | [open](https://xfloki.github.io/ai-inside-out/agents/multi-agent/) | [code](lessons/m08_agents/l05_multi_agent/) |
| ● | Coding agents and computer use | Coding agents, computer use and skills. | [open](https://xfloki.github.io/ai-inside-out/agents/coding-and-computer-use/) | [code](lessons/m08_agents/l06_coding_and_computer_use/) |
| ● | ★ Agent safety | Prompt injection, sandboxing, permissions, human approval and evaluating agents. | [open](https://xfloki.github.io/ai-inside-out/agents/agent-safety/) | [code](lessons/m08_agents/l07_agent_safety/) |
| ● | ★ Agent graphs | Agents as graphs: nodes, edges, shared state, branches, cycles and checkpoints. | [open](https://xfloki.github.io/ai-inside-out/agents/agent-graphs/) | [code](lessons/m08_agents/l08_agent_graphs/) |
| ● | Harnesses and loops | The harness around the model: instructions, tools, permissions, checks and feedback loops, and the evals that say whether the agent got better. | [open](https://xfloki.github.io/ai-inside-out/agents/harness-and-loops/) | [code](lessons/m08_agents/l09_harness_and_loops/) |
| ● | Many tools and remote servers (nice to know) | What happens to an agent with a hundred tools, how to find the right one, and how a remote MCP server knows who is asking. | [open](https://xfloki.github.io/ai-inside-out/agents/many-tools-and-remote-servers/) | [code](lessons/m08_agents/l10_many_tools_and_remote_servers/) |

</details>

<details open>
<summary><b>9. Generative media</b> · Images, audio and video: latent spaces, GANs and diffusion. <sub>(7/7)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ Autoencoders and VAEs | Latent spaces. | [open](https://xfloki.github.io/ai-inside-out/generative-media/autoencoders-vae/) | [code](lessons/m09_generative_media/l01_autoencoders_vae/) |
| ● | GANs | Generator versus discriminator, and why training is unstable. | [open](https://xfloki.github.io/ai-inside-out/generative-media/gans/) | [code](lessons/m09_generative_media/l02_gans/) |
| ● | ★ Diffusion | Add noise, then learn to remove it. | [open](https://xfloki.github.io/ai-inside-out/generative-media/diffusion/) | [code](lessons/m09_generative_media/l03_diffusion/) |
| ● | Latent diffusion and guidance | Latent diffusion, classifier-free guidance, flow matching and diffusion transformers. | [open](https://xfloki.github.io/ai-inside-out/generative-media/latent-diffusion/) | [code](lessons/m09_generative_media/l04_latent_diffusion/) |
| ● | Vision and language | ViT patches, CLIP and vision-language models. | [open](https://xfloki.github.io/ai-inside-out/generative-media/vision-language/) | [code](lessons/m09_generative_media/l05_vision_language/) |
| ● | Audio | Spectrograms, speech recognition (Whisper) and speech synthesis. | [open](https://xfloki.github.io/ai-inside-out/generative-media/audio/) | [code](lessons/m09_generative_media/l06_audio/) |
| ● | Video and world models | Video generation and world models, at overview level. | [open](https://xfloki.github.io/ai-inside-out/generative-media/video-and-world-models/) | [code](lessons/m09_generative_media/l07_video_and_world_models/) |

</details>

<details open>
<summary><b>10. Reinforcement learning</b> · Learning from reward: values, policies and search. <sub>(4/4)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | ★ Q-learning | States, actions, rewards and exploration. | [open](https://xfloki.github.io/ai-inside-out/reinforcement-learning/q-learning/) | [code](lessons/m10_reinforcement_learning/l01_q_learning/) |
| ● | Policy gradients | REINFORCE and actor-critic. | [open](https://xfloki.github.io/ai-inside-out/reinforcement-learning/policy-gradients/) | [code](lessons/m10_reinforcement_learning/l02_policy_gradients/) |
| ● | Search and self-play | MCTS and self-play, from AlphaGo to RL for language models. | [open](https://xfloki.github.io/ai-inside-out/reinforcement-learning/search-and-self-play/) | [code](lessons/m10_reinforcement_learning/l03_search_and_self_play/) |
| ● | ★ Write a reward | Reward hacking, GRPO and environments, with a reward you write yourself. | [open](https://xfloki.github.io/ai-inside-out/reinforcement-learning/write-a-reward/) | [code](lessons/m10_reinforcement_learning/l04_write_a_reward/) |

</details>

<details open>
<summary><b>11. Beyond transformers</b> · Architectures that bet on something else. <sub>(3/3)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | State-space models and hybrids | A model that reads with a memory of fixed size, what it forgets, and why hybrids keep a few attention layers. | [open](https://xfloki.github.io/ai-inside-out/beyond-transformers/state-space-and-hybrids/) | [code](lessons/m11_beyond_transformers/l01_state_space_and_hybrids/) |
| ● | ★ Text diffusion | A model that starts from a line of blanks and fills them in any order, several at a time. | [open](https://xfloki.github.io/ai-inside-out/beyond-transformers/text-diffusion/) | [code](lessons/m11_beyond_transformers/l02_text_diffusion/) |
| ● | A tour of the frontier | Small recursive reasoning models, JEPA and graph neural networks: what each one bets on. | [open](https://xfloki.github.io/ai-inside-out/beyond-transformers/frontier-tour/) | [code](lessons/m11_beyond_transformers/l03_frontier_tour/) |

</details>

<details open>
<summary><b>12. Production and responsibility</b> · Running models for real, and doing it responsibly. <sub>(4/4)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Serving | Latency, throughput, batching, streaming and cost. | [open](https://xfloki.github.io/ai-inside-out/production-and-responsibility/serving/) | [code](lessons/m12_production_and_responsibility/l01_serving/) |
| ● | Observability and guardrails | Tracing, production evals and guardrails. | [open](https://xfloki.github.io/ai-inside-out/production-and-responsibility/observability-and-guardrails/) | [code](lessons/m12_production_and_responsibility/l02_observability_and_guardrails/) |
| ● | Security | Jailbreaks, injection, poisoning and privacy. | [open](https://xfloki.github.io/ai-inside-out/production-and-responsibility/security/) | [code](lessons/m12_production_and_responsibility/l03_security/) |
| ● | Limits and safety | Bias, limits, and alignment and safety as open problems. | [open](https://xfloki.github.io/ai-inside-out/production-and-responsibility/limits-and-safety/) | [code](lessons/m12_production_and_responsibility/l04_limits_and_safety/) |

</details>

<details open>
<summary><b>13. Capstones</b> · Projects that put the pieces together. <sub>(5/5)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Chat with your documents | A local RAG app, end to end. | [open](https://xfloki.github.io/ai-inside-out/capstones/chat-with-your-documents/) | [code](lessons/m13_capstones/c01_chat_with_your_documents/) |
| ● | A research agent | An agent with tools and MCP. | [open](https://xfloki.github.io/ai-inside-out/capstones/research-agent/) | [code](lessons/m13_capstones/c02_research_agent/) |
| ● | Train your own LLM | From data to a working model with BPE, evaluation and sampling. | [open](https://xfloki.github.io/ai-inside-out/capstones/train-your-own-llm/) | [code](lessons/m13_capstones/c03_train_your_own_llm/) |
| ● | Semantic image search | CLIP-based search over a folder of images. | [open](https://xfloki.github.io/ai-inside-out/capstones/semantic-image-search/) | [code](lessons/m13_capstones/c04_semantic_image_search/) |
| ● | ★ The odd one out: agents with hidden information | Several agents share a secret word and one does not: deduction, bluffing and voting between language models. | [open](https://xfloki.github.io/ai-inside-out/capstones/secret-word/) | [code](lessons/m13_capstones/c05_secret_word/) |

</details>

<details open>
<summary><b>14. AI for Java programmers</b> · The same ideas from the JVM: calling models, RAG, tools, agents and local inference in Java. <sub>(5/5)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Calling a model from Java | A model API is an HTTP call with a list of messages: build it with java.net.http, stream the answer, then use an SDK. | [open](https://xfloki.github.io/ai-inside-out/java-ai/calling-models/) | [code](lessons/m14_java_ai/l01_calling_models/) |
| ● | Embeddings and RAG in Java | Vectors, cosine similarity and retrieval in plain Java, then with the libraries Java teams use. | [open](https://xfloki.github.io/ai-inside-out/java-ai/embeddings-and-rag/) | [code](lessons/m14_java_ai/l02_embeddings_and_rag/) |
| ● | ★ Tools and agents in Java | Tool calling as a loop of typed messages: records for arguments, a registry of tools and an agent loop. | [open](https://xfloki.github.io/ai-inside-out/java-ai/tools-and-agents/) | [code](lessons/m14_java_ai/l03_tools_and_agents/) |
| ● | An MCP server in Java | What an MCP server is on the wire, and how to expose Java code as tools an MCP client can call. | [open](https://xfloki.github.io/ai-inside-out/java-ai/mcp-server/) | [code](lessons/m14_java_ai/l04_mcp_server/) |
| ● | A model inside the JVM | Running a small model inside the JVM: tensors, a forward pass and what a runtime does for you. | [open](https://xfloki.github.io/ai-inside-out/java-ai/local-inference/) | [code](lessons/m14_java_ai/l05_local_inference/) |

</details>

<details open>
<summary><b>15. AI engineering day to day</b> · The decisions around a model: which one, how to teach it your facts, how to change it safely, and how to keep it running. <sub>(6/6)</sub></summary>

|  | Lesson | You will understand | Page | Code |
| --- | --- | --- | --- | --- |
| ● | Choosing a model | Compare models on your own task: right answers against time, memory and price. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/choosing-a-model/) | [code](lessons/m15_ai_engineering/l01_choosing_a_model/) |
| ● | Prompt, RAG or fine-tune | Three ways to make a model do your job, and what each one can and cannot fix. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/prompt-rag-or-fine-tune/) | [code](lessons/m15_ai_engineering/l02_prompt_rag_or_fine_tune/) |
| ● | Changing without breaking | Change a prompt or a model and know what got worse before your users do. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/changing-without-breaking/) | [code](lessons/m15_ai_engineering/l03_changing_without_breaking/) |
| ● | A loop that runs without you | How to let an agent work while nobody watches: what starts it, how it checks itself, when it asks, and how you switch it off. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/a-loop-that-runs-without-you/) | [code](lessons/m15_ai_engineering/l04_a_loop_that_runs_without_you/) |
| ● | Calls that hold | What to do when a model is slow, busy or down, and how to know and limit what each task costs. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/calls-that-hold/) | [code](lessons/m15_ai_engineering/l05_calls_that_hold/) |
| ● | From laptop to production | How a program that calls a model is tested, packaged, released and watched. | [open](https://xfloki.github.io/ai-inside-out/ai-engineering/from-laptop-to-production/) | [code](lessons/m15_ai_engineering/l06_from_laptop_to_production/) |

</details>
<!-- course-map:end -->

## How a lesson is built

Every lesson has the same id everywhere, for example `m04_transformer/l05_build_a_gpt`, and the
same anatomy: a hook with the piece, the idea in one sentence, intuition with small numbers, the
mechanism step by step, the code, pitfalls, questions to check yourself, and where to go deeper.

```
lessons/m04_transformer/l05_build_a_gpt/      Python: model.py, export.py, test_*.py, README.md
web/src/content/lessons/m04_transformer/…mdx  the page
web/src/lessons/m04_transformer/…/            its interactive components
web/public/data/m04_transformer/…/            the data it shows, written by export.py
```

The animations are not videos: each one is a scene whose picture is a function of time, so you can
pause, step and scrub it on the site, and the GIFs here are captured from the same scenes.

## Built by agents, held together by a harness

This repository was written by AI coding agents working in parallel, and it is set up so that
agents and people can keep extending it without it drifting apart:

- [`AGENTS.md`](AGENTS.md): a one-screen map for agents, with nested rules in `lessons/` and `web/`.
- [`docs/CONVENTIONS.md`](docs/CONVENTIONS.md): the contract (layout, ownership, definition of done).
- The **lesson doctor** ([`scripts/check-lessons.mjs`](scripts/check-lessons.mjs)): a structural
  linter whose messages say how to fix what it finds.
- One gate, `pnpm check`, run in CI and by hand, with its fast checks also run at every commit; a scaffolder (`pnpm new:lesson`) and a
  reference lesson to copy; reviewer agents that rerun the code and look at the screenshots.

Why each of these exists is written down in [`docs/decisions/`](docs/decisions/), starting with
[how many agents produce one consistent codebase](docs/decisions/0006-consistency-harness.md).

## Contributing

Fixes, clearer explanations and new lessons are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
If something on a page is wrong or lost you, an issue that says where is already a contribution.

## License

Code is [MIT](LICENSE). Text, figures and media are [CC BY 4.0](LICENSE-CONTENT). Models,
datasets, photos and recordings from others keep their own licenses, named in the README of the lesson
that uses them.
