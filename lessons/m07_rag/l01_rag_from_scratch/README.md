# RAG from scratch

> Module 7, Retrieval-augmented generation · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/rag-from-scratch/)

Build retrieval-augmented generation in plain Python: chunk a handbook, embed it, retrieve the
closest chunks and let a small model answer from them.

![One question goes through the pipeline: it is embedded, the four closest chunks of the handbook are retrieved and pasted into the prompt, and the model answers with and without them](../../../web/public/media/m07_rag/l01_rag_from_scratch/rag-pipeline.gif)

## What is here

| File                    | What it does                                                                                       |
| ----------------------- | -------------------------------------------------------------------------------------------------- |
| `rag.py`                | The whole pipeline in about 140 lines: chunk, retrieve by cosine similarity, build the prompt, ask |
| `embedder.py`           | `embed` (all-MiniLM-L6-v2, cached) and `toy_embed` (word counting, no model, for tests)            |
| `corpus.py`, `corpus/`  | The Skerra Station handbook (24 Markdown pages) and 48 questions with evidence quotes              |
| `evaluate.py`           | Hit rate at k: how often a chunk that contains the evidence is among the k retrieved               |
| `demo.py`               | Ask one question and print every step                                                              |
| `record.py`             | Asks a real local model each preset question with and without retrieval                            |
| `permission.py`         | A control: the same questions without excerpts, but allowed to say that the handbook does not say  |
| `recorded_answers.json` | What the model said (committed, so nothing else needs a language model)                            |
| `with_libraries.py`     | The same search with `sentence-transformers` and scikit-learn                                      |
| `export.py`             | Writes the data the page shows to `web/public/data/m07_rag/l01_rag_from_scratch/`                  |
| `test_rag.py`           | Tests: chunk windows and offsets, a hand-computed ranking, the prompt, the pipeline, the exports   |

## The corpus

Skerra Station is a marine research station that does not exist. Its handbook was written for
this course, so no language model has read it during training: a correct answer about the ferry
timetable or fault code E-417 can only come from retrieval. Every lesson of this module searches
the same 24 pages (about 5,900 words). The handbook is written in British English, as a
station on a northern island would write it; the lesson's own text is American.

`corpus/questions.json` holds 48 questions of four kinds: `keyword` (12, an exact code or name
such as "PN 71-0193"), `paraphrase` (22, worded with few of the handbook's own words), `plain`
(12) and `unanswerable` (2). Each answerable question quotes the sentence that answers it. A
chunk that contains the whole quote is relevant, which lets code score retrieval for any way of
cutting the text.

## Run it

```bash
uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo                 # retrieval and the prompt
uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo "Who is the Boat Master?"
AIO_LLM=local uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo   # plus a real answer
uv run python -m lessons.m07_rag.l01_rag_from_scratch.demo --toy           # no model download at all
uv run python -m lessons.m07_rag.l01_rag_from_scratch.with_libraries       # the library version
uv run python -m lessons.m07_rag.l01_rag_from_scratch.export               # regenerate the page's data
uv run pytest lessons/m07_rag/l01_rag_from_scratch                         # tests
```

The first run downloads the embedding model, `all-MiniLM-L6-v2` (about 90 MB, Apache-2.0). `AIO_LLM=local` also downloads a
language model (`Qwen/Qwen3-0.6B` unless `AIO_LOCAL_MODEL` says otherwise; see
`lessons/common/llm.py`). The recorded answers come from `Qwen/Qwen3-1.7B` (Apache-2.0).

Expected output of the demo (three of the four excerpts shortened here):

```text
Indexed 24 documents as 100 chunks of up to 80 words.
Each chunk is a vector of 384 numbers.

Question: How near may I go to a baby seal?

Retrieved (cosine similarity, document, start of the chunk):
  1. 0.519  Wildlife code                # Wildlife code The animals were here first. Most of the isl...
  2. 0.463  The year at Skerra           are defrosted, the boats are lifted out for servicing and th...
  3. 0.462  Research programmes          that shelter among the fronds. The record shows that the for...
  4. 0.421  The year at Skerra           August are the busiest months, and every bed is taken. The m...

Prompt sent to the model (321 words):

  | Handbook excerpts:
  |
  | [1] Wildlife code: # Wildlife code The animals were here first. Most of the island is a nature reserve, and the station keeps its licence to work here only as long as every resident follows this code. ## Grey seals Grey seals give birth at Selkie Cove from October to December. During those three months the beach is closed to everyone except the seal team, and nobody may come closer than 50 metres to a pup anywhere on the island. A pup that
  |
  | [2] The year at Skerra: are defrosted, the boats are lifted out for servicing and ...
  |
  | [3] Research programmes: that shelter among the fronds. The record shows that ...
  |
  | [4] The year at Skerra: August are the busiest months, and every bed is taken. ...
  |
  | Question: How near may I go to a baby seal?
  | Answer in one or two sentences, using only the excerpts.

Answer [scripted]:
  (no language model configured: set AIO_LLM=local to generate an answer from this prompt)

Retrieval over the 46 answerable questions of the question set:
  hit rate at 1 = 70%, hit rate at 4 = 89%, hit rate at 10 = 96%
```

## How it works

**Index, once.** `chunk_corpus` cuts every document into windows of 80 words in which
neighbors share 20, so a sentence of up to 20 words that falls on a boundary is whole in at
least one chunk (a longer one can still be cut). The 24 pages become 100 chunks. The embedding model turns each chunk into a vector of 384 numbers
with length 1. Those 100 vectors, stacked into a matrix, are the entire index.

**Retrieve, per question.** The question is embedded with the same model. Because every vector
has length 1, the cosine similarity between the question $q$ and the embedding $e_i$ of chunk $i$
is their dot product, and one matrix product scores all chunks at once:

$$\text{score}_i = \cos(q, e_i) = \frac{q \cdot e_i}{\lVert q \rVert \, \lVert e_i \rVert} = q \cdot e_i$$

`top_k` keeps the 4 highest scores.

**Generate.** `build_prompt` writes the 4 chunks, numbered and labeled with their document
title, above the question, and a system prompt tells the model to answer only from those
excerpts and to say so when they do not contain the answer. The model never sees the rest of
the handbook.

**How well it works.** With these settings a chunk containing the evidence is the top result
for 70% of the 46 answerable questions, in the top 4 for 89% and in the top 10 for 96%. The
misses are instructive: "What is Barnacle?" (rank 18) and "Which instrument has part number
PN 71-0193?" (rank 36) hinge on one rare word that a sentence embedding blurs. The next lessons
attack those failures with better chunking, faster search, and keyword search with reranking.

**Recorded answers.** `record.py` asked `Qwen/Qwen3-1.7B` (temperature 0) each of the 12
preset questions twice. Closed-book, told only that it answers questions about the station, it
got none of the 12 right: it invented a crossing time ("1.5 to 2 hours"), a dinner hour, a fault
("a communication error"), a wind speed, a meeting point, a rescue time and a password ("Reef123"),
and it allowed a drone flight that the handbook forbids. With retrieval it answered all 8 questions whose evidence was retrieved correctly, and for the other 4 (two retrieval misses and
the two questions the handbook cannot answer) it said that the handbook
does not say, which is false for the two misses. `permission.py` is a control: with that
permission but no excerpts, the model declines both unanswerable questions, and still invents
other answers. Twelve
questions and one small model are an illustration, not a benchmark.

## Exported data

Everything is under `web/public/data/m07_rag/l01_rag_from_scratch/`.

| File                                        | Contents                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `corpus.json`                               | `documents[]` (`id`, `title`, `text`: the full Markdown) and `questions[]` (`id`, `kind`, `question`, `answer`, `doc`, `evidence`). Read by the other lessons of the module.                                                                                                                                                                                                                                                                                                                                                   |
| `chunks.json`                               | `settings` (`chunk_size`, `chunk_overlap`, `top_k`), `embedder` (`model`, `dim`), `layout` (how the map was made), `documents[]` (`id`, `title`, `n_chunks`), `chunks[]` (`id`, `doc`, `title`, `text`, `start`, `end`, `x`, `y`). `start` and `end` are character offsets in the document; `x` and `y` are map coordinates in [-1, 1].                                                                                                                                                                                        |
| `questions.json`                            | `generator` (the language model, its settings and both system prompts), `evaluation` (`k[]`, `hit_rate[]`, `hit_rate_by_kind{}`, `n_answerable`, `n_by_kind{}`), `questions[]`: one trace per preset question with `id`, `kind`, `question`, `reference`, `doc`, `evidence`, `x`, `y`, `scores[]` (cosine to every chunk, indexed by chunk id), `top[]` (ids of the 4 retrieved chunks, best first), `relevant[]` (ids of chunks that contain the evidence), `gold_rank`, `hit`, `prompt`, `answer_rag`, `answer_closed_book`. |
| `embeddings.bin`, `embeddings.tensors.json` | `chunks` (100 × 384 float32) and `questions` (12 × 384, in the order of `questions.json`). `scores` is exactly `chunks @ question`.                                                                                                                                                                                                                                                                                                                                                                                            |

The map is a t-SNE projection (exact method, cosine distance, perplexity 12) fitted on the chunks
and the 12 preset questions together. It is only a picture: retrieval uses the 384-dimensional
vectors.

## Go deeper

- Patrick Lewis and others, "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks"
  (NeurIPS 2020, arXiv:2005.11401). The paper that named the technique.
- Vladimir Karpukhin and others, "Dense Passage Retrieval for Open-Domain Question Answering"
  (EMNLP 2020, arXiv:2004.04906). Retrieval by embedding questions and passages, as done here.
- Nils Reimers and Iryna Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese
  BERT-Networks" (EMNLP 2019, arXiv:1908.10084). Where the `sentence-transformers` library and
  models such as all-MiniLM-L6-v2 come from.
