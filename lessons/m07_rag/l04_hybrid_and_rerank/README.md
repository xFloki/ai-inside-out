# Hybrid search and reranking

> Module 7, Retrieval-augmented generation · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/hybrid-and-rerank/)

BM25, fusion, cross-encoders, late interaction: four ways to rank the same 114 paragraphs, measured
on the same 46 questions.

## What is here

| File                        | What it does                                                                                 |
| --------------------------- | -------------------------------------------------------------------------------------------- |
| `bm25.py`                   | BM25 from scratch: tokenizer, IDF, term-frequency saturation, length normalization           |
| `fusion.py`                 | Reciprocal rank fusion (RRF) and, for contrast, weighted fusion of normalized scores         |
| `rerank.py`                 | Cross-encoder reranking of a short list (`cross-encoder/ms-marco-MiniLM-L6-v2`)              |
| `late_interaction.py`       | MaxSim from scratch, and token vectors from a real ColBERT model                             |
| `hybrid.py`                 | The pipeline: BM25 and dense retrieval, RRF, rerank. Keeps every intermediate ranking        |
| `evaluate.py`               | recall@k, MRR@10 and nDCG@10 from scratch; runs every method on every question               |
| `with_libraries.py`         | The same pipeline with `sentence-transformers` doing the neural steps                        |
| `corpus.py`, `embedder.py`  | The handbook cut into paragraphs; the MiniLM embedder with a disk cache                      |
| `export.py`                 | Writes the data the page shows to `web/public/data/m07_rag/l04_hybrid_and_rerank/`           |
| `test_hybrid_and_rerank.py` | Hand-computed BM25, RRF, MaxSim and metric values; export shape and reproducibility; offline |

## Run it

```bash
uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.bm25             # BM25 on three sentences
uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.hybrid "Who prepares the food?"
uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.evaluate         # the table below
uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.with_libraries   # the library version
uv run python -m lessons.m07_rag.l04_hybrid_and_rerank.export           # regenerate the page's data
uv run pytest lessons/m07_rag/l04_hybrid_and_rerank                     # tests
```

The first run of `evaluate` or `export` downloads three models (about 300 MB in total; `hybrid`
needs two of them) and takes a few minutes on a laptop CPU. Embeddings and scores are cached under `.cache/`, so
later runs take seconds.

Expected output of `bm25`:

```text
query: 'generator start'   N=3  avgdl=6.000
  idf(generator) = 0.9808   (in 1 of 3)
  idf(start) = 0.4700   (in 2 of 3)
  1.5570  'the generator failed to start'   [generator=1.0526  start=0.5044]
  0.4400  'start the engines and check the fuel'   [generator=0.0000  start=0.4400]
  0.0000  'the cook starts dinner at seven'   [generator=0.0000  start=0.0000]
```

Expected output of `hybrid "Who prepares the food?"` (the answer is the paragraph about Matteo
Ferrant, the cook, which shares no content word with the question):

```text
query: Who prepares the food?

bm25:
  1.   4.3553  [16_waste_and_recycling#2] Vegetable peelings, coffee grounds and tea leaves go into the compost ...
  2.   3.9786  [06_kitchen_and_meals#3] Fresh food arrives on the Friday ferry, so the best salads are eaten a...
  3.   3.1333  [06_kitchen_and_meals#4] No food or drink is allowed in either lab. The filter coffee machine, ...

dense:
  1.   0.4690  [06_kitchen_and_meals#0] Meals are eaten together in the Main House, and they are where most of...
  2.   0.4337  [06_kitchen_and_meals#2] Matteo Ferrant has been the station cook since 2014. He cooks six days...
  3.   0.3872  [06_kitchen_and_meals#3] Fresh food arrives on the Friday ferry, so the best salads are eaten a...

rrf:
  1.   0.0320  [06_kitchen_and_meals#3] Fresh food arrives on the Friday ferry, so the best salads are eaten a...
  2.   0.0315  [06_kitchen_and_meals#4] No food or drink is allowed in either lab. The filter coffee machine, ...
  3.   0.0311  [16_waste_and_recycling#2] Vegetable peelings, coffee grounds and tea leaves go into the compost ...

rerank:
  1.  -3.2616  [06_kitchen_and_meals#2] Matteo Ferrant has been the station cook since 2014. He cooks six days...
  2.  -5.0349  [06_kitchen_and_meals#0] Meals are eaten together in the Main House, and they are where most of...
  3.  -5.0890  [06_kitchen_and_meals#4] No food or drink is allowed in either lab. The filter coffee machine, ...
```

Expected output of `evaluate` (first table and the last three blocks; the per-kind tables are in
between):

```text
114 chunks, 46 questions with one gold chunk each

--- all (46 questions)
method                           recall@1   recall@3   recall@5  recall@10     mrr@10    ndcg@10
BM25                                0.500      0.717      0.804      0.826      0.613      0.666
Dense (MiniLM)                      0.717      0.870      0.891      1.000      0.807      0.852
Hybrid, weighted scores             0.761      0.848      0.870      0.957      0.819      0.851
Hybrid, RRF                         0.739      0.848      0.913      0.957      0.807      0.843
Hybrid, RRF + cross-encoder         0.848      0.978      1.000      1.000      0.915      0.937
Late interaction (ColBERT)          0.848      0.935      0.978      1.000      0.901      0.925

--- RRF alone, by how many results each retriever hands over (all questions)
depth   5: recall@10 0.957  mrr@10 0.805  gold in the top 20: 44 of 46
depth  10: recall@10 0.957  mrr@10 0.816  gold in the top 20: 46 of 46
depth  20: recall@10 0.957  mrr@10 0.807  gold in the top 20: 46 of 46
depth  50: recall@10 0.935  mrr@10 0.806  gold in the top 20: 44 of 46
depth 114: recall@10 0.935  mrr@10 0.806  gold in the top 20: 45 of 46

--- Is it the fusion or the reranker? The cross-encoder over two pools (all questions)
fused, top 20  gold first for 39 of 46  recall@10 1.000  mrr@10 0.915
dense, top 10  gold first for 39 of 46  recall@10 1.000  mrr@10 0.915

--- BM25 alone: the tokenizer matters (all questions)
plain          gold first for 23 of 46  recall@10 0.826  mrr@10 0.613
strip_plurals  gold first for 27 of 46  recall@10 0.848  mrr@10 0.671
```

## How it works

The corpus is the Skerra Station handbook from lesson 1, cut into its 114 paragraphs: one
paragraph is one chunk. Each paragraph is indexed together with its page title and section heading. Every answerable question
has exactly one gold paragraph: the one that contains its evidence quote.

**BM25** scores a paragraph by the query words it contains. The IDF is Lucene's, which never goes
negative. Lucene itself drops the constant factor `(k1 + 1)`, which changes the scores but not the order:

```text
score(q, d) = Σ over distinct query terms t in d:  idf(t) · tf · (k1 + 1) / (tf + k1 · (1 − b + b · len(d) / avgdl))
idf(t)      = ln(1 + (N − df(t) + 0.5) / (df(t) + 0.5))        k1 = 1.2, b = 0.75
```

Rare words weigh more (`idf`), repeating a word helps less and less (`k1`), and long paragraphs
are discounted (`b`). The tokenizer lowercases and keeps runs of `a-z0-9`; there is no stemming and
no stop-word list, so `start` does not match `starts`. `BM25` takes a `tokenizer` argument, and
`evaluate.py` uses it for one experiment: dropping a final `s` from each token puts the gold
chunk first for 27 questions instead of 23.

**Dense retrieval** is the cosine between MiniLM sentence vectors, as in lesson 1.

**Reciprocal rank fusion** joins the two top-20 lists using positions only: a paragraph earns
`1 / (60 + rank)` from each list that contains it.

**The cross-encoder** reads the question and one paragraph together and outputs one relevance
score. It runs on the 20 best fused candidates and re-orders them.

**Late interaction** keeps one 96-dimensional vector per token. The score is MaxSim: each query
token takes its best cosine among the paragraph's tokens, and those maxima are added up.

### What the numbers say

| Method                      | all (46) recall@1 | MRR@10 | keyword (12) recall@1 | paraphrase (22) recall@1 | plain (12) recall@1 |
| --------------------------- | ----------------- | ------ | --------------------- | ------------------------ | ------------------- |
| BM25                        | 0.500             | 0.613  | 1.000                 | 0.182                    | 0.583               |
| Dense (MiniLM)              | 0.717             | 0.807  | 0.750                 | 0.591                    | 0.917               |
| Hybrid, weighted scores     | 0.761             | 0.819  | 1.000                 | 0.591                    | 0.833               |
| Hybrid, RRF                 | 0.739             | 0.807  | 1.000                 | 0.545                    | 0.833               |
| Hybrid, RRF + cross-encoder | 0.848             | 0.915  | 1.000                 | 0.727                    | 0.917               |
| Late interaction (ColBERT)  | 0.848             | 0.901  | 1.000                 | 0.773                    | 0.833               |

- BM25 is perfect on questions that contain an exact code or name (`E-417`, `PN 71-0193`,
  `Old Bertha`) and poor on paraphrases, where the question and the answer share few words.
- The dense retriever is the mirror image: it puts the gold paragraph first for only 9 of the 12
  keyword questions, but it always has it in the top 10.
- Fusion repairs the keyword questions, yet on this corpus RRF alone is no better than the dense
  retriever overall (MRR@10 0.807 for both), and its recall@10 is lower (0.957 against 1.000).
  A paragraph that only one retriever found cannot outrank paragraphs that both found, even at
  mediocre positions. Fusion buys robustness across kinds of question, not a guaranteed gain.
- The cross-encoder turns the fused short list into the best ranking of the pipeline. It can only
  re-order what it is given: the depth block of `evaluate` shows how many gold paragraphs reach its
  pool of 20 as the fusion depth changes.
- A trained late-interaction model matches the three-stage pipeline here with a single scoring
  step, at the cost of storing one vector per token instead of one per paragraph.

These are 46 questions over one small, clean corpus. Differences of one or two questions (0.02 to
0.04 in the table) are noise.

## Exported data

All files are `aio-data/1` JSON in `web/public/data/m07_rag/l04_hybrid_and_rerank/`. Chunks are
referred to by their index in `chunks.json`.

| File              | Payload                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `chunks.json`     | `chunks`: 114 × `{id, doc, title, heading, text}`. The indexed string is `title. heading. text` (the heading is left out when empty)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| `rankings.json`   | `methods`: 6 × `{id, label}` (`bm25`, `dense`, `weighted`, `rrf`, `rerank`, `late`); `top` = 10; `fusion_depth` = 20; `rerank_pool` = 20; `rrf_k` = 60; `questions`: 48 × `{id, kind, question, answer, gold, gold_rank, top, bm25_terms, bm25_contributions, rrf_ranks}`. `gold` is the gold chunk index (null when unanswerable). `gold_rank[method]` is its 1-based rank in that method's list, or null when the list does not contain it. `top[method]` is up to 10 `[chunk, score]` pairs, best first. `bm25_terms` is `{term, idf, df}` per distinct query term. `bm25_contributions[i][j]` is what term `j` adds to the score of BM25 result `i`. `rrf_ranks[i]` is `[rank in BM25 list, rank in dense list]` (null when absent) for RRF result `i` |
| `metrics.json`    | `methods`, `kinds` (`all`, `keyword`, `paraphrase`, `plain`), `metrics`, `n_questions` per kind, `n_chunks`, `table[method][kind][metric]`, `depth_sweep` (RRF alone at fusion depths 5, 10, 20, 50 and 114, with `gold_in_rerank_pool`), `storage` (`dense_dim`, `late_dim`, `late_vectors_per_chunk`) and `tokenizer_experiment` (BM25 with the plain tokenizer and with plurals stripped: `gold_first`, `recall@10`, `mrr@10`)                                                                                                                                                                                                                                                                                                                          |
| `bm25_index.json` | Everything needed to score a typed query in the browser: `k1`, `b`, `n_docs`, `avgdl`, `doc_len[chunk]`, `idf[term]`, `postings[term]` = list of `[chunk, tf]`. Tokenize the query as described above, keep distinct terms, and sum `idf · tf · (k1 + 1) / (tf + k1 · (1 − b + b · doc_len / avgdl))` over the postings of each term                                                                                                                                                                                                                                                                                                                                                                                                                       |

Scores are not comparable across methods: BM25 scores are unbounded sums, dense scores are
cosines, RRF scores are sums of `1 / (60 + rank)`, cross-encoder scores are logits (negative values
are normal), late-interaction scores are sums over 32 query tokens.

## Models

| Model                                    | Role                          | Size                              | License    |
| ---------------------------------------- | ----------------------------- | --------------------------------- | ---------- |
| `sentence-transformers/all-MiniLM-L6-v2` | dense retriever               | 22.7 M parameters, 384 dimensions | Apache-2.0 |
| `cross-encoder/ms-marco-MiniLM-L6-v2`    | reranker                      | 22.7 M parameters                 | Apache-2.0 |
| `answerdotai/answerai-colbert-small-v1`  | late interaction, 96 d tokens | 33.4 M parameters                 | Apache-2.0 |

The ColBERT model is loaded with plain `transformers`: `BertModel` for the encoder, plus the
96 × 384 projection matrix read from the checkpoint. Queries get the `[Q]` marker and are padded
to 32 tokens with `[MASK]`; chunks get the `[D]` marker and lose their punctuation tokens.

## With real libraries

`with_libraries.py` uses `SentenceTransformer.encode`, `util.semantic_search` and
`CrossEncoder.rank`. No BM25 package is installed in this repository, so the lexical side stays
our own class. In production BM25 usually comes from the search engine: Elasticsearch scores
with BM25 by default, with `k1 = 1.2` and `b = 0.75`, and offers reciprocal rank fusion with a
default rank constant of 60 (Elasticsearch documentation, checked in December 2026).

## Go deeper

- Stephen Robertson and Hugo Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond",
  Foundations and Trends in Information Retrieval 3(4), 2009.
- Gordon V. Cormack, Charles L. A. Clarke and Stefan Büttcher, "Reciprocal Rank Fusion outperforms
  Condorcet and Individual Rank Learning Methods", SIGIR 2009.
- Rodrigo Nogueira and Kyunghyun Cho, "Passage Re-ranking with BERT", 2019 (arXiv:1901.04085).
- Omar Khattab and Matei Zaharia, "ColBERT: Efficient and Effective Passage Search via
  Contextualized Late Interaction over BERT", SIGIR 2020 (arXiv:2004.12832).
