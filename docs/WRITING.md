# Writing guide

How lessons are written, so that 69 lessons by many hands read as one course. The structure rules
here are checked by the lesson doctor; the rest is checked by reviewers with the rubric in the
`review-lesson` skill.

## The reader

A motivated person who can read Python and remembers school math, and who wants to understand how
AI works, not only how to call it. They are smart and busy. They have this page open next to the
interactive piece and will try things. Write for them, not for a reviewer and not for an expert
who already knows the answer.

## Voice

- **Second person, present tense, active.** "You multiply each weight by its input", not "the
  weights are multiplied" and not "we multiply".
- **Concrete before general.** Show the example with small numbers first, then the formula, then
  the name. A learner who has seen `[2, 1] · [3, 4] = 10` is ready for $\mathbf{a} \cdot \mathbf{b}$.
- **Numbers over adjectives.** "835,000 parameters, 3.3 MB" instead of "a small model". "Three times
  slower" instead of "much slower". Every number comes from code in this repo or from a cited source.
- **Short sentences, one idea each.** If a sentence needs two commas and a dash, split it.
- **Define a term the first time it appears,** in the same sentence, and wrap it in `Term` so it
  links to the glossary. Never use a term before the lesson that introduces it without a one-line
  reminder and a link to that lesson.
- **Calm.** No hype ("revolutionary", "magic", "seamless"), no exclamation marks, no emoji, no
  "simply" or "obviously" (if it were obvious, the reader would not be here), no "let's dive in".
- **Honest.** Say what is not known, what is simplified, and what the small model on the page
  cannot do that large ones can. Label anything hand-made as illustrative.
- **American spelling** (tokenization, normalize, color, modeling), because that is what the
  identifiers, the libraries and the papers use. Contractions are fine.
- **Sentence case** for every heading and title: "Build a GPT", "Why order needs encoding".

## Anatomy of a lesson page

One idea per lesson, 900 to 1,800 words of prose. These sections, in this order. The h2 headings
are fixed (a subtitle after a colon is allowed); the hook has no heading.

| Section                       | What goes in it                                                                                                                                                                                              | Length           |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------- |
| Hook                          | One question the learner cares about, then the star piece, playable at once. No theory yet.                                                                                                                  | under 80 words   |
| `## The idea in one sentence` | Exactly one sentence that a learner could repeat tomorrow.                                                                                                                                                   | under 35 words   |
| `## Intuition`                | One concrete example with small numbers, worked by hand. An analogy only if it is exact where it matters, and say where it stops being true.                                                                 | 150 to 300 words |
| `## Inside`                   | The mechanism step by step: each step is a sentence, a formula, and what it does to the example. A scene or figure carries the steps.                                                                        | 300 to 600 words |
| `## Code`                     | The from-scratch implementation shown with `CodeFromRepo`, each region introduced by what to look for. Then "With real libraries": the same thing in a few lines of PyTorch, scikit-learn or `transformers`. | 150 to 300 words |
| `## Pitfalls`                 | Three to five mistakes people really make, each with why it is wrong and what is right.                                                                                                                      | 100 to 250 words |
| `## Check yourself`           | Three to five `Quiz` or `Exercise` items.                                                                                                                                                                    |                  |
| `## Go deeper`                | Two to five verified sources, each with a line on why to read it.                                                                                                                                            |                  |

**The hook is answered by the end.** If the hook asks "Why does a learning rate of 1.1 explode?",
somewhere in "Inside" or "Pitfalls" the page says why, in those words.

**Play first.** The first interactive piece comes before the first heading. Its "try this" prompt
is one instruction with a visible result: "Drag the learning rate past 1.0 and press play."

**Check yourself tests understanding, not recall.** At least one item can only be answered by
playing with the piece ("Set temperature to 0.2. Which token wins every time, and why?"). Every
wrong option explains why it is wrong. No trick questions.

## Terminology

Use these forms, in prose and in UI text. In code, use the identifier in the right column.

| Write                                                                           | Not                                       | In code                         |
| ------------------------------------------------------------------------------- | ----------------------------------------- | ------------------------------- |
| token, tokenizer, tokenization                                                  | word piece, tokeniser                     | `tokens`, `tokenizer`           |
| embedding (the vector), to embed                                                | encoding (for vectors)                    | `embedding`, `emb`              |
| vector, matrix, tensor (3 or more axes)                                         | array (in prose)                          |                                 |
| parameters (all learned numbers); weights and biases (the two kinds)            | "weights" for everything                  | `params`, `weight`, `bias`      |
| logits (always plural), probabilities                                           | scores, raw outputs                       | `logits`, `probs`               |
| loss                                                                            | cost, error (as the name of the function) | `loss`                          |
| gradient descent, learning rate                                                 | step size                                 | `lr`                            |
| backpropagation (first use), backprop after that                                | back-propagation                          |                                 |
| self-attention, multi-head attention, attention head                            | self attention                            | `n_head`                        |
| query, key, value                                                               |                                           | `q`, `k`, `v`                   |
| transformer block; MLP (inside a block)                                         | layer (for a block); feed-forward network | `Block`, `mlp`                  |
| residual stream                                                                 | skip path                                 |                                 |
| layer normalization (LayerNorm)                                                 | layer norm (in prose)                     | `ln_1`, `ln_f`                  |
| context window; context length                                                  | context size                              | `block_size`                    |
| large language model (LLM) on first use, then LLM or "model"                    | "AI" for a model                          |                                 |
| pretraining, fine-tuning, to fine-tune                                          | pre-training, finetuning                  |                                 |
| prompt, system prompt                                                           | system message (in prose)                 | `system`                        |
| temperature, top-k, top-p                                                       | Top-K, nucleus (alone)                    | `temperature`, `top_k`, `top_p` |
| retrieval-augmented generation (RAG) on first use                               |                                           |                                 |
| chunk, to chunk                                                                 | passage, split (noun)                     | `chunks`                        |
| vector search; nearest neighbors                                                | similarity lookup                         |                                 |
| reranker, to rerank                                                             | re-ranker                                 |                                 |
| tool use; tool call (one request); function calling (name it once as a synonym) | plugin                                    | `tool_calls`                    |
| agent (a model, tools and a loop)                                               | bot, AI assistant (for an agent)          |                                 |
| Model Context Protocol (MCP) on first use                                       |                                           |                                 |
| dataset, hyperparameter, checkpoint                                             | data set, hyper-parameter                 |                                 |
| training, validation and test sets                                              | dev set                                   | `train`, `val`, `test`          |
| open-source (adjective), open source (noun)                                     | opensource                                |                                 |
| zero-shot, few-shot                                                             | zero shot                                 |                                 |
| k-NN, k-means                                                                   | KNN, K-Means                              |                                 |
| GPU, CPU, RAM, MB, GB                                                           | gpu, Mb                                   |                                 |

Two words are ours and stay consistent on every page:

- **Piece**: an interactive component inside its instrument frame. In prose, call it by what it
  shows ("the playground above", "the attention map"), not "the widget" or "the demo".
- **Scene**: a piece with a timeline that can be played, paused, stepped and scrubbed.

## Notation

One notation for the whole course. If a paper uses another, say so once and keep ours.

| Thing                     | Symbol                                                  | Notes                                                                          |
| ------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------ |
| Scalar                    | $x$, $y$, $a$                                           | italic lowercase                                                               |
| Vector                    | $\mathbf{x}$, $\mathbf{h}$, $\mathbf{e}$                | bold lowercase; $\mathbf{e}$ for an embedding, $\mathbf{h}$ for a hidden state |
| Matrix                    | $W$, $X$, $Q$, $K$, $V$                                 | italic uppercase                                                               |
| Parameters, all of them   | $\theta$                                                |                                                                                |
| Loss                      | $\mathcal{L}$                                           |                                                                                |
| Learning rate             | $\eta$                                                  |                                                                                |
| Logits, probabilities     | $\mathbf{z}$, $\mathbf{p}$                              | $p_i = \mathrm{softmax}(\mathbf{z})_i$                                         |
| Temperature               | $\tau$                                                  | not $T$, which is sequence length                                              |
| Sequence length, position | $T$, $t$                                                |                                                                                |
| Vocabulary size           | $V$ in text is avoided; write $\lvert\mathcal{V}\rvert$ | $V$ is the value matrix                                                        |
| Model width, head width   | $d_\text{model}$, $d_k$                                 |                                                                                |
| Layers, heads             | $L$, $H$                                                | index layers with $\ell$                                                       |
| Batch size                | $B$                                                     |                                                                                |
| Number of examples, index | $N$, $i$                                                |                                                                                |
| Transpose, dot product    | $W^\top$, $\mathbf{a} \cdot \mathbf{b}$                 |                                                                                |
| Expectation, probability  | $\mathbb{E}[\cdot]$, $P(\cdot)$                         |                                                                                |

Shapes are written in code font with named axes, in the order PyTorch uses them:
`(batch, time, d_model)`. Every formula is followed by a sentence that says what it does in plain
words, and where possible by the same computation on the lesson's small example.

## Numbers and units

- Digits for anything measured or counted: "4 layers", "65 characters", "0.8 million parameters".
- Thousands separators in prose: 1,115,394. In an instrument, compact forms: 835k, 3.3 MB, 7.8 it/s.
- Two or three significant digits unless more matter: loss 2.04, not 2.0412897.
- Say what hardware and how long: "15 minutes on 4 CPU cores, no GPU".
- Approximate values say so: "about 4 characters per token in English".

## Sources and current facts

- A paper is cited as: Vaswani et al., _Attention Is All You Need_ (2017). Add an arXiv id or a URL
  only when you have opened it and it is the right paper. Never cite from memory alone.
- Claims about current models, products, prices or limits are checked with a web search at writing
  time and dated in the sentence: "as of December 2026". Prefer primary sources.
- Model and dataset licenses are named in the README of the lesson that downloads them.
- If something is contested or unknown, say that, and who holds which view.

## Figures, color and code

- Color always means the same kind of thing (the data palette in `DESIGN.md`): tokens, vectors,
  attention, parameters, gradients, probabilities, tools. Use the same colors for the same things
  in prose highlights. Never use color as decoration.
- Every figure and piece has a caption that says what to look at, not what it is.
- Code on the page comes from the repository through `CodeFromRepo`, never pasted. Introduce each
  region with the one thing to notice in it. Keep a region under about 40 lines.
- Inline code font is for identifiers, shapes, file names and commands. Not for emphasis.

## Lesson README

The README next to the code is the lesson's GitHub face: someone lands there from a search and
must be able to run the code in a minute. It is a technical summary, not a copy of the page.

1. `# Title`, then one line with module, lesson number and a link to the interactive page.
2. One or two sentences: what you will understand.
3. The GIF of the star piece, if the lesson has one.
4. `## What is here`: a table of files and what each does.
5. `## Run it`: the exact commands, and the real output of the demo.
6. `## How it works`: 150 to 300 words and the one formula that matters.
7. `## Go deeper`: the same verified sources as the page.

## Before you call it written

Read the page top to bottom as the reader would, with the piece open:

- Can you say the idea in one sentence without looking? Is that the sentence on the page?
- Is any term used before it is defined? Any step that needs something the learner has not seen?
- Does the "try this" produce what the text says it produces? Do the numbers in the text match
  the numbers in the piece?
- Could a paragraph be deleted without losing the idea? Delete it.
