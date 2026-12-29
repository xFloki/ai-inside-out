# Chat with your documents

A local RAG app, end to end: point it at a folder of `.md` or `.txt` files and ask questions in the
terminal. It completes follow-up questions using the conversation, searches the folder by meaning
and by words, shows the best 4 chunks to a language model, and prints an answer whose citations
you can check. Everything runs on your computer. This capstone puts the RAG module together, with
no framework: four short files and NumPy.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/capstones/chat-with-your-documents/>

## What is here

| File                                 | What it is                                                                        |
| ------------------------------------ | --------------------------------------------------------------------------------- |
| `chat.py`                            | One turn: rewrite, search, prompt, answer, citation check. Start here.            |
| `ingest.py`                          | Folder to chunks to vectors, saved on disk with a fingerprint.                    |
| `retrieve.py`                        | Vector search, BM25 and reciprocal rank fusion.                                   |
| `app.py`                             | The command line.                                                                 |
| `embedder.py`                        | The real embedder (MiniLM) and a bag-of-words one for the tests.                  |
| `recorded.py`                        | `RecordedLLM`: replays recorded replies, or asks a live model and records.        |
| `recordings/`                        | The 11 replies of Qwen3-1.7B behind the demo.                                     |
| `record.py`                          | Records the demo conversation again (about a minute).                             |
| `with_libraries.py`                  | The two searches with scikit-learn and sentence-transformers.                     |
| `export.py`                          | Writes `conversation.json` and `retrieval.json`, the data of the interactive page. |
| `test_chat_with_your_documents.py`   | Hand-computed BM25 and fusion, a full turn with scripted replies, exported data.  |

## Run it

From the repository root:

```bash
# replay the recorded conversation about the Skerra Station handbook: no language model needed
uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.app --demo

# chat with your own folder
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \
  uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.app --docs path/to/your/notes

uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.export          # the page's data
uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.with_libraries  # library version
uv run pytest lessons/m13_capstones/c01_chat_with_your_documents                    # the tests
```

The demo downloads the embedding model `sentence-transformers/all-MiniLM-L6-v2` (about 90 MB, license Apache-2.0) on
first use and then takes a few seconds. A live chat also downloads the language model (about 4 GB
for Qwen3-1.7B, license Apache-2.0) and needs a few seconds per answer on 4 CPU cores. `AIO_LLM=openai` talks to any
compatible server, such as Ollama, and `AIO_LLM=anthropic` to Claude; with a hosted model, the
chunks of every question leave your computer. See `lessons/common/llm.py`.

The index is saved under `.cache/c01_chat/` and rebuilt when a file in the folder or the chunking code
changes. After changing the embedding model, delete that folder.

## Expected output

`--demo` prints this, with the full path of the folder in the first line (the first run says "Indexed"):

```text
Loaded 118 chunks from 24 files in lessons/m07_rag/l01_rag_from_scratch/corpus
> When does the ferry leave Port Aldous?

The ferry leaves Port Aldous on Tuesdays and Fridays from March to October [2].

  [1] 02_getting_here.md · Getting to the island
 *[2] 02_getting_here.md · Getting to the island > Ferry timetable
  [3] 12_communications.md · Communications > Post
  [4] 02_getting_here.md · Getting to the island > When the ferry does not sail

> And in winter?
  (searching for: When does the ferry leave Port Aldous in winter?)

In winter, the ferry leaves Port Aldous on Fridays [1].

 *[1] 02_getting_here.md · Getting to the island > Ferry timetable
  [2] 02_getting_here.md · Getting to the island > When the ferry does not sail
  [3] 02_getting_here.md · Getting to the island
  [4] 12_communications.md · Communications > Post

> How much luggage can I bring on it?
  (searching for: How much luggage can I bring on the ferry?)

You may bring up to 30 kilograms of luggage on the ferry [1].

 *[1] 02_getting_here.md · Getting to the island > Luggage and freight
  [2] 16_waste_and_recycling.md · Waste and recycling
  [3] 13_medical_and_first_aid.md · Medical care and first aid > Before you come
  [4] 12_communications.md · Communications > Post

> What should I do when the dashboard shows E-520?

When the dashboard shows E-520, you should switch off the Boathouse breaker and call the technical officer. [2]

  [1] 04_power_system.md · Power system > Heavy loads
 *[2] 04_power_system.md · Power system > Fault codes
  [3] 04_power_system.md · Power system > Fault codes
  [4] 21_emergency_procedures.md · Emergency procedures > Alarm signals

> What is the name of that person?
  (searching for: What is the name of the person who calls the technical officer?)

The person who calls the technical officer is the duty officer [3].

  [1] 19_staff_and_roles.md · Staff and roles > The permanent crew
  [2] 19_staff_and_roles.md · Staff and roles > Who to ask
 *[3] 19_staff_and_roles.md · Staff and roles > The duty officer
  [4] 19_staff_and_roles.md · Staff and roles

> What is the password of the Reef wireless network?

I could not find that in your documents.

  [1] 12_communications.md · Communications > Internet
  [2] 21_emergency_procedures.md · Emergency procedures > Alarm signals
  [3] 12_communications.md · Communications > Radio
  [4] 04_power_system.md · Power system
```

## How it works

`ingest.py` cuts each file at its headings into chunks of at most 80 words and embeds each chunk
together with its heading path. `ChatSession.ask` then runs one turn:

1. `standalone_question` turns "And in winter?" into a question that makes sense alone, from the
   last three exchanges. The first message is used as typed.
2. `Retriever.search` takes the top 20 by cosine similarity and the top 20 by BM25, and gives each
   chunk `1 / (60 + rank)` from each list it is in. The 4 best sums win.
3. `fit_budget` and `build_prompt` number the chunks and stop at a budget of 600 tokens.
4. The model answers with citations like `[2]`, or with one fixed sentence when the sources do not
   hold the answer.
5. `cited_sources` and `uncited_sentences` check the citations with plain code.

`ask` returns a `Turn` with every intermediate result. The page and the command line only print it.

## What to notice

- **One answer is wrong, and the search is not to blame.** For "What is the name of that person?"
  the model rewrites the question as "the person who calls the technical officer". The sources name
  Piotr Zielinski first, and the answer cites the duty officer. Read the "searching for" line first
  when an answer looks strange.
- **Fusion helps a little, and not everywhere.** Over the 46 answerable questions of the handbook's
  test set, the evidence is in the top 5 for 42 questions with fusion, 40 with vectors and 35 with
  BM25. In first place it is 31, 33 and 22.
- **"I could not find that" is a feature.** The search always returns 4 chunks. The prompt gives the
  model a way to say that none of them helps.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/capstones/chat-with-your-documents/)
opens each turn of the demo step by step.

- Patrick Lewis and others, _Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks_
  (2020), [arXiv:2005.11401](https://arxiv.org/abs/2005.11401).
- Gordon Cormack, Charles Clarke and Stefan Büttcher, _Reciprocal Rank Fusion outperforms Condorcet
  and individual Rank Learning Methods_ (SIGIR 2009).
- Stephen Robertson and Hugo Zaragoza, _The Probabilistic Relevance Framework: BM25 and Beyond_
  (2009).
