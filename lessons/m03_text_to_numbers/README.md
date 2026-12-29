# Module 3: Text to numbers

Tokens and embeddings: how language becomes vectors. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_tokenization](l01_tokenization/) | Characters, words and subwords; byte-pair encoding; why token counts matter. | [Tokenization](https://xfloki.github.io/ai-inside-out/text-to-numbers/tokenization/) |
| [l02_word_embeddings](l02_word_embeddings/) | Meaning as direction and distance; word2vec. | [Word embeddings](https://xfloki.github.io/ai-inside-out/text-to-numbers/word-embeddings/) |
| [l03_sentence_embeddings](l03_sentence_embeddings/) | Sentence vectors, cosine similarity and semantic search. | [Sentence embeddings](https://xfloki.github.io/ai-inside-out/text-to-numbers/sentence-embeddings/) |
| [l04_embeddings_in_practice](l04_embeddings_in_practice/) | Choosing models and dimensions, Matryoshka truncation, quantization and multimodal embeddings. | [Embeddings in practice](https://xfloki.github.io/ai-inside-out/text-to-numbers/embeddings-in-practice/) |

A network only sees numbers, so text has to become numbers first. Lesson 1 cuts text into tokens.
Lesson 2 gives each word a vector that reflects how it is used. Lessons 3 and 4 do the same for whole
sentences, which is what search and RAG (module 7) are built on.

```bash
uv run pytest lessons/m03_text_to_numbers      # every test of the module, offline
```
