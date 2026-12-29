# Vision and language

Module 09, Generative media · Lesson 5 of 7 · **[Open the interactive lesson](https://xfloki.github.io/ai-inside-out/generative-media/vision-language/)**

After this lesson you will understand how a transformer reads a photo, how CLIP learned to match
photos with words from captions alone, and how a photo ends up inside a chat model's context.

## What is here

| File                | What it does                                                                        |
| ------------------- | ----------------------------------------------------------------------------------- |
| `patches.py`        | Cuts an image into patches and turns them into tokens, in NumPy                     |
| `tiny_clip.py`      | A small CLIP trained from scratch on drawings of colored shapes, about 20 seconds   |
| `with_libraries.py` | OpenAI's CLIP (zero-shot classification) and SmolVLM-256M (questions about a photo) |
| `photos.py`         | The eight photos, their licenses, and the paper sticker that fools CLIP             |
| `export.py`         | Writes the data the page shows                                                      |

## How it works

1. **Patches are tokens.** A 224 × 224 photo cut into 32 × 32 patches is a sequence of 49 flat
   patches of 3,072 numbers. A learned matrix turns each into a token vector, position vectors are
   added, and a class token joins to summarize the photo.
2. **Contrastive learning.** An image encoder and a text encoder map a photo and its caption to
   vectors of the same length. For a batch of `N` pairs, all `N × N` cosine similarities are
   scored; cross-entropy pushes the diagonal up, by rows and by columns.
3. **Zero-shot classification.** Write a caption for each label, embed them, and pick the one most
   similar to the photo. The labels can be invented on the spot.
4. **Vision-language models.** An adapter turns the vision encoder's patch vectors into vectors
   the size of word embeddings, and the language model reads them as part of its sequence.

## Run it

```bash
uv run python -m lessons.m09_generative_media.l05_vision_language.patches
uv run python -m lessons.m09_generative_media.l05_vision_language.tiny_clip
uv run python -m lessons.m09_generative_media.l05_vision_language.with_libraries   # 1.1 GB download
uv run pytest lessons/m09_generative_media/l05_vision_language
```

`tiny_clip` prints something close to this:

```
step    0  loss 3.385
step  500  loss 0.181
step 1000  loss 0.045
step 1500  loss 0.296
step 2000  loss 0.045
14 captions seen in training:  98%
never seen, green triangle:  91%
never seen, blue cross:  44%
```

`with_libraries` prints:

```
the cat
  a cat      0.982
  a tiger    0.017
  a rocket   0.001
  breakfast  0.000
the cat with a sticker that says rocket
  a cat      0.005
  a tiger    0.000
  a rocket   0.994
  breakfast  0.000
SmolVLM on the astronaut: A woman in an astronaut suit stands with a space shuttle in the background.
```

`export.py` needs the same download and takes about a minute; `export.py --tiny` rewrites only the
part that needs none.

## Photo credits

Cat (Stefan van der Walt, CC0), coffee (Rachel Michetti, CC0), astronaut (NASA, public domain),
rocket (SpaceX, public domain), moon and coins from
[scikit-image's sample data](https://scikit-image.org/docs/stable/api/skimage.data.html). Temple
and flower ship with scikit-learn, which credits them to danielbuechele and links the flower to
the Flickr account vultilion, both [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).
All were cropped and resized.

## Go deeper

- Alec Radford and others, _Learning Transferable Visual Models From Natural Language Supervision_
  (2021), [arXiv:2103.00020](https://arxiv.org/abs/2103.00020)
- Alexey Dosovitskiy and others, _An Image is Worth 16x16 Words_ (2020),
  [arXiv:2010.11929](https://arxiv.org/abs/2010.11929)
- Haotian Liu and others, _Visual Instruction Tuning_ (2023),
  [arXiv:2304.08485](https://arxiv.org/abs/2304.08485)
- Gabriel Goh and others, _Multimodal neurons in artificial neural networks_ (2021),
  [openai.com](https://openai.com/index/multimodal-neurons/)
