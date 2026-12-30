# GraphRAG

> Module 7, Retrieval-augmented generation · lesson 10, optional · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/graph-rag/)

A search index usually stores pieces of text. This lesson stores what the text talks about: a
language model reads every paragraph once and writes facts (thing, relation, thing), the facts
become a graph, and a search is a walk over it. The walk is measured against hybrid search, with
and without a reranker, on 80 questions.

The short answer: the graph is best at "tell me everything about X", and hybrid search with a
reranker is better at the rest, without a graph.

## What is here

| File                | What it is                                                                   |
| ------------------- | ---------------------------------------------------------------------------- |
| `graph_rag.py`      | The graph, the walk (personalized PageRank) and the search. Start here       |
| `extract.py`        | The prompt that turns a paragraph into facts, and the parser                 |
| `hybrid.py`         | The rival: BM25, embeddings, rank fusion, reranking                          |
| `names.py`          | What joining the several names of one thing changes                           |
| `bridges.py` | Why the walk misses the second paragraph |
| `loop.py`           | The other rival: search, read, search again                                  |
| `evaluate.py`       | Five searches on the same questions                                          |
| `questions.json`    | 24 questions of two paragraphs and 10 lists, written before the graph        |
| `corpus.py`         | Loads the handbook and the questions                                         |
| `embedder.py`       | The embedding model and the reranker, and offline stand-ins for the tests    |
| `with_libraries.py` | The same walk with NetworkX |
| `export.py` | Writes the page's data to `web/public/data/m07_rag/l10_graph_rag/` |
| `test_graph_rag.py` | Small graphs checked by hand, and every number the page quotes; offline |
| `recorded.py`       | Replays the model's replies                                                  |
| `recordings/`       | Every reply of Gemma 4 E4B (Q4_K_M), with its tokens and its time            |
| `record.py`         | Records them again                                                           |

To record with another model, see the top of `record.py`. It took 28 minutes for the graph on
4 CPU cores.

## Run it

From the repository root:

```bash
uv run python -m lessons.m07_rag.l10_graph_rag.evaluate        # print the comparison
uv run python -m lessons.m07_rag.l10_graph_rag.graph_rag "What is RV Kittiwake used for?"
uv run python -m lessons.m07_rag.l10_graph_rag.with_libraries  # the walk with NetworkX
uv run python -m lessons.m07_rag.l10_graph_rag.export          # regenerate the page's data
uv run pytest lessons/m07_rag/l10_graph_rag                    # the tests, offline
```

The first run downloads the embedding model and the reranker, about 90 MB each. NetworkX is
installed with PyTorch, so it is not a new dependency.

## Expected output

```text
114 paragraphs, 909 facts, 992 things

          one paragraph  two paragraphs  everything about X
hybrid         42 of 46        11 of 24                 68%
rerank         46 of 46        16 of 24                 81%
loop           40 of 46        15 of 24                 73%
facts          38 of 46        10 of 24                 89%
graph          38 of 46        14 of 24                 92%
```

## How it works

Every paragraph and every thing is a node. A fact links its two things, and a paragraph is linked to
the things it mentions. For a question, the 5 closest facts by embedding give the starting things.
A walker follows random links and jumps back to the start half of the time. The share of time it
spends on each paragraph is its score: `r = 0.5 * s + 0.5 * P @ r`, repeated until it settles.

## What to notice

- **Two effects, not one.** Searching the facts without any link gives 89% on lists, so
  most of that gain comes from the facts. The links are what helps with two paragraphs, 10 to 14.
- **The start decides.** In 8 of the 10 lost two-paragraph questions only the second paragraph is
  missing. In the 14 it wins, that paragraph always mentions a starting thing; in those 8, 3 times.
  A perfect link between the two brings back none; starting on it brings back 7
  (`bridges.py`, which uses the known answer, so it is a test and not a method).
- **The settings hardly matter.** With 3, 5 or 10 starting facts and a chance to jump back from 0.15
  to 0.9, the graph finds 36 to 38, 12 to 15 and 89 to 96%. The page uses 5 and 0.5, chosen before
  measuring.
- **Linking similar names did not help.** Adding a link between every two things whose names have a
  cosine similarity of 0.8 or more (141 pairs) changes no total except the last, to 94%.
- **Small numbers.** 24 and 10 questions, one handbook, one extraction model.

## Go deeper

- Bernal Jiménez Gutiérrez and others, _From RAG to Memory_ (2025), <https://arxiv.org/abs/2502.14802>
- Darren Edge and others, _From Local to Global_ (2024), <https://arxiv.org/abs/2404.16130>
- Haoyu Han and others, _RAG vs. GraphRAG_ (2025), <https://arxiv.org/abs/2502.11371v3>
