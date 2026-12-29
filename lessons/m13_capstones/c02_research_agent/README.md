# A research agent

An agent that searches an archive of documents, saves word-for-word quotes in a notebook, and
answers only from those quotes and the paragraphs around them. Its tools live in two MCP servers that run as separate programs.
The notebook refuses a quote that is not in the document, so every note is real. The archive is
about _Lanternfall_, a video game that does not exist, so no model can answer from memory.

**Interactive lesson:** <https://xfloki.github.io/ai-inside-out/capstones/research-agent/>

## What is here

| File                     | What it is                                                                     |
| ------------------------ | ------------------------------------------------------------------------------ |
| `agent.py`               | The loop: one call at a time, no repeats, no early end. Start here.            |
| `app.py`                 | `investigate`, which puts the parts together, and the command line.            |
| `mcp.py`                 | A small MCP server and client over stdin and stdout.                           |
| `archive_server.py`      | Server 1: `search_archive` and `read_document`.                                |
| `notebook_server.py`     | Server 2: `save_quote`, which checks the quote.                                |
| `archive.py`, `archive/` | Keyword search, forgiving ids, and the 15 documents.                           |
| `report.py`              | The answer, written from the notes, with the paragraph around each quote.                                      |
| `evaluate.py`            | Five versions of the system on the 22 questions of `questions.json`.           |
| `recorded.py`            | `RecordedLLM`: replays recorded replies, or asks a live model and records.     |
| `record.py`              | Records all five versions again (over an hour on 4 CPU cores).                 |
| `with_libraries.py`      | The archive server with the official MCP SDK.                                  |
| `export.py`              | Writes `runs.json` and `scores.json`, the data of the interactive page.        |
| `test_research_agent.py` | The servers as real processes, the loop with scripted replies, exported data.  |

## Run it

From the repository root:

```bash
# replay a recorded run: no language model needed
uv run python -m lessons.m13_capstones.c02_research_agent.app --demo

# research your own folder of .md files
AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B \
  uv run python -m lessons.m13_capstones.c02_research_agent.app \
  --docs path/to/your/notes --question "Who decided to move the launch?"

uv run python -m lessons.m13_capstones.c02_research_agent.evaluate   # the table below
uv run python -m lessons.m13_capstones.c02_research_agent.export     # the page's data
uv run pytest lessons/m13_capstones/c02_research_agent               # the tests
```

Everything except a live question works offline. A live question downloads the model (about 4 GB for
Qwen3-1.7B, license Apache-2.0) and takes about a minute on 4 CPU cores. `AIO_LLM=openai` talks to
any compatible server, such as Ollama, and `AIO_LLM=anthropic` to Claude; with a hosted model, the
documents that the agent opens leave your computer. See `lessons/common/llm.py`.

## Expected output

`--demo` prints every call. `=` marks a call that the loop refused because it was made before, and a
gap in the numbers is a turn in which the model said it was done:

```text
> What pet does the programmer who fixed the Tide Warden bug have?
  1   search_archive(Tide Warden bug programmer pet)
  2   read_document(bug-2217)
  3   read_document(forum-tide-warden)
  4   read_document(patch-1.2)
  5   save_quote(bug-2217, The balance table now refuses any change larger than double.)
  6   save_quote(forum-tide-warden, saltybucket: 1.3 broke the Tide Warden, I am sure of it.)
  7   save_quote(patch-1.2, The Tide Warden has more health, up from 4,000 to 4,800.)
  9   search_archive(Ines Okoro pet)
 10 = read_document(bug-2217)
 11   search_archive(team Ines Okoro)
 12   save_quote(team, Ines Okoro, programmer.)

The programmer who fixed the Tide Warden bug, Ines Okoro, has a tortoise called Patch. [1]

 *[1] bug-2217: "The balance table now refuses any change larger than double."
  [2] forum-tide-warden: "saltybucket: 1.3 broke the Tide Warden, I am sure of it."
  [3] patch-1.2: "The Tide Warden has more health, up from 4,000 to 4,800."
  [4] team: "Ines Okoro, programmer."
```

`evaluate` prints the comparison. A turn is one reply of the model inside the loop; the calls that write or
try an answer are not counted:

```text
                        one doc  two docs  no answer     all  turns
One search, no agent       9/12       5/7        2/3   16/22    0.0
Agent, first version       6/12       4/7        3/3   13/22   10.6
Agent, kinder tools        9/12       5/7        3/3   17/22    7.3
Agent, stricter loop       6/12       4/7        3/3   13/22    9.8
Agent, both changes        8/12       6/7        3/3   17/22    8.5
```

## How it works

1. `investigate` starts the two servers and asks each for its tools. `Toolbox` joins the lists and
   remembers which server owns which tool.
2. `research` sends the question and the tools to the model, runs the first call of each reply, and
   adds the result to the conversation.
3. `save_quote` looks for the quote in the document, ignoring capitals and spacing. If the words are
   not there, the model reads the refusal and can try again.
4. When the model writes `DONE`, `write_report` tries to answer from the notes. If the notes are not
   enough, the loop sends the model back, at most twice.
5. The last report is the answer. Citations are note numbers, and each note has a document and a
   quote.

## What to notice

- **The agent does not clearly beat one search on this archive.** It gets 17 of 22 and one search gets
  16, which is a tie for a single run on 22 questions. They are right about different questions.
- **Kinder tools were worth more than a stricter loop.** Three changes together took the first version
  from 13 to 17: the id on its own line, one matching sentence with each result, and accepting an id
  with extra text around it. Refusing repeated calls and an early end added nothing to the total.
- **The notebook is strict.** For the date of the hotfix the model tries to save a true sentence that
  nobody wrote, three times, and ends with nothing.
- **A checked quote is not a checked answer.** The tortoise answer is right, and it cites note 1. The
  tortoise is in note 4.

## Go deeper

The [interactive lesson](https://xfloki.github.io/ai-inside-out/capstones/research-agent/) replays
all 22 runs step by step.

- Reiichiro Nakano and others, _WebGPT: Browser-assisted question-answering with human feedback_
  (2021), [arXiv:2112.09332](https://arxiv.org/abs/2112.09332).
- Jacob Menick and others, _Teaching language models to support answers with verified quotes_ (2022),
  [arXiv:2203.11147](https://arxiv.org/abs/2203.11147).
- Shunyu Yao and others, _ReAct: Synergizing Reasoning and Acting in Language Models_ (2022),
  [arXiv:2210.03629](https://arxiv.org/abs/2210.03629).
