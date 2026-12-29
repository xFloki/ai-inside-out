"""Export the data that the "Agents as graphs" page shows.

    uv run python -m lessons.m08_agents.l08_agent_graphs.export

Writes runs.json to web/public/data/m08_agents/l08_agent_graphs/. Running it twice gives
identical files. The file has the arrows of the refund graph and eight recorded runs. A run
is a list of frames: one per checkpoint, plus one for the crash, each with the state, what
changed, and how many model calls and refunds had happened by then.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.common.seeds import seed_everything
from lessons.m08_agents.l08_agent_graphs.graph import Checkpoint, Graph, State, edit
from lessons.m08_agents.l08_agent_graphs.refunds import (
    EDGES,
    MAX_DRAFTS,
    MODEL_NODES,
    TICKETS,
    PaymentError,
    Payments,
    build,
    initial,
    scripted_model,
)

LESSON = "m08_agents/l08_agent_graphs"
SEED = 0


def show(value: object) -> str:
    """A value of the state as short text."""
    if isinstance(value, dict):
        return ", ".join(f"{key} {item}" for key, item in value.items())
    if isinstance(value, list):
        return ", ".join(value)
    return str(value)


def record(
    ticket: str, *, answer: str | None = None, crash: bool = False, resume=True, use_keys=True
) -> list[dict]:
    """Run one ticket and write down a frame after every step."""
    llm, payments = scripted_model(), Payments(drop_first_reply=crash, use_keys=use_keys)
    graph = build(llm, payments)
    frames: list[dict] = []
    shown: State = {}

    def frame(event: str, checkpoint: Checkpoint, ran: tuple[str, ...]) -> None:
        state = {key: show(value) for key, value in checkpoint.state.items()}
        changed = [key for key in state if state[key] != shown.get(key)]
        shown.clear()
        shown.update(state)
        frames.append(
            {
                "event": event,
                "step": checkpoint.step,
                "ran": list(ran),
                "due": list(checkpoint.due),
                "state": state,
                "changed": changed,
                "model_calls": len(llm.calls),
                "refunds": len(payments.paid),
            }
        )

    plain_step = Graph.step

    def recorded_step(checkpoint: Checkpoint) -> Checkpoint:
        after = plain_step(graph, checkpoint)
        frame("step", after, after.ran)
        return after

    graph.step = recorded_step  # the engine calls this instead of its own method
    history = graph.begin(initial(ticket))
    frame("start", history[0], ())
    try:
        status = graph.run(history)
    except PaymentError:
        frame("crash", history[-1], history[-1].due)
        if not resume:
            history = graph.begin(initial(ticket))
            frame("restart", history[0], ())
        status = graph.run(history)
    if status == "paused":
        history = edit(history, history[-1].step, answer=answer)
        frame("answer", history[-1], ())
        graph.run(history)
    return frames


def scenarios() -> dict[str, list[dict]]:
    runs = {
        "lamp": record("lamp"),
        "chair-yes": record("chair", answer="yes"),
        "chair-no": record("chair", answer="no"),
        "no_order": record("no_order"),
    }
    for resume in (True, False):
        for use_keys in (True, False):
            name = f"crash-{'resume' if resume else 'restart'}-{'key' if use_keys else 'nokey'}"
            runs[name] = record("lamp", crash=True, resume=resume, use_keys=use_keys)
    return runs


def main() -> None:
    seed_everything(SEED)
    data = {
        "tickets": TICKETS,
        "edges": [{"from": a, "to": b, "label": label} for a, b, label in EDGES],
        "model_nodes": MODEL_NODES,
        "max_drafts": MAX_DRAFTS,
        "runs": scenarios(),
    }
    path = write_json(LESSON, "runs", data, seed=SEED)
    print(f"wrote {path} ({path.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
