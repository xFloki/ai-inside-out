# Sentence embeddings

> Module 3, Text to numbers · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/text-to-numbers/sentence-embeddings/)

One vector per sentence, so that sentences with the same meaning land close together even when
they share no words. This lesson builds the pooling and the search by hand on top of a real model,
`all-MiniLM-L6-v2`, and compares semantic search with keyword search.

## What is here

| File            | What it does                                                                                       |
| --------------- | -------------------------------------------------------------------------------------------------- |
| `embed.py`      | Mean pooling, normalization and `search` in NumPy, a keyword baseline, and the library one-liner   |
| `corpus.txt`    | 144 short sentences in 12 topics, written for this lesson                                          |
| `export.py`     | Writes the data the page shows to `web/public/data/m03_text_to_numbers/l03_sentence_embeddings/`   |
| `test_embed.py` | Pooling and cosine values by hand, then the exported vectors: rankings, failure cases, the matrix  |

## Run it

```bash
uv run python -m lessons.m03_text_to_numbers.l03_sentence_embeddings.embed    # demo
uv run python -m lessons.m03_text_to_numbers.l03_sentence_embeddings.export   # regenerate the page's data
uv run pytest lessons/m03_text_to_numbers/l03_sentence_embeddings             # tests
```

The demo and the export download `sentence-transformers/all-MiniLM-L6-v2` from Hugging Face the
first time (Apache-2.0, 91 MB), then run in a few seconds on a CPU: embedding the 144 sentences
takes 0.3 seconds on 4 cores. The tests need no download.

Expected output of the demo:

```text
144 sentences -> array of shape (144, 384)
largest difference from sentence-transformers: 1.9e-07

query: How do I get my money back?
  0.43  Refunds are issued within five business days.
  0.37  Damaged items can be returned within thirty days.
  0.25  We accept credit cards, bank transfers and PayPal.
  by shared words: Inflation reduces what the same amount of money can buy.

query: feline nap time
  0.55  Cats sleep for up to sixteen hours a day.
  0.26  Owls hunt at night and fly almost silently.
  0.26  Dogs can smell thousands of times better than humans.
  by shared words: A basketball team has five players on the court at a time.
```

## How it works

The model is a 6-layer transformer with 22.7 million parameters. It turns each of a sentence's
tokens into a vector of 384 numbers that already depends on the whole sentence. Two steps of
arithmetic turn those into one vector:

1. **Mean pooling.** Average the token vectors, leaving out the padding tokens that were added
   to make the sentences of a batch equally long.
2. **Normalization.** Divide by the vector's length, so every sentence vector has length 1.

With unit vectors, the cosine similarity of two sentences is a dot product:

$$
\cos(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\lVert\mathbf{a}\rVert \, \lVert\mathbf{b}\rVert} = \mathbf{a} \cdot \mathbf{b} \quad \text{when both have length 1}
$$

Semantic search is then one line: multiply the matrix of corpus vectors by the query vector and
sort. `embed()` matches `SentenceTransformer.encode` to within 2e-7, and the export refuses to
write data if it does not.

What the exported results show, all on real vectors:

- "How do I get my money back?" finds "Refunds are issued within five business days." (0.43)
  although they share no content word. Keyword search returns a sentence about inflation.
- "The cat sleeps on the sofa." and "A kitten is napping on the couch." score 0.74.
- "The dog bit the man." and "The man bit the dog." score 0.98: word order barely registers.
- "Which planet is not hot?" returns the sentence about the hottest planet: negation is weak.
- A Spanish query scores below 0.15 against everything: this model was trained on English only.

## Go deeper

- Reimers and Gurevych, _Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks_ (2019),
  [arXiv:1908.10084](https://arxiv.org/abs/1908.10084). The paper that made sentence vectors from
  transformers practical.
- Wang et al., _MiniLM: Deep Self-Attention Distillation for Task-Agnostic Compression of
  Pre-Trained Transformers_ (2020), [arXiv:2002.10957](https://arxiv.org/abs/2002.10957). Where
  the small model comes from.
- The [model card of all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2):
  training pairs, batch size and the 256-token limit.
- The [Sentence Transformers documentation](https://sbert.net): the library used in the
  "with real libraries" part.
