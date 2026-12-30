# Module 7: Retrieval-augmented generation

Giving a model knowledge it was not trained on. Each lesson has runnable code here and an
interactive page on the site.

| Lesson                                          | What you build                                                                                                 | Page                                                                                         |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| [l01_rag_from_scratch](l01_rag_from_scratch/)   | A complete RAG pipeline in about 100 lines: chunk, embed, retrieve, build the prompt, generate                 | [RAG from scratch](https://xfloki.github.io/ai-inside-out/rag/rag-from-scratch/)             |
| [l02_text_from_files](l02_text_from_files/)     | A small PDF reader and five repairs that turn a two-column print back into clean text. Read it before chunking | [Text from files](https://xfloki.github.io/ai-inside-out/rag/text-from-files/)               |
| [l03_chunking](l03_chunking/)                   | Four chunkers and a sweep that measures what size, overlap and structure do to retrieval                       | [Chunking](https://xfloki.github.io/ai-inside-out/rag/chunking/)                             |
| [l04_vector_search](l04_vector_search/)         | Exact search, IVF, HNSW and product quantization in NumPy, measured on 10,000 real embeddings                  | [Vector search](https://xfloki.github.io/ai-inside-out/rag/vector-search/)                   |
| [l05_hybrid_and_rerank](l05_hybrid_and_rerank/) | BM25, reciprocal rank fusion, a cross-encoder reranker and ColBERT-style late interaction                      | [Hybrid search and reranking](https://xfloki.github.io/ai-inside-out/rag/hybrid-and-rerank/) |
| [l06_advanced_rag](l06_advanced_rag/) | Query rewriting, HyDE, multi-hop, contextual retrieval, GraphRAG and agentic RAG. | [Advanced RAG](https://xfloki.github.io/ai-inside-out/rag/advanced-rag/) |
| [l07_evaluating_rag](l07_evaluating_rag/) | Recall@k, MRR, faithfulness and groundedness. | [Evaluating RAG](https://xfloki.github.io/ai-inside-out/rag/evaluating-rag/) |
| [l08_vector_database_in_use](l08_vector_database_in_use/) | Searching with a condition, following documents that change, and what deleted rows cost | [A vector database in use](https://xfloki.github.io/ai-inside-out/rag/vector-database-in-use/) |
| [l09_knowing_when_not_to_answer](l09_knowing_when_not_to_answer/) | Coverage against error rate: a prompt, three confidence scores and a threshold chosen by price. | [Knowing when not to answer](https://xfloki.github.io/ai-inside-out/rag/knowing-when-not-to-answer/) |
| [l10_graph_rag](l10_graph_rag/) | Optional. A graph of 909 facts written by a model, a walk over it, and a comparison with hybrid search. | [GraphRAG](https://xfloki.github.io/ai-inside-out/rag/graph-rag/) |

The lessons tell one story. A language model answers from its parameters, so it cannot know what
it never saw. Retrieval-augmented generation looks the answer up first and pastes what it found
into the prompt. Lesson 1 builds that pipeline end to end. The next lessons open each part
that decides whether the right text is found: how text comes out of a PDF, where the documents are cut, how the nearest
vectors are found without comparing against all of them, and what keyword search and a reranker
add to embeddings.

## The corpus: a handbook nobody has read

Every lesson searches the same 24 pages: the staff handbook of Skerra Station, a marine research
station that does not exist. It was written for this course
([`l01_rag_from_scratch/corpus/`](l01_rag_from_scratch/corpus/), about 5,900 words, in British
English, as a document from its imaginary place). Because no model was trained on it, a correct
answer can only come from retrieval, and a model asked without retrieval has to admit ignorance
or make something up. In lesson 1, Qwen3-1.7B answers 12 questions both ways: without the
handbook none of the 12 answers is right, and with it every answer is right whenever retrieval
found the evidence.

The corpus comes with 48 questions (`corpus/questions.json`). Each answerable question quotes the
exact sentence that answers it, so any chunk can be judged automatically: it is relevant when it
contains the quote. The questions come in kinds that pull the methods apart: `keyword` (exact
codes such as E-417), `paraphrase` (few words shared with the answer), `plain`, and two that the
handbook cannot answer.

```bash
uv run pytest lessons/m07_rag      # every test of the module, about 15 seconds, offline
```
