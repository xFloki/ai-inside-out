# Embeddings in practice

> Module 3, Text to numbers · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/text-to-numbers/embeddings-in-practice/)

How many dimensions, how many bits per number, and which model? This lesson measures the answer
on a real retrieval task instead of guessing, and ends with one look at embeddings that put text
and images in the same space.

## What is here

| File               | What it does                                                                                        |
| ------------------ | --------------------------------------------------------------------------------------------------- |
| `compress.py`      | Truncation, int8 and binary quantization, Hamming search and rescoring, in NumPy                    |
| `benchmark.py`     | Embeds SQuAD paragraphs and questions with three models and measures recall for every setting       |
| `multimodal.py`    | CLIP on 16 drawn shapes: captions and images in one space                                            |
| `export.py`        | Writes the data the page shows to `web/public/data/m03_text_to_numbers/l04_embeddings_in_practice/` |
| `test_compress.py` | Quantization values by hand, search agreement, `recall_at`, and the exported benchmark              |

## Run it

```bash
uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.compress     # demo, no download
uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.benchmark    # the real measurement
uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.multimodal   # CLIP on shapes
uv run python -m lessons.m03_text_to_numbers.l04_embeddings_in_practice.export       # regenerate the page's data
uv run pytest lessons/m03_text_to_numbers/l04_embeddings_in_practice                 # tests
```

Downloads, all cached after the first run:

- SQuAD v1.1 development set (Rajpurkar et al., 2016; 4.9 MB; CC BY-SA 4.0).
- `sentence-transformers/all-MiniLM-L6-v2` (91 MB), `mixedbread-ai/mxbai-embed-xsmall-v1` (91 MB)
  and `Snowflake/snowflake-arctic-embed-m-v1.5` (436 MB), all Apache-2.0.
- `openai/clip-vit-base-patch32` (605 MB, MIT).

The first benchmark run embeds 2,067 paragraphs and 2,000 questions with each model: about 6
minutes on 4 CPU cores, no GPU. The vectors are cached under `.cache/`, so later runs and the
export take about a minute. The `compress` demo and the tests need no download.

Expected output of `compress`, on random vectors:

```text
one vector, first 6 numbers
  float32: [ 0.069 -0.002  0.037  0.052  0.104 -0.012]
  int8:    [ 26 -19  23   9  33   8]
  binary:  [1 0 1 1 1 0] -> first byte 184

nearest 3 rows to a noisy copy of row 7
  float32:           [  7 985  13]
  int8:              [  7 985  13]
  binary:            [ 7 13 69]
  binary + rescore:  [  7  13 192]
  first 16 dims:     [  7 514 386]

bytes per vector
  384 dims: float32 1536, int8 384, binary 48
  64 dims: float32 256, int8 64, binary 8
```

Of `benchmark` (recall = share of questions whose paragraph is found). The speeds change from run to run. The two small models are equally fast, whatever one run says:

```text
all-MiniLM-L6-v2  (23M parameters, 58 paragraphs/s)
   dims  precision        bytes  recall@1  recall@10
    384  float32           1536     0.640      0.916
    384  int8               384     0.641      0.916
    384  binary              48     0.544      0.883
    384  binary_rescored     48     0.596      0.898
     64  float32            256     0.459      0.792
     64  int8                64     0.459      0.792

mxbai-embed-xsmall-v1  (24M parameters, 72 paragraphs/s)
   dims  precision        bytes  recall@1  recall@10
    384  float32           1536     0.651      0.917
    384  int8               384     0.651      0.917
    384  binary              48     0.555      0.886
    384  binary_rescored     48     0.600      0.903
     64  float32            256     0.464      0.800
     64  int8                64     0.464      0.799

snowflake-arctic-embed-m-v1.5  (109M parameters, 12 paragraphs/s)
   dims  precision        bytes  recall@1  recall@10
    768  float32           3072     0.761      0.964
    768  int8               768     0.761      0.964
    768  binary              96     0.667      0.934
    768  binary_rescored     96     0.709      0.947
     64  float32            256     0.461      0.790
     64  int8                64     0.461      0.789
```

And of `multimodal`:

```text
a red circle         -> red circle (0.29), blue circle (0.28)
a blue star          -> blue star (0.36), yellow star (0.33)
the sun              -> yellow circle (0.30), green circle (0.26)
a tomato             -> green circle (0.26), yellow circle (0.25)
a slice of cheese    -> yellow circle (0.26), yellow star (0.26)
grass                -> green circle (0.26), green triangle (0.25)
```

## How it works

A float32 vector of $d$ numbers takes $4d$ bytes. `compress.py` has two ways to shrink it.

**Fewer dimensions.** `truncate` keeps the first numbers of each vector and rescales to length 1.
Models trained with Matryoshka representation learning are optimized so that the first numbers
carry the most information.

**Fewer bits.** `to_int8` maps each dimension's observed range onto 256 integer levels (1 byte per
number). `to_binary` keeps only the sign (1 bit per number); similarity becomes the Hamming
distance, the count of differing bits. `search_binary_rescored` takes 40 candidates by Hamming
distance and re-ranks them with the full-precision query.

$$
\text{bytes per vector} = d \times \frac{\text{bits per number}}{8}
$$

What the benchmark measures (recall@10 over 2,000 SQuAD questions, 2,067 paragraphs):

- **int8 is free here.** For all three models it changes recall@10 by less than 0.002 at 4 times
  less storage.
- **Binary costs about 3 points** at full size (0.916 to 0.883 for MiniLM) at 32 times less
  storage. Rescoring recovers about half of the loss.
- **Truncation is cheap down to the size the model was trained for.** `snowflake-arctic-embed-m-v1.5`
  was trained to be cut to 256 dimensions: 768 to 256 costs 0.004. Below that it drops fast: 0.906
  at 128, 0.790 at 64.
- **The model matters more than the dimensions.** Arctic at 256 dimensions in int8 (256 bytes)
  scores 0.960. MiniLM at 384 dimensions in float32 (1,536 bytes) scores 0.916.
- **Follow the model's instructions.** arctic-m expects a prefix before every query. Without it,
  recall@10 falls from 0.964 to 0.667.
- **Check claims on your own data.** `mxbai-embed-xsmall-v1` is described as Matryoshka-trained,
  and was built by training MiniLM further, yet on this task it truncates no better than `all-MiniLM-L6-v2`, which was not (0.800 against
  0.792 at 64 dimensions).

These numbers describe this task and these models. Measure on your own data before choosing.

`multimodal.py` runs CLIP, which has one encoder for images and one for text, trained so that an
image and its caption get nearby vectors. On 16 drawn shapes, "the sun" lands on the yellow circle
and "a Christmas tree" on the green triangle. For the 16 captions that name
a shape, it always gets the color right, but it confuses squares with triangles in 3.

## Go deeper

- Kusupati et al., _Matryoshka Representation Learning_ (2022),
  [arXiv:2205.13147](https://arxiv.org/abs/2205.13147). Training one embedding that works at many
  sizes.
- Hugging Face,
  [_Binary and Scalar Embedding Quantization for Significantly Faster & Cheaper Retrieval_](https://huggingface.co/blog/embedding-quantization)
  (2024). int8, binary and rescoring at the scale of millions of texts.
- Radford et al., _Learning Transferable Visual Models From Natural Language Supervision_ (2021),
  [arXiv:2103.00020](https://arxiv.org/abs/2103.00020). CLIP.
- Muennighoff et al., _MTEB: Massive Text Embedding Benchmark_ (2022),
  [arXiv:2210.07316](https://arxiv.org/abs/2210.07316). Comparing embedding models over many tasks.
- Rajpurkar et al., _SQuAD: 100,000+ Questions for Machine Comprehension of Text_ (2016). The
  dataset used as the retrieval task.
