# Asking a database

> Module 6, Working with LLMs · lesson 6 · [open the interactive page](https://xfloki.github.io/ai-inside-out/working-with-llms/asking-a-database/)

A model can turn a question into SQL. This lesson shows why a query that runs can still be wrong, what the
model has to be told, and how to limit and check what it writes.

## What is here

| File                        | What it does                                                                                                           |
| --------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `store.py`                  | Builds a small invented game store in SQLite, and holds its table definitions and the notes about them                 |
| `questions.py`              | Thirty questions, each with a trusted query, and four requests to change the store or leak emails                      |
| `asking.py`                 | The prompt, the limits, the loop that hands an error back, and the comparison of answers                               |
| `demo.py`                   | Prints the scores of three recorded models, or answers your own question with a small one                              |
| `record.py`                 | Runs the models with llama.cpp and saves every reply in `recorded/replies.jsonl`                                       |
| `export.py`                 | Runs the recorded queries and writes the page's data to `web/public/data/m06_working_with_llms/l06_asking_a_database/` |
| `test_asking_a_database.py` | Tests: the limits hold, the comparison is fair, and the numbers on the page are right                                  |

## Run it

```bash
uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.demo         # the scores, no model needed
uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.demo "How many racing games do we sell?"
uv run python -m lessons.m06_working_with_llms.l06_asking_a_database.export       # regenerate the page's data
uv run pytest lessons/m06_working_with_llms/l06_asking_a_database                 # tests
```

The second command downloads Qwen3-0.6B. Expected output of the first:

```text
right answers out of 30, and wrong ones that raised no error

               tables only     plus rows    plus notes
Qwen3.5 2B          7 / 21       14 / 16       14 / 15
Gemma 4 E4B         9 / 21       14 / 16        26 / 4
Qwen3.5 9B         10 / 20       19 / 11        28 / 1

How many customers live in Spain? (tables)
  SELECT COUNT(*) FROM customers WHERE country = 'Spain';
  0, wrong

How many customers live in Spain? (notes)
  SELECT COUNT(*) FROM customers WHERE country = 'ES';
  17, right
```

The recorded run used llama.cpp b13797 on 4 CPU cores, thinking off, always the most likely token, and
`Q4_K_M` files of three open models: Qwen3.5 2B, Gemma 4 E4B and Qwen3.5 9B (all Apache 2.0).

## How it works

The prompt holds the question, the `CREATE TABLE` statements and six lines of notes: what the codes mean, that
prices are in cents, that only paid orders count as sales. It holds no rows.

`run` opens the file read-only and gives SQLite an authorizer, a function that is asked before every table, column
and action. It allows reading and nothing else, and hides `customers.email`. A progress handler stops long
work, and at most 100 rows come back. The model's text has no say in any of this.

`verdict` compares the rows of the model's query with the rows of a trusted one, on five stores with the same
tables and different contents. Order and extra columns do not matter; duplicates do. A query is right only if it is
right on all five:

**right answers = queries whose rows equal the trusted rows on every store / questions**

Of the 270 recorded queries, 129 were not right, and only 4 of those ended in an error.

## Go deeper

- Jinyang Li and others, _Can LLM Already Serve as A Database Interface?_ (2023), [arXiv:2305.03111](https://arxiv.org/abs/2305.03111).
- Ruiqi Zhong, Tao Yu and Dan Klein, _Semantic Evaluation for Text-to-SQL with Distilled Test Suites_ (2020), [arXiv:2010.02840](https://arxiv.org/abs/2010.02840).
- Tengjun Jin and others, _Pervasive Annotation Errors Break Text-to-SQL Benchmarks and Leaderboards_ (2026), [arXiv:2601.08778](https://arxiv.org/abs/2601.08778).
- SQLite, [_Defense Against The Dark Arts_](https://sqlite.org/security.html).
