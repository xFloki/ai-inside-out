# Evaluating RAG

A RAG answer can go wrong in two places: the search does not bring the evidence, or the model has
the evidence and still writes something else. This lesson measures the two halves separately. It
runs 48 questions about the Skerra Station handbook through five systems (no search, a word-match
search, and an embedding search with 1, 3 and 5 chunks) and scores each answer with recall@k, MRR,
faithfulness, groundedness and correctness. Faithfulness is scored by a language model acting as a
judge, so the lesson also tests the judge: it shows it 36 answers that are known to be wrong and
counts how many it catches.

The language model, both as writer and as judge, is Qwen3-1.7B. Its 522 replies were recorded once
into `recordings/qwen3_1.7b.json`, so the demo, the export and the tests replay them and give the
same numbers on every machine.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/rag/evaluating-rag/>

## Run it

From the repository root:

```bash
uv run python -m lessons.m07_rag.l06_evaluating_rag.evaluating_rag  # print the evaluation
uv run python -m lessons.m07_rag.l06_evaluating_rag.export          # regenerate the page's data
uv run python -m lessons.m07_rag.l06_evaluating_rag.with_libraries  # recall@k and MRR with scikit-learn
uv run pytest lessons/m07_rag/l06_evaluating_rag                    # the tests
```

The first three commands embed text with `sentence-transformers/all-MiniLM-L6-v2` (about 90 MB,
downloaded on first use) and take a few seconds on a laptop CPU. The tests download nothing.

To try your own prompts or another model, record again. Replies already in the file are reused, so
only the prompts you changed reach the model. A full recording takes about 15 minutes on 4 CPU
cores.

```bash
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m07_rag.l06_evaluating_rag.record
```

To record with a different model, delete the recording first: the file holds one model.

## Expected output

The evaluation prints exactly this:

```text
48 questions, 46 answerable

system            recall_at_k             mrr    faithfulness    groundedness         correct  judged_correct
closed_book              0.00            0.00            0.00            0.00            0.04            0.30
lexical_k3               0.37            0.27            1.00            0.96            0.35            0.37
dense_k1                 0.70            0.78            1.00            0.90            0.61            0.59
dense_k3                 0.83            0.78            1.00            0.90            0.76            0.76
dense_k5                 0.89            0.78            1.00            0.90            0.85            0.85

judge and rule-based check agree on 150 of 172 answers (17 judge-only, 5 rules-only)
faithfulness judge catches 24 of 36 planted wrong answers
```

## Files

| File                     | What it is                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------- |
| `metrics.py`             | recall@k, precision@k, reciprocal rank, groundedness, the key-fact check. Start here.   |
| `judge.py`               | The model as judge: is each sentence supported, is the answer the same as the reference. |
| `evaluating_rag.py`      | Runs every question through every system, finds the guilty half, tests the judge.       |
| `rag.py`                 | The system under test: a retriever, a prompt and a model call.                          |
| `answer_keys.json`       | The key facts a correct answer must contain, per question.                              |
| `corpus.py`              | Loads the handbook and the questions, cuts chunks, marks the relevant ones.             |
| `embedder.py`            | The real embedder (MiniLM) and the word-match one.                                      |
| `recorded.py`            | `RecordedLLM`: replays recorded replies, or asks a live model and records.              |
| `recordings/`            | The recorded replies of Qwen3-1.7B.                                                     |
| `record.py`              | Runs every prompt of the lesson through a live model.                                   |
| `with_libraries.py`      | recall@k and MRR with scikit-learn, equal to the from-scratch values.                   |
| `export.py`              | Writes `eval.json`, the data the interactive page shows.                                |
| `test_evaluating_rag.py` | Hand-computed metrics, the judge with scripted replies, and the exported data.          |

The handbook and its questions belong to the first lesson of this module
(`lessons/m07_rag/l01_rag_from_scratch/corpus/`). This lesson reads the copy that lesson exports.

## How it works

Every question has a marked evidence sentence. `first_relevant_rank` finds the position of the
first chunk that holds it; recall@k asks whether that position is at most k, and MRR averages
`1 / position`. No model is involved.

The answer is scored twice. Against the prompt: `faithfulness` splits the answer into sentences and
asks the judge, one sentence at a time, whether the excerpts say it; `groundedness` is the share of
the answer's content words that occur in the excerpts. Against the reference: `matches_keys` looks
for the key facts, and `judged_correct` asks the judge. `diagnose` then names the half that lost
the question: retrieval when the evidence is below position k, generation when it was in the prompt
and the answer is still wrong.

`check_judge` takes the answers the model invented without any search, puts each next to excerpts
that hold the real answer, and counts how often the judge says NO.

## What to notice

- **The split says what to fix.** With 3 chunks, 11 of 46 answers are wrong: 8 lost in retrieval, 3
  in generation. A better prompt could win back 3 at most.
- **Faithfulness is 1.00 for every system that searches, and that is a warning.** The judge accepted
  all 126 sentences, among them "One year." next to an excerpt that says two years. Tested on 36
  known-wrong answers it catches 24.
- **Saying nothing is always faithful.** The word-match system answers "The handbook does not say."
  to 28 answerable questions and scores 1.00.
- **Rules and judge fail differently.** They agree on 150 of 172 answers. The rules accept a vague
  answer with the right word in it; the judge accepts the right topic with a wrong number.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/rag/evaluating-rag/) lets you
inspect all 48 questions on the five systems, and gives you eight answers to judge against the
model.

- Shahul Es, Jithin James, Luis Espinosa-Anke and Steven Schockaert, _RAGAS: Automated Evaluation
  of Retrieval Augmented Generation_ (2023), [arXiv:2309.15217](https://arxiv.org/abs/2309.15217).
- Lianmin Zheng and others, _Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena_ (2023),
  [arXiv:2306.05685](https://arxiv.org/abs/2306.05685).
