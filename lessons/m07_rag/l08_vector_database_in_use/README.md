# A vector database in use

> Module 7, Retrieval-augmented generation · lesson 8 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/vector-database-in-use/)

What changes when documents have owners and dates and the index changes every day: filters, updates and deletions.

## What is here

| File | What it does |
|---|---|
| `filtered.py` | Three searches with a condition: after the graph search, during it, or measuring every match |
| `store.py` | A small store with three ways to follow an edited page, tried on the handbook of lesson 1 |
| `benchmark.py` | What conditions and deleted rows cost, on 10,000 real sentence embeddings |
| `with_postgres.py` | The same question in SQL, on PostgreSQL with pgvector |
| `postgres_results.json` | What that script measured |
| `hnsw.py`, `embedder.py` | The index of lesson 4 in short form, and Shakespeare's lines with their speaker |
| `export.py` | Writes the data the page shows to `web/public/data/m07_rag/l08_vector_database_in_use/` |
| `test_vector_database_in_use.py` | Tests: the searches against exact answers, every kind of edit, the numbers on the page |

## Run it

```bash
uv run python -m lessons.m07_rag.l08_vector_database_in_use.store       # edit a page and sync, seconds
uv run python -m lessons.m07_rag.l08_vector_database_in_use.benchmark   # about 4 minutes
uv run python -m lessons.m07_rag.l08_vector_database_in_use.export      # regenerate the page's data
uv run pytest lessons/m07_rag/l08_vector_database_in_use                # tests, offline
```

The first run downloads the embedding model `all-MiniLM-L6-v2` (Apache-2.0, about 90 MB), and the
benchmark also Tiny Shakespeare (1.1 MB). Both are cached.

Expected output of `store`:

```text
Edit one page of the handbook, then sync. Rows of that page in the store:

chunks by  edit    sync       embedded  right  old  twice
paragraph  number  add               5      5    1      4
paragraph  number  position          1      5    0      0
paragraph  number  content           1      5    0      0
paragraph  insert  add               6      6    0      5
paragraph  insert  position          6      6    0      0
paragraph  insert  content           1      6    0      0
paragraph  cut     add               4      4    1      4
paragraph  cut     position          0      4    1      0
paragraph  cut     content           0      4    0      0
paragraph  delete  add               0      0    5      0
paragraph  delete  position          0      0    5      0
paragraph  delete  content           0      0    0      0
words      number  add               5      5    1      4
words      number  position          1      5    0      0
words      number  content           1      5    0      0
words      insert  add               5      5    5      0
words      insert  position          5      5    0      0
words      insert  content           5      5    0      0
words      cut     add               4      4    2      3
words      cut     position          1      4    1      0
words      cut     content           1      4    0      0
words      delete  add               0      0    5      0
words      delete  position          0      0    5      0
words      delete  content           0      0    0      0
```

*Right* rows carry a text of the new version, *old* ones a text that the page no longer has, and
*twice* counts second copies.

Expected output of `benchmark`:

```text
10,000 rows, 200 queries, recall@10, ef = 50

A condition that fewer and fewer rows match:
 matching     after  rows  distances    inside  rows  distances      scan  rows  distances
   10,000     0.957  10.0        946     0.957  10.0        946     1.000  10.0     10,000
    5,250     0.932  10.0        946     0.980  10.0      1,578     1.000  10.0      5,250
    2,625     0.875   9.6        946     0.993  10.0      2,613     1.000  10.0      2,625
    1,050     0.482   4.9        946     0.999  10.0      4,894     1.000  10.0      1,050
      525     0.214   2.1        946     1.000  10.0      7,097     1.000  10.0        525
      262     0.108   1.1        946     1.000  10.0      8,928     1.000  10.0        262
      105     0.049   0.5        946     1.000  10.0      9,960     1.000  10.0        105
       52     0.025   0.3        946     1.000  10.0     10,047     1.000  10.0         52

Measuring every match is cheaper than walking the graph when the share of matches is at most:
    2,500 rows: 40%
    5,000 rows: 30%
   10,000 rows: 20%

A growing part of the rows deleted:
  deleted    marked  rows  distances       cut  rows  distances   rebuilt  rows  distances
      0.0     0.957  10.0        946     0.957  10.0        946     0.957  10.0        946
     0.25     0.973  10.0      1,176     0.936  10.0        726     0.967  10.0        914
      0.5     0.981  10.0      1,617     0.879  10.0        506     0.964  10.0        878
     0.75     0.994  10.0      2,714     0.699  10.0        276     0.983  10.0        767
      0.9     0.998  10.0      4,782     0.390   9.7        122     0.993  10.0        573

Rebuilding without the deleted half took 10,144,010 distances.
```

`with_postgres.py` needs a PostgreSQL server with pgvector and the `psycopg` driver. Its docstring
has the commands. The committed results come from pgvector 1.0.0 inside PGlite, PostgreSQL compiled
to WebAssembly, so they count rows and pages and no times.

## How it works

An HNSW graph answers "which vectors are nearest" and knows nothing else about a row. `filtered.py`
adds a condition in three places. *After*: take the `ef` nearest and drop those that do not match,
which leaves about `ef · share` rows. *Inside*: walk through every node, but only matching ones
count toward `ef`, so the walk gets longer as matches get rarer. *Scan*: measure every matching
row, with no graph, for exactly as many distances as there are matches.

`store.py` names the rows of a page by a running number, by their place, or by a hash of their
text. With the hash, a sync is a comparison of two sets: embed the names that are new, delete the
names that are gone.

A deleted row is one more condition. `benchmark.py` compares marking it (the *inside* search over
what is left), cutting it out of the graph without repair, and building the graph again.

## Exported data

All files are `aio-data/1` (`{"meta": …, "data": …}`).

- `map.json`: 300 points, their graph, `rank` (a row matches when its rank is below the size), and
  `checks`, the results of the three searches that the browser's port is tested against.
- `sync.json`: the question and one entry per chunker, edit and way of naming: rows with their
  `state` (`kept`, `new`, `stale`, `copy`), texts embedded, and the first three results.
- `costs.json`: `filters`, `deletions` (with `build`, the distances of one rebuild), `crossings`
  and `postgres`.

## Go deeper

- The pgvector authors, "pgvector", documentation of version 1.0.0, 2026 (pgxn.org/dist/vector).
- Qdrant, "Filtering in Vector Search" (qdrant.tech/articles/vector-search-filtering).
- Liana Patel, Peter Kraft, Carlos Guestrin and Matei Zaharia, "ACORN: Performant and
  Predicate-Agnostic Search Over Vector Embeddings and Structured Data", 2024 (arXiv:2403.04871).
- Aditi Singh, Suhas Jayaram Subramanya, Ravishankar Krishnaswamy and Harsha Vardhan Simhadri,
  "FreshDiskANN: A Fast and Accurate Graph-Based ANN Index for Streaming Similarity Search", 2021
  (arXiv:2105.09613).
