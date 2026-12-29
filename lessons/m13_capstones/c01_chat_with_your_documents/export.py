"""Export the data that the "Chat with your documents" page shows.

    uv run python -m lessons.m13_capstones.c01_chat_with_your_documents.export

Writes to web/public/data/m13_capstones/c01_chat_with_your_documents/:

* ``conversation.json``: the demo conversation, with everything that happened inside
  each turn (standalone question, both rankings, fused hits, prompt, answer, citations).
* ``retrieval.json``: how often dense, BM25 and hybrid search put the evidence in the
  top 1, 3, 4 and 5 for the handbook's question set.

The language model's replies come from the recording (see ``recorded.py``). Running it
twice gives identical files.
"""

from __future__ import annotations

import json

from lessons.common.export import write_json
from lessons.common.llm import LLM
from lessons.common.seeds import seed_everything
from lessons.m13_capstones.c01_chat_with_your_documents.app import DEMO_CONVERSATION, HANDBOOK
from lessons.m13_capstones.c01_chat_with_your_documents.chat import SYSTEM, ChatSession
from lessons.m13_capstones.c01_chat_with_your_documents.embedder import MODEL_NAME
from lessons.m13_capstones.c01_chat_with_your_documents.ingest import (
    Embedder,
    build_index,
    load_folder,
)
from lessons.m13_capstones.c01_chat_with_your_documents.retrieve import Retriever

LESSON = "m13_capstones/c01_chat_with_your_documents"
SEED = 0
SHOWN = 6  # how many results of each single ranking the page lists
KS = (1, 3, 4, 5)


def build_conversation(retriever: Retriever, llm: LLM) -> dict:
    session = ChatSession(retriever, llm)
    index = retriever.index
    turns = []
    used: set[int] = set()
    for message in DEMO_CONVERSATION:
        turn = session.ask(message)
        dense = retriever.dense(turn.question, SHOWN)
        keyword = retriever.keyword(turn.question, SHOWN)
        used.update(dense, keyword, (hit.chunk for hit in turn.hits))
        turns.append(
            {
                "message": turn.message,
                "question": turn.question,
                "dense": dense,
                "keyword": keyword,
                "hits": [
                    {
                        "chunk": h.chunk,
                        "score": h.score,
                        "dense_rank": h.dense_rank,
                        "bm25_rank": h.bm25_rank,
                    }
                    for h in turn.hits
                ],
                "sources": [chunk.id for chunk in turn.sources],
                "prompt": turn.prompt,
                "prompt_tokens": turn.prompt_tokens,
                "answer": turn.answer,
                "cited": turn.cited,
                "uncited": turn.uncited,
            }
        )
    return {
        "llm": llm.model,
        "embedder": MODEL_NAME,
        "n_files": len({c.source for c in index.chunks}),
        "n_chunks": len(index.chunks),
        "k": session.k,
        "max_context_tokens": session.max_context_tokens,
        "system": SYSTEM,
        "turns": turns,
        "chunks": {
            str(i): {
                "source": index.chunks[i].source,
                "headings": index.chunks[i].headings,
                "text": index.chunks[i].text,
            }
            for i in sorted(used)
        },
    }


def build_retrieval(retriever: Retriever) -> dict:
    """Evidence in the top k, for each way of ranking, over the handbook's answerable questions."""
    questions = json.loads((HANDBOOK / "questions.json").read_text(encoding="utf-8"))
    questions = [q for q in questions if q["doc"]]
    chunks = retriever.index.chunks
    rankers = {
        "dense": lambda q: retriever.dense(q, max(KS)),
        "bm25": lambda q: retriever.keyword(q, max(KS)),
        "hybrid": lambda q: [hit.chunk for hit in retriever.search(q, max(KS))],
    }
    out: dict = {"n": len(questions), "ks": list(KS), "hits": {}}
    for name, rank in rankers.items():
        found_at = []
        for q in questions:
            ranking = rank(q["question"])
            relevant = [
                chunks[i].source.startswith(q["doc"]) and q["evidence"] in chunks[i].text
                for i in ranking
            ]
            found_at.append(relevant.index(True) + 1 if True in relevant else None)
        out["hits"][name] = [sum(r is not None and r <= k for r in found_at) for k in KS]
    return out


def main(embed: Embedder | None = None, llm: LLM | None = None) -> None:
    seed_everything(SEED)
    if embed is None:
        from lessons.m13_capstones.c01_chat_with_your_documents.embedder import embed
    if llm is None:
        from lessons.m13_capstones.c01_chat_with_your_documents.recorded import RecordedLLM

        llm = RecordedLLM()
    retriever = Retriever(build_index(load_folder(HANDBOOK), embed), embed)
    write_json(LESSON, "conversation", build_conversation(retriever, llm), seed=SEED, digits=4)
    write_json(LESSON, "retrieval", build_retrieval(retriever), seed=SEED, digits=4)
    print(f"wrote conversation.json and retrieval.json for {LESSON}")


if __name__ == "__main__":
    main()
