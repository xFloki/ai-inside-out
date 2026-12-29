# Vector search

> Module 7, Retrieval-augmented generation · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/vector-search/)

Brute force, IVF, HNSW and product quantisation.

<!-- TODO(scaffold): once `pnpm capture m07_rag/l03_vector_search` has run, embed the GIF here:
![Vector search](../../../web/public/media/m07_rag/l03_vector_search/PIECE.gif)
-->

## What is here

| File                    | What it does                                                                                              |
| ----------------------- | --------------------------------------------------------------------------------------------------------- |
| `exact.py`              | Squared distances and brute-force search, the baseline that is always right                               |
| `ivf.py`                | k-means and the inverted file index: search only the `nprobe` nearest clusters                            |
| `hnsw.py`               | HNSW from scratch: insert, layered greedy descent, `ef` beam search, neighbour selection                  |
| `pq.py`                 | Product quantisation: `m` bytes per vector, distances from look-up tables, exact re-ranking               |
| `benchmark.py`          | Recall@10 against distance computations on 10,000 real sentence embeddings                                |
| `embedder.py`           | Lines of Tiny Shakespeare embedded with all-MiniLM-L6-v2, cached under `.cache/`                          |
| `with_libraries.py`     | The same searches with scikit-learn, and with FAISS and hnswlib when they are installed                   |
| `export.py`             | Writes the data the page shows to `web/public/data/m07_rag/l03_vector_search/`                            |
| `test_vector_search.py` | Tests: hand-computed cases, agreement with scikit-learn, recall thresholds, replay of the exported traces |

## Run it

```bash
uv run python -m lessons.m07_rag.l03_vector_search.hnsw             # demo on random vectors, 10 s, no model
uv run python -m lessons.m07_rag.l03_vector_search.benchmark        # all indexes on real embeddings
uv run python -m lessons.m07_rag.l03_vector_search.with_libraries   # compare with real libraries
uv run python -m lessons.m07_rag.l03_vector_search.export           # regenerate the page's data
uv run pytest lessons/m07_rag/l03_vector_search                     # tests
```

Expected output of the demo:

```text
3,000 vectors, M = 12, nodes per layer: [3000, 249, 18, 2]
exact search    recall@10 1.000   3,000 distance computations per query
HNSW ef =  10   recall@10 0.947     132 distance computations per query
HNSW ef =  30   recall@10 0.997     195 distance computations per query
HNSW ef = 100   recall@10 1.000     277 distance computations per query
```

The benchmark downloads Tiny Shakespeare (1.1 MB) and the embedding model (about 90 MB) the
first time. Embedding 10,200 lines and measuring every index took about 13 minutes on the 4-core
cloud CPU this was built on, while it was busy with other jobs; the result is then cached under
`.cache/m07_rag/` and later runs print it at once. Its output:

```text
10,000 vectors, 384 dimensions, 200 queries, recall@10

exact         recall 1.000   10,000 distance computations per query

IVF, 100 lists
  nprobe    1   recall 0.338      221
  nprobe    2   recall 0.454      342
  nprobe    3   recall 0.520      459
  nprobe    5   recall 0.602      685
  nprobe    8   recall 0.680    1,019
  nprobe   12   recall 0.742    1,457
  nprobe   20   recall 0.823    2,319
  nprobe   35   recall 0.907    3,922
  nprobe   60   recall 0.968    6,492
  nprobe  100   recall 1.000   10,100

HNSW, M = 8, nodes per layer [10000, 1201, 158, 21, 5, 1, 1]
  ef       10   recall 0.580      192
  ef       15   recall 0.656      242
  ef       20   recall 0.720      294
  ef       30   recall 0.788      386
  ef       50   recall 0.880      557
  ef       80   recall 0.929      804
  ef      120   recall 0.962    1,108
  ef      200   recall 0.982    1,666
  ef      400   recall 0.991    2,826

HNSW, M = 16, nodes per layer [10000, 609, 41]
  ef       10   recall 0.742      315
  ef       15   recall 0.832      408
  ef       20   recall 0.866      487
  ef       30   recall 0.913      645
  ef       50   recall 0.960      947
  ef       80   recall 0.985    1,362
  ef      120   recall 0.991    1,855
  ef      200   recall 0.996    2,706
  ef      400   recall 0.998    4,299

PQ, 256 centroids per piece (a raw vector takes 1,536 bytes)
    8 bytes (192x smaller)   recall 0.318   after exact re-ranking of the top 100: 0.746
   16 bytes ( 96x smaller)   recall 0.456   after exact re-ranking of the top 100: 0.890
   32 bytes ( 48x smaller)   recall 0.601   after exact re-ranking of the top 100: 0.978
   48 bytes ( 32x smaller)   recall 0.683   after exact re-ranking of the top 100: 0.992
   96 bytes ( 16x smaller)   recall 0.805   after exact re-ranking of the top 100: 1.000

HNSW cost as the index grows (M = 16, ef = 50)
  n    500   exact    500   HNSW   406   recall 0.999
  n  1,000   exact  1,000   HNSW   579   recall 0.992
  n  2,000   exact  2,000   HNSW   730   recall 0.984
  n  5,000   exact  5,000   HNSW   872   recall 0.969
  n 10,000   exact 10,000   HNSW   947   recall 0.960

Nearest lines to: 'No, not till Thursday; there is time enough.'
  0.605  My lord, I would that Thursday were to-morrow.
  0.570  Well get you gone: o' Thursday be it, then.
  0.511  That may be must be, love, on Thursday next.
```

`with_libraries.py` prints, with FAISS 1.16 and hnswlib 0.8 installed (`uv pip install faiss-cpu
hnswlib`; they are not dependencies of this repository, and without them the script says so and stops
after the second line):

```text
exact search: ours and scikit-learn agree on 100% of the ids
HNSW from scratch (M=16, ef=50): recall@10 = 0.941
FAISS IndexHNSWFlat: recall@10 = 0.937
FAISS IVF32,PQ8x6, nprobe 8: recall@10 = 0.540
hnswlib: recall@10 = 0.945
```

hnswlib inserts with several threads, so its number moves by a few thousandths from run to run.

## How it works

Finding the stored vectors nearest to a query is easy to do exactly: compute the distance to all
`n` of them (`exact.py`). That costs `n` distance computations per query, which is too slow for
millions of vectors. The three indexes here give up a little recall to do far less work, or to use
far less memory. All of them use the squared Euclidean distance; for unit-length vectors it ranks
exactly like cosine similarity, because `|a - b|² = 2 - 2 a·b`.

**IVF** (`ivf.py`) clusters the vectors with k-means and keeps one list of ids per cluster. A query
is compared with the centroids, then only with the vectors in the `nprobe` nearest lists.

**HNSW** (`hnsw.py`) links every vector to a few near neighbours, in layers. Layer 0 holds every
node; each node also lives on the layers up to a random level `⌊-ln(u) / ln(M)⌋`, so each layer
has about `1/M` of the nodes below it. A search enters at the single top node, moves greedily to
whichever neighbour is closer until none is, drops one layer, and repeats. On layer 0 it keeps the
`ef` best nodes found so far and expands the nearest unexpanded one until that one is farther than
the worst of the `ef`. Insertion runs the same search to find a new node's neighbours, then keeps a
candidate only if it is closer to the new node than to every neighbour already kept (the selection
heuristic), which preserves links between clusters.

**PQ** (`pq.py`) cuts each vector into `m` pieces and stores, for each piece, the number of the
nearest of 256 learned centroids: `m` bytes per vector. The distance from a query to a stored
vector is the sum of `m` look-ups in a table built once per query, and it equals the exact distance
to the decoded vector.

The code follows Algorithms 1, 2, 4 and 5 of the HNSW paper. Simplifications: no deletions; the
heuristic neither extends its candidate set nor keeps pruned connections; a new node gets up to `M`
links on every layer and existing nodes are pruned to `2M` on layer 0 and `M` above.

## Headline numbers

On 10,000 MiniLM embeddings (384 dimensions), 200 queries, recall@10:

- Exact search: 10,000 distance computations per query.
- IVF with 100 lists needs 3,922 (`nprobe = 35`) to reach 0.907 and 6,492 to reach 0.968. In 384
  dimensions the neighbours of a query are spread over many cells.
- HNSW with `M = 16` reaches 0.960 with 947 and 0.985 with 1,362: about a tenth of brute force.
  With `M = 8` it reaches 0.880 with 557, and has half the links to store.
- As the index grows from 500 to 10,000 vectors (20 times more), an HNSW query at `ef = 50` goes
  from 406 to 947 distance computations (2.3 times more).
- PQ at 32 bytes per vector (48 times smaller than float32) has recall 0.601 on its own and 0.978
  after re-ranking its top 100 with exact distances.

## Exported data

All three files are `aio-data/1` (`{"meta": …, "data": …}`); the fields below are inside `data`.
Node ids are positions in `points`.

### `graph.json`: the star piece

Written with full precision. Every coordinate is rounded to four decimals **before** the graph is
built and searched, so a browser that reads this file computes with exactly the numbers Python used.

| Field             | Meaning                                                                                                          |
| ----------------- | ---------------------------------------------------------------------------------------------------------------- |
| `params`          | `M` (5), `M0` (10), `ef_construction` (40), and the `ef` (6) and `k` (3) of the recorded searches                |
| `points`          | 300 points `[x, y]` in the unit square: seven clusters and a thin haze                                           |
| `levels`          | top layer of each node (0, 1 or 2)                                                                               |
| `links`           | `links[node][layer]`: ids that `node` links to on that layer. Directed: `a` may list `b` without `b` listing `a` |
| `entry`           | the node every search starts from (the only one on the top layer that matters)                                   |
| `nodes_per_layer` | `[300, 62, 8]`                                                                                                   |
| `queries`         | eight preset queries, see below                                                                                  |

Each query has `point`, `exact` (the true `k` nearest, nearest first), `result` (what HNSW
returned), `recall`, `n_dist` (distance computations used), `trace`, and `checks`: the same query
at `ef` 1, 3, 12 and 30 with its `result`, `n_dist` and `n_steps`, for testing a port at other
beam widths. The seventh query (`[0.36, 0.67]`) misses true neighbours at `ef` 1 and 3.

**Trace format.** `trace` is the list of steps of `HNSW.search`, in order. One step is one node
taken from the candidate heap:

| Field       | Meaning                                                                                                                     |
| ----------- | --------------------------------------------------------------------------------------------------------------------------- |
| `layer`     | the layer being searched; steps go from the top layer down to 0                                                             |
| `node`      | the candidate that was popped                                                                                               |
| `evaluated` | its neighbours on this layer that had not been visited, in link order; one distance computation each. Absent on a stop step |
| `stop`      | `true` when the popped candidate is farther than the worst kept result, which ends this layer                               |
| `results`   | the kept set after the step, nearest first: one node on upper layers, up to `max(ef, k)` on layer 0                         |
| `n_dist`    | distance computations so far, counting the first one to the entry point                                                     |

A layer also ends silently when its candidate heap is empty. The search then continues on the layer
below from that layer's `results`; the first step of a layer therefore pops the node the previous
layer ended on. The answer is the first `k` of the last `results`.

**Porting the search** (the test `test_committed_graph_replays_to_the_recorded_traces` does this
in Python from the exported file alone):

1. `d(a) = dx*dx + dy*dy` in double precision, `dx` first. No square root.
2. Start with `best = [(d(entry), entry)]`. For `layer = levels[entry]` down to 1 run
   `search_layer(best, ef=1, layer)`; then run `search_layer(best, ef=max(ef, k), 0)`.
3. `search_layer`: `visited` = the entry nodes; `candidates` = min-heap and `results` = max-heap of
   `(distance, id)`. Pop the smallest candidate `c`. If `c > worst(results)`, stop. Otherwise take
   the unvisited ids of `links[c][layer]` in order, mark them visited, and for each `e`: if
   `len(results) < ef` or `e < worst(results)`, push `e` on both heaps and, if `results` now holds
   more than `ef`, drop its worst. `worst` is re-read after every push.
4. **Tie-breaking**: every comparison is on the pair `(distance, id)`, lexicographically. Of two
   nodes at the same distance, the lower id is nearer.

### `cells.json`: IVF cells and a tiny product quantiser on the same points

| Field          | Meaning                                                                                                                                                                                                                                             |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `n_lists`, `k` | 12 cells; the searches return 3 neighbours                                                                                                                                                                                                          |
| `centroids`    | `[x, y]` per cell, rounded to four decimals before points were assigned                                                                                                                                                                             |
| `assignment`   | cell of each point                                                                                                                                                                                                                                  |
| `polygons`     | the Voronoi cell of each centroid clipped to the unit square, as a list of `[x, y]` corners                                                                                                                                                         |
| `queries`      | per preset query: `point`, `exact`, `probe_order` (all cells, nearest centroid first), and `results` for `nprobe` 1, 2, 3 with `result` and `n_dist` (12 centroid comparisons plus the points scanned)                                              |
| `pq`           | a quantiser with two pieces, x and y: `codebooks[0]` are the 8 x-values and `codebooks[1]` the 8 y-values, `codes[i]` are the two codes of point `i` (6 bits per point), `mean_error` is the mean distance between a point and its decoded position |

Three of the preset queries lose a true neighbour with `nprobe` 1 and 2 and recover it with 3.

### `benchmark.json`: recall against cost on real embeddings

Floats rounded to five significant digits. `n`, `dim`, `n_queries`, `k`, then:

| Field      | Meaning                                                                                                                                                                                         |
| ---------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `exact`    | `distance_computations` (10,000), `bytes_per_vector` (1,536), `recall` (1)                                                                                                                      |
| `ivf`      | `n_lists` and `curve`: one `{nprobe, recall, distance_computations}` per setting                                                                                                                |
| `hnsw`     | a list, one entry per `M` (8 and 16): `M`, `M0`, `ef_construction`, `nodes_per_layer`, `mean_links_layer0`, `build_distance_computations`, and `curve` of `{ef, recall, distance_computations}` |
| `pq`       | `n_centroids`, `rerank_depth` and `curve` of `{pieces, bytes_per_vector, compression, recall, recall_reranked}`                                                                                 |
| `scaling`  | `M`, `ef` and `points` of `{n, exact, hnsw, recall}`: the cost of a query while the index grew                                                                                                  |
| `examples` | five queries as text with their five true neighbours (`text`, cosine `similarity`) and whether IVF with `nprobe = 1` and HNSW (`M = 16`) with `ef = 10` found each                              |

`distance_computations` are means per query. Every number is deterministic; nothing here is a timing.

## Go deeper

- Yu. A. Malkov and D. A. Yashunin, "Efficient and robust approximate nearest neighbor search
  using Hierarchical Navigable Small World graphs", IEEE Transactions on Pattern Analysis and
  Machine Intelligence, 2018 (arXiv:1603.09320). The algorithms `hnsw.py` implements.
- Hervé Jégou, Matthijs Douze and Cordelia Schmid, "Product Quantization for Nearest Neighbor
  Search", IEEE Transactions on Pattern Analysis and Machine Intelligence, 2011. Product
  quantisation, the asymmetric distance, and its combination with an inverted file.
- Matthijs Douze, Alexandr Guzhva, Chengqi Deng, Jeff Johnson, Gergely Szilvay, Pierre-Emmanuel
  Mazaré, Maria Lomeli, Lucas Hosseini and Hervé Jégou, "The Faiss library", 2024
  (arXiv:2401.08281). How a production library organises these indexes and their trade-offs.
