# Word embeddings

> Module 3, Text to numbers · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/text-to-numbers/word-embeddings/)

A token id is an arbitrary number. An embedding gives each word a vector so that distance means
similarity and direction means relationship. This lesson trains word2vec from scratch in NumPy,
then explores real GloVe vectors.

![71 word vectors during training: a random cloud collapses to a point, then spreads out again with the numbers gathered in one corner, while the loss falls from 4.16 to 2.43](../../../web/public/media/m03_text_to_numbers/l02_word_embeddings/word2vec-training.gif)

## What is here

| File               | What it does                                                                                     |
| ------------------ | ------------------------------------------------------------------------------------------------ |
| `word2vec.py`      | Skip-gram with negative sampling from scratch: pairs, noise words, gradients, `nearest`, `analogy` |
| `train.py`         | Trains it on WikiText-2 (1.6 million words) and saves a checkpoint with snapshots                |
| `glove.py`         | Loads real GloVe vectors (6 billion words of training text) and queries them                     |
| `export.py`        | Writes the data the page shows to `web/public/data/m03_text_to_numbers/l02_word_embeddings/`     |
| `test_word2vec.py` | Hand-computed pairs and losses, gradients checked against PyTorch autograd, the exported data    |

## Run it

```bash
uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.word2vec   # demo, 3 seconds, no download
uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.train      # real training run
uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.glove      # real vectors
uv run python -m lessons.m03_text_to_numbers.l02_word_embeddings.export     # regenerate the page's data
uv run pytest lessons/m03_text_to_numbers/l02_word_embeddings               # tests
```

`train.py` downloads WikiText-2 (10 MB; Merity et al., 2016; Wikipedia text under CC BY-SA) and
trains for about 3 minutes on 4 CPU cores, no GPU. `glove.py` and `export.py` download GloVe 6B
300d from Hugging Face (`NeuML/glove-6B`, 480 MB, Public Domain Dedication and License). The demo
and the tests need no download.

Expected output of the demo, on a made-up corpus where pet words and vehicle words never mix:

```text
step    0  loss 2.136
step  200  loss 2.046
step  400  loss 2.038
step  600  loss 2.016
step  800  loss 2.017
step 1000  loss 2.017
cat -> vet (0.99), purrs (0.99), fur (0.99), barks (0.98)
car -> tire (0.98), drives (0.98), engine (0.98), fuel (0.97)
```

And of `glove.py`:

```text
nearest to king: [('queen', 0.63), ('prince', 0.62), ('monarch', 0.59), ('kingdom', 0.58), ('throne', 0.56)]
king - man + woman: [('queen', 0.67), ('princess', 0.54), ('throne', 0.54)]
paris - france + japan: ['tokyo', 'japanese', 'osaka']
bigger - big + small: ['larger', 'smaller', 'tiny']
walked - walk + go: ['went', 'gone', 'out']
```

## How it works

Slide a window over the text. Every word, with each neighbor inside the window, is a real
(center, context) pair. For each real pair, draw 5 words at random: those are made-up pairs. The
model has two tables of vectors, `W_in` and `W_out`, and scores a pair with a dot product. It is
trained to give real pairs a high probability and made-up pairs a low one:

$$
\mathcal{L} = -\log \sigma(\mathbf{v}_c \cdot \mathbf{u}_o) - \sum_{k=1}^{K} \log \sigma(-\mathbf{v}_c \cdot \mathbf{u}_k)
$$

Here $\mathbf{v}_c$ is the center word's row of `W_in`, $\mathbf{u}_o$ the real neighbor's row
of `W_out`, and $\mathbf{u}_k$ the rows of the $K$ made-up words. The gradient is short enough
to write by hand: the error of each pair, `p - label`, times the other vector. `SkipGram.loss_and_gradients`
does exactly that, and a test checks it against PyTorch autograd.

Nothing in the loss mentions meaning. Words that appear in the same contexts get pushed toward
the same context vectors, so they end up close to each other. After 23,679 steps on 1.6 million
words, the nearest neighbors of `two` are `three`, `eight`, `four`; of `france`: `italy`,
`germany`, `spain`.

Scale matters. On 336 analogy questions ("france is to paris as japan is to ?"), our model
answers 20 correctly. GloVe, trained on 6 billion words, answers 290. The page shows both.

The export stores 10,000 GloVe vectors as 8-bit integers (3 MB instead of 12 MB). That changes
cosine similarities by less than 0.01, which lesson 4 of this module explains.

## Go deeper

- Mikolov et al., _Distributed Representations of Words and Phrases and their Compositionality_
  (2013), [arXiv:1310.4546](https://arxiv.org/abs/1310.4546). Skip-gram with negative sampling, subsampling, and the analogy test.
- Pennington, Socher and Manning, _GloVe: Global Vectors for Word Representation_ (2014),
  [ACL Anthology D14-1162](https://aclanthology.org/D14-1162/). The vectors used on the page.
- Bolukbasi et al., _Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word
  Embeddings_ (2016), [arXiv:1607.06520](https://arxiv.org/abs/1607.06520). What else the vectors learn from text.
- Levy and Goldberg, _Dependency-Based Word Embeddings_ (2014),
  [ACL Anthology P14-2050](https://aclanthology.org/P14-2050/). How the choice of context changes
  what "similar" means.
