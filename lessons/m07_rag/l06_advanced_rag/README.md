# Advanced RAG

A basic RAG pipeline searches once, with the question as typed, over chunks as they were cut.
This lesson implements three patterns that each change one of those things, and measures all of
them on the same 58 questions about the Skerra Station handbook:

- **HyDE** changes the query: a language model writes a made-up answer, and the search uses that
  instead of the question.
- **Contextual retrieval** changes the index: the model writes one sentence that situates each
  chunk in its page, and the sentence is embedded together with the chunk.
- **Multi-hop retrieval** changes the loop: the model reads the first results, writes a second
  search query, and the two result lists are merged.

The language model is Qwen3-1.7B, a small open model. Its replies were recorded once into
`recordings/qwen3_1.7b.json`, so the demo, the export and the tests replay them and give the same
numbers on every machine, without loading the model.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/rag/advanced-rag/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m07_rag.l06_advanced_rag.advanced_rag    # print the comparison
uv run python -m lessons.m07_rag.l06_advanced_rag.why             # why two patterns won what they won
uv run python -m lessons.m07_rag.l06_advanced_rag.export          # regenerate the page's data
uv run python -m lessons.m07_rag.l06_advanced_rag.with_libraries  # HyDE with sentence-transformers
uv run pytest lessons/m07_rag/l06_advanced_rag                    # the tests
```

The first four commands embed text with `sentence-transformers/all-MiniLM-L6-v2` (about 90 MB,
downloaded on first use). They take a few seconds on a laptop CPU. The tests download nothing.

To record the model's replies again, or to try another model (about 15 minutes on 4 CPU cores
with Qwen3-1.7B):

```bash
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m07_rag.l06_advanced_rag.record
```

## Expected output

The comparison prints exactly this (a test compares these rows with the exported data):

```text
209 chunks, 58 answerable questions
questions with all their evidence in the top 5 chunks:

pattern         keyword (12) paraphrase (22)      plain (12)   multihop (12)        all (58)
baseline                100%             77%            100%             42%             79%
hyde                     83%             73%            100%             33%             72%
contextual              100%             82%            100%             58%             84%
multi_hop                92%             73%            100%             67%             81%
```

## Files

| File                      | What it is                                                                         |
| ------------------------- | ---------------------------------------------------------------------------------- |
| `advanced_rag.py`         | The index, the three patterns and the comparison. Start here.                      |
| `why.py`                  | Changes one thing at a time to see what moved a chunk: its context, or its rivals'. |
| `corpus.py`               | Loads the handbook and the questions, cuts chunks, checks which evidence was found. |
| `multihop_questions.json` | 12 questions whose answer needs two chunks from two different pages.               |
| `embedder.py`             | The real embedder (MiniLM) and a bag-of-words one for the tests.                   |
| `recorded.py`             | `RecordedLLM`: replays recorded replies, or asks a live model and records.         |
| `recordings/`             | The 329 recorded replies of Qwen3-1.7B.                                            |
| `record.py`               | Runs every prompt of the lesson through a live model once.                         |
| `with_libraries.py`       | HyDE with sentence-transformers.                                                   |
| `export.py`               | Writes `patterns.json`, the data the interactive page shows.                       |
| `test_advanced_rag.py`    | Chunking, each pattern on a six-sentence corpus, and the exported data.            |

The handbook and its 48 one-hop questions belong to the first lesson of this module
(`lessons/m07_rag/l01_rag_from_scratch/corpus/`). This lesson reads the copy that lesson exports.

## How it works

`Index` holds the chunks and one unit-length vector per chunk. A search embeds the query and
takes the 5 chunks with the highest dot product, which for unit vectors is the cosine similarity:
`scores = vectors @ query`.

`hyde` makes one model call before that search and embeds the reply. `contextual_texts` makes one
model call per chunk when the index is built: the prompt holds the whole page and the chunk, and
the reply is prepended to the chunk before it is embedded. Nothing changes at query time.
`multi_hop` searches with the question, shows the top 3 chunks to the model, and searches again
with the query the model writes. It returns those 3 chunks plus the best 2 new ones, so every
pattern is compared with the same budget of 5 chunks.

A question counts as found when the 5 chunks hold the evidence for every hop of its answer.
`compare` reports the share of found questions for each pattern and kind of question.

## What to notice

- **HyDE makes search worse here.** It finds 42 of 58 questions and the basic search finds 46. A
  small model that has never seen the handbook invents plausible text. For "What is Barnacle?" it
  writes about the sea animal, and at Skerra Barnacle is a backup machine. It wins 2 questions and
  loses 6.
- **The cheapest pattern at query time wins.** Contextual retrieval finds 49 of 58, with all 209
  model calls made once, at index time. The context sentences are plain (107 of them start with
  "The chunk discusses").
- **A win is not a proof of the reason.** `why.py` gives a context to one chunk only, or to all the
  others. Of the four wins, only the boat trip owes its place to its own context; the other three
  chunks climb because some rivals moved away from the question. And HyDE finds the wind speed
  thanks to an invented detail: its made-up claim alone leaves the chunk in tenth place.
- **Multi-hop retrieval pays for its wins.** It takes the multi-hop questions from 5 to 8 of 12,
  and loses 3 questions the basic search had right (2 one-hop, 1 multi-hop), because 2 of the 5
  places go to the second search. The model
  never answered `DONE`, so every question ran two searches.
- **These numbers are for this handbook and this model.** The method transfers: measure the basic
  pipeline first, then each change, per kind of question.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/rag/advanced-rag/) lets you pick
any of the 58 questions, switch patterns and read what each one searched with and found.

- Luyu Gao, Xueguang Ma, Jimmy Lin and Jamie Callan, _Precise Zero-Shot Dense Retrieval without
  Relevance Labels_ (2022), [arXiv:2212.10496](https://arxiv.org/abs/2212.10496). HyDE.
- Anthropic, _Introducing Contextual Retrieval_ (September 2024),
  <https://www.anthropic.com/news/contextual-retrieval>.
