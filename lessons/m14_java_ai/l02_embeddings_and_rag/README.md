# Embeddings and RAG in Java

> Module 14, AI for Java programmers · lesson 2 · [open the interactive page](https://xfloki.github.io/ai-inside-out/java-ai/embeddings-and-rag/)

Vectors, cosine similarity and retrieval in plain Java, then with the libraries Java teams use.

An embedding model turns a text into a `float[]`. A vector store is a list of those arrays and a
search that sorts by dot product. RAG pastes the texts it finds into the prompt. This lesson builds
all three in plain Java, with a real embedding model running inside the JVM, and then repeats the
pipeline with LangChain4j and Spring AI.

## What is here

Under `src/main/java/aiinsideout/m14_java_ai/l02_embeddings_and_rag/`:

| File                     | What it does                                                                                     |
| ------------------------ | ------------------------------------------------------------------------------------------------ |
| `Vectors.java`           | Dot product, normalization and cosine similarity over `float[]`                                  |
| `Runbook.java`           | Loads `runbook.md` (13 sections about a service that does not exist) and cuts it into chunks     |
| `Embedder.java`          | The interface: text in, `float[]` out                                                            |
| `WordCountEmbedder.java` | An embedder without a model: counts words, so it only matches equal words                        |
| `MiniLmEmbedder.java`    | `all-MiniLM-L6-v2` (Apache-2.0) with 8-bit weights, run by ONNX Runtime inside the JVM                        |
| `VectorStore.java`       | A list of vectors and a search that scores every one                                             |
| `Rag.java`               | Search, build the prompt, ask the model                                                          |
| `WithLangChain4j.java`   | The same pipeline with an `InMemoryEmbeddingStore` and a content retriever                       |
| `WithSpringAi.java`      | The same pipeline with a `SimpleVectorStore` and a retrieval advisor                             |
| `RunbookReader.java`     | The questions, and the scripted stand-in for the model                                           |
| `Demo.java`, `Export.java` | Print every question; write the page's data                                                    |

The tests are in `src/test/java`: 21 of them, including both libraries, the score scale of each
library (`ScoreScaleTest`) and the page's exercise (`MinScoreExerciseTest`).

## Run it

You need JDK 21 and Maven 3.9. From the repository root:

```bash
mvn -q -f lessons/m14_java_ai/pom.xml -pl l02_embeddings_and_rag -am compile exec:java   # demo
mvn -q -f lessons/m14_java_ai/pom.xml -pl l02_embeddings_and_rag -am compile exec:java \
    -Dexec.mainClass=aiinsideout.m14_java_ai.l02_embeddings_and_rag.Export               # regenerate the page's data
mvn -q -f lessons/m14_java_ai/pom.xml -pl l02_embeddings_and_rag -am test                # tests
```

The first run downloads the libraries from Maven Central, about 100 MB with the embedding model and
ONNX Runtime. The demo prints:

```text
Indexed 13 chunks. Closest chunk by word counts and by MiniLM:

How do I undo a bad release?
  words  0.12  Rolling back
  MiniLM 0.35  Rolling back
  answer Run `larkctl undo`. It takes about 90 seconds and does not revert database migrations.
What does LK-207 mean?
  words  0.39  Error LK-207
  MiniLM 0.49  Error LK-207
  answer A request waited 3 seconds for a database connection and got none. Usually a slow report query is holding one.
The service ran out of RAM. Where do I find a snapshot?
  words  0.09  Logs
  MiniLM 0.39  Memory
  answer In /var/dumps. Copy it within a day, because the disk is cleaned every night.
How far back can I read what the service wrote?
  words  0.09  Logs
  MiniLM 0.44  Logs
  answer 30 days: that is how long logs are kept.
What happens to a purchase when the card company is down?
  words  0.00  Deploying
  MiniLM 0.42  Payment provider
  answer The order stays PENDING, and a job tries it again every 10 minutes.
Who do I wake up at 3 in the morning?
  words  0.18  Payment provider
  MiniLM 0.21  On-call
  answer The person on duty first, then Noor Haddad.
How many calls can one client make?
  words  0.10  Logs
  MiniLM 0.53  Rate limits
  answer 50 requests per second. Above that the answer is 429.
What is the office Wi-Fi password?
  words  0.11  On-call
  MiniLM 0.28  Secrets
  answer The runbook excerpts I was given do not say.
```

The scores are real and may differ in the last digit on another processor. The answers come from a
scripted server unless `ANTHROPIC_API_KEY` is set; then the demo sends the same prompts to
`claude-opus-5-6`.

## How it works

The score of a chunk is the cosine of the angle between its vector $\mathbf{e}$ and the question's
vector $\mathbf{q}$:

$$
\cos(\mathbf{q}, \mathbf{e}) = \frac{\mathbf{q} \cdot \mathbf{e}}{\lVert \mathbf{q} \rVert \, \lVert \mathbf{e} \rVert}
$$

Both embedders return vectors of length 1, so the store only computes $\mathbf{q} \cdot \mathbf{e}$.
Counting words puts the right section first for 3 of the 7 answerable questions, and the embedding
model for all 7. The eighth question has no answer in the runbook, and its best score (0.28) is
higher than the best score of a question that does (0.21), so no minimum score separates them.

## Go deeper

- [LangChain4j: RAG](https://docs.langchain4j.dev/tutorials/rag/)
- [Spring AI: Retrieval Augmented Generation](https://docs.spring.io/spring-ai/reference/api/retrieval-augmented-generation.html)
- [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2)
- Patrick Lewis et al., [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401) (2020)
- [RAG from scratch](../../m07_rag/l01_rag_from_scratch/README.md), the same idea in Python over a larger document
