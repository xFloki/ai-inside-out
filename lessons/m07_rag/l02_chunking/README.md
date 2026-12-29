# Chunking

> Module 7, Retrieval-augmented generation · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/chunking/)

A retriever returns chunks, not documents, so where you cut decides what can be found. This lesson
writes four chunkers from scratch and measures each one, at nine sizes and four overlaps, by what
retrieval finds on the Skerra Station handbook (24 pages, 46 answerable questions).

## What is here

| File                | What it does                                                                                                                                                           |
| ------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `chunkers.py`       | The four chunkers: `fixed_size`, `by_sentence`, `recursive`, `by_structure`. Every chunk keeps its character offsets, so `text[chunk.start:chunk.end] == chunk.text`.  |
| `evaluate.py`       | Recall@k and MRR from scratch, the sweep over strategy, size and overlap, and the truncation experiment.                                                               |
| `with_libraries.py` | Token-aware chunking with the embedding model's own tokenizer (`tokenizers`), which library splitters can use too if you pass it to them.                              |
| `embedder.py`       | all-MiniLM-L6-v2 with a per-text cache, and a model-free `toy_embed` for the tests.                                                                                    |
| `corpus.py`         | Loads the handbook and its questions from the file lesson 1 exported.                                                                                                  |
| `export.py`         | Writes the data the page shows to `web/public/data/m07_rag/l02_chunking/`.                                                                                             |
| `test_chunking.py`  | Offsets reproduce the text, sizes and overlaps are respected, structure chunks never cross a heading, hand-computed metrics, reproducible export. Offline, under 15 s. |

## Run it

```bash
uv run python -m lessons.m07_rag.l02_chunking.chunkers        # the four chunkers on one paragraph, no model needed
uv run python -m lessons.m07_rag.l02_chunking.evaluate        # compare nine configurations (downloads MiniLM, 90 MB)
uv run python -m lessons.m07_rag.l02_chunking.with_libraries  # count tokens, chunk by tokens
uv run python -m lessons.m07_rag.l02_chunking.with_libraries --evaluate  # score chunks of 32, 64, 128 tokens
uv run python -m lessons.m07_rag.l02_chunking.export          # regenerate the page's data
uv run pytest lessons/m07_rag/l02_chunking                    # tests
```

The first `export` scores about 23,500 chunks (about 7,000 distinct texts to embed) and takes about 6 minutes on 4 CPU cores. The vectors
are cached under `.cache/`, so the next run takes about 20 seconds.

Expected output of `evaluate` (`cut` is the share of questions whose evidence is in no chunk,
`words@3` is how many words the top 3 chunks hand to the language model):

```text
24 documents, 46 answerable questions

strategy   size overlap chunks   cut   R@1   R@3   MRR words@3
fixed        20       0    307  0.59  0.24  0.33  0.28      58
fixed        20      10    579  0.28  0.28  0.50  0.41      60
fixed        60       0    111  0.20  0.59  0.65  0.64     164
fixed        60      15    136  0.00  0.59  0.83  0.72     170
sentence     60       0    121  0.02  0.65  0.78  0.73     154
recursive    60       0    168  0.00  0.72  0.87  0.80     124
structure    60       0    137  0.00  0.72  0.87  0.80     142
structure   120       0    114  0.00  0.72  0.85  0.80     171
fixed       320       0     24  0.00  0.57  0.85  0.72     740
```

Expected output of `with_libraries` (first lines):

```text
corpus: 5930 words, 7196 tokens, 1.21 tokens per word
the model reads 256 tokens, about 209 words

"Power system": 291 words, 354 tokens
embedded whole, the model reads 1159 of its 1619 characters and stops after:
  …'e inverter room and reduce the load. E-311 means the battery'
```

Expected output of `with_libraries --evaluate`, the solution of the exercise on the page (token
windows are as blind as word windows):

```text
tokens chunks words   cut   R@1   R@3   MRR
    32    235    25  0.33  0.39  0.52  0.47
    64    123    48  0.20  0.46  0.61  0.56
   128     71    84  0.09  0.52  0.74  0.65
```

## How it works

Every chunker answers one question: which units may a chunk not cut through?

- `fixed_size` has none. It takes windows of `size` words, each starting `size - overlap` words
  after the previous one.
- `by_sentence` splits the text into sentences and packs whole sentences until the next one would
  not fit. Overlap repeats whole sentences, as many as fit in the overlap budget.
- `recursive` splits at headings. Only the pieces that are still too big are split again at
  paragraphs, then at sentences, then at words, and neighboring small pieces are packed together.
- `by_structure` chunks every Markdown section on its own and gives each chunk the path of its
  headings (`Power system > Fault codes`). The path is embedded with the chunk.

To score a chunking, each question carries an evidence quote. A chunk is relevant when it contains
the whole quote, and $\text{rank}_q$ is the position of the first relevant chunk when all chunks
are sorted by cosine similarity to the question:

$$
\text{recall@}k = \frac{1}{|Q|}\sum_{q \in Q} [\text{rank}_q \le k]
\qquad
\text{MRR} = \frac{1}{|Q|}\sum_{q \in Q} \frac{1}{\text{rank}_q}
$$

If no chunk contains the quote, chunking has cut the evidence in two and the question counts as a
miss in both metrics.

## What the numbers say

Measured with all-MiniLM-L6-v2. There are 46 questions, so one question is 2.2 points: treat
differences under about 10 points as noise.

- **Tiny blind windows destroy evidence.** Fixed windows of 20 words cut the evidence of 59% of the
  questions (MRR 0.28). At 60 words it is still 20%.
- **Overlap repairs cuts, at a price.** Fixed 60 words with 25% overlap cuts nothing and lifts
  recall@3 from 0.65 to 0.83, with an index 1.28 times larger. At 20 words even 50% overlap (an
  index 1.94 times larger) leaves 28% of the evidence cut.
- **Respecting sentences is nearly free.** Sentence packing at 60 words loses one question, whose
  evidence spans two sentences.
- **Structure works without overlap.** Recursive and structure-aware chunks of 60 words reach
  recall@1 0.72 and recall@3 0.87 with 124 and 142 words of context (heading paths are counted).
  Sentence packing with 50% overlap matches them, with an index 1.5 times larger. The best cell of the grid by MRR
  is structure-aware, 40 words, 50% overlap: recall@1 0.80, MRR 0.86, and only 105 words of context.
- **Whole pages find less and cost more.** One chunk per page: recall@1 0.57, and the top 3 hand
  740 words to the language model. About half of the gap to structure-aware chunks is the next
  point: with a limit of 512 tokens, whole pages reach recall@1 0.65 and recall@3 0.89.
- **The model stops reading at 256 tokens.** 23 of the 24 pages are longer. For the 7 questions
  whose evidence lies beyond that point, recall@1 is 2 of 7 with the default limit and 4 of 7 when
  the limit is raised to 512; recall@3 goes from 4 of 7 to 6 of 7.
- **Recursive splitting leaves orphan headings.** At 60 words, 31 of its 168 chunks are a lone
  heading such as `## History`, because the paragraph after it was too big to be packed with it.

## Exported files

All in `web/public/data/m07_rag/l02_chunking/`, format `aio-data/1`. Grids are indexed
`[size index][overlap index]` over `sizes` (words) and `overlaps` (fraction of the size).

| File              | Content                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `sweep.json`      | `strategies` (`id`, `label`), `sizes`, `overlaps`, `n_documents`, `corpus_words`, `questions` (`id`, `kind`, `question`, `doc`). `metrics[strategy][metric]` is a grid for each of `recall_at_1`, `recall_at_3`, `recall_at_5`, `mrr`, `cut`, `n_chunks`, `mean_words`, `context_words_at_3`, `redundancy` (index words per corpus word), `over_limit` (share of chunks longer than the model reads). `ranks[strategy]` is a grid of 46 ranks, one per question, where 0 means the evidence was cut. |
| `document.json`   | `pages`: the two showcase pages (`id`, `title`, `text`). `chunks[strategy]` is a grid of flat offset lists `[start0, end0, start1, end1, …]`. `contexts` is a grid of heading paths, one per structure-aware chunk. `questions` of that page: `evidence` `[start, end]`, a `rank` grid per strategy (0 = cut) and a `top1` grid per strategy holding `[document index, start, end]` of the best hit. `titles` maps a document index to its title.                                                    |
| `truncation.json` | `max_tokens` (256), `tokens_per_word`, `words_at_limit`, `limits` (64, 128, 256, 512). `results`: per limit `recall_at_1`, `recall_at_3`, `mrr`, overall and for the questions whose evidence was `seen` or `unseen` by the model (each with `n`). `pages`: `words` and `tokens` of every page. `questions`: `evidence_token` (where the evidence ends in its page) and `ranks`, one per limit.                                                                                                      |

## Go deeper

- Brandon Smith and Anton Troynikov, "Evaluating Chunking Strategies for Retrieval", Chroma
  technical report, 2024. Compares splitters by token-level recall and precision.
- Tong Chen, Hongwei Wang, Sihao Chen, Wenhao Yu, Kaixin Ma, Xinran Zhao, Hongming Zhang and Dong
  Yu, "Dense X Retrieval: What Retrieval Granularity Should We Use?", EMNLP 2024 (arXiv 2312.06648).
- Nils Reimers and Iryna Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese
  BERT-Networks", EMNLP 2019. The family of models that all-MiniLM-L6-v2 belongs to.
- Library splitters, as of December 2026: `RecursiveCharacterTextSplitter` and
  `MarkdownHeaderTextSplitter` in `langchain-text-splitters`; `SentenceSplitter`,
  `TokenTextSplitter` and `MarkdownNodeParser` in LlamaIndex.
