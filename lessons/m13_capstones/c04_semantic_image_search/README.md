# Semantic image search

> Module 13, Capstones · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/capstones/semantic-image-search/)

Search a folder of photos with a sentence. CLIP turns photos and sentences into vectors of the same
space; everything after that is a dot product and a sort. No labels and no training.

## What is here

| File                              | What it does                                                               |
| --------------------------------- | -------------------------------------------------------------------------- |
| `encoder.py`                      | CLIP as two functions: photos to vectors, sentences to vectors             |
| `search.py`                       | The index, the search, the correction for hubs, and a command line         |
| `contrastive.py`                  | The matching game CLIP learned from, as a loss in NumPy                    |
| `evaluate.py`                     | 40 searches with known answers, over five ways to search                   |
| `make_photos.py`                  | Where the 60 example photos come from (you do not need to run it)          |
| `export.py`                       | Writes the vectors and results the page loads                              |
| `test_semantic_image_search.py`   | Offline tests on the exported vectors, with no model                       |

## Run it

From the repository root. The first command downloads the model (about 600 MB); it runs on a CPU.

```bash
uv run python -m lessons.m13_capstones.c04_semantic_image_search.search "trees in fog"
uv run python -m lessons.m13_capstones.c04_semantic_image_search.search "my dog" --folder ~/Pictures
uv run python -m lessons.m13_capstones.c04_semantic_image_search.evaluate
uv run pytest lessons/m13_capstones/c04_semantic_image_search
```

Your photos stay on your computer. `evaluate` prints:

```text
40 searches over 60 photos
right photo                              first   in top 3
words in the file name                       5          6
CLIP                                        33         37
CLIP, with “a photo of”                     32         36
CLIP, minus each photo's usual score        36         40
both changes                                38         40
```

The answers were corrected once after scoring: `reading_room` has chandeliers too.

## How it works

- **Index.** Every photo becomes one row of 512 numbers, one unit long. The rows are saved, so a
  folder is embedded once.
- **Search.** The sentence becomes one more unit vector, and `vectors @ query` gives the cosine
  similarity with every photo.
- **Correction.** Some photos (hubs) score high for every sentence. Their average score for eight
  empty sentences is subtracted.
- **Training, for reference.** In a batch of N pairs, each photo must pick its own caption out of N
  and each caption its photo: a cross-entropy over the rows and one over the columns.

It ignores negation ("a forest without snow" finds snow), and it always returns something, even when
nothing in the folder fits.

## Go deeper

- Alec Radford et al., _Learning Transferable Visual Models From Natural Language Supervision_
  (2021), [arXiv:2103.00020](https://arxiv.org/abs/2103.00020).
- Victor Weixin Liang et al., _Mind the Gap_ (2022),
  [arXiv:2203.02053](https://arxiv.org/abs/2203.02053).
- Michael Tschannen et al., _SigLIP 2_ (2025),
  [arXiv:2502.14786](https://arxiv.org/abs/2502.14786).

The photos are views cut from 360-degree photographs by [Poly Haven](https://polyhaven.com/license),
published under CC0.
