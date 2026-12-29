"""The same ideas in LangGraph: a graph that pauses for a person and then continues.

LangGraph is not a dependency of this course. To run this file without installing it:

    uv run --with langgraph python -m lessons.m08_agents.l08_agent_graphs.with_langgraph

Checked by hand with LangGraph 1.3.6 in December 2026.
"""

from __future__ import annotations

# region: langgraph
from operator import add
from typing import Annotated, TypedDict
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict):
    amount: int
    decision: str
    notes: Annotated[list[str], add]  # `add` is the reducer


def decide(state: State) -> dict:
    return {"decision": "approved" if state["amount"] <= 50 else "needs a person"}


def approve(state: State) -> dict:
    answer = interrupt(f"Refund {state['amount']} euros?")  # pauses here
    return {"decision": "approved" if answer == "yes" else "rejected"}


def write(state: State) -> dict:
    return {"notes": [f"reply sent, {state['decision']}"]}


builder = StateGraph(State)
builder.add_node("decide", decide)
builder.add_node("approve", approve)
builder.add_node("write", write)
builder.add_edge(START, "decide")
builder.add_conditional_edges(
    "decide", lambda s: "write" if s["decision"] == "approved" else "approve"
)
builder.add_edge("approve", "write")
builder.add_edge("write", END)
graph = builder.compile(checkpointer=InMemorySaver())
# endregion


# region: resume
def refund(amount: int, answer: str) -> dict:
    thread = {"configurable": {"thread_id": str(uuid4())}}  # whose history
    result = graph.invoke({"amount": amount, "notes": []}, thread)
    if graph.get_state(thread).next:  # paused: nodes are still due
        result = graph.invoke(Command(resume=answer), thread)
    return result


# endregion

if __name__ == "__main__":
    for amount, answer in ((30, "not asked"), (180, "yes"), (180, "no")):
        print(amount, answer, refund(amount, answer))
