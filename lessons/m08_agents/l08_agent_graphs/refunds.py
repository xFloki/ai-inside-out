"""A refund agent written as a graph.

    read -> lookup -> policy + history -> decide -> refund -> write <-> check -> END
                  \\-> ask -> END              \\-> approve -/

``read``, ``write`` and ``ask`` are model calls. ``lookup``, ``history`` and ``refund`` call
tools. ``policy``, ``decide`` and ``check`` are ordinary code, and ``approve`` waits for a
person. The model is scripted, so every run is the same; the graph around it is real.

    uv run python -m lessons.m08_agents.l08_agent_graphs.refunds
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from lessons.common.llm import LLM, Message, ScriptedLLM
from lessons.m08_agents.l08_agent_graphs.graph import END, Checkpoint, Graph, State, edit

AUTO_LIMIT = 50  # refunds up to this amount need no person
MAX_DRAFTS = 3
ORDERS = {
    "A17": {"item": "desk lamp", "amount": 30, "days": 6},
    "B42": {"item": "office chair", "amount": 180, "days": 12},
}
PAST_REFUNDS = {"A17": 0, "B42": 1}

TICKETS = {
    "lamp": "Hi, the lamp from order A17 arrived broken. I would like my money back.",
    "chair": "The chair from order B42 wobbles. Please refund it.",
    "no_order": "My package arrived broken. Refund me, please.",
}


class PaymentError(RuntimeError):
    """The payment service did not answer."""


@dataclass
class Payments:
    """A pretend payment service. It can lose its connection once, after it has paid."""

    drop_first_reply: bool = False
    use_keys: bool = True  # remember idempotency keys, so a repeated request pays once
    paid: list[tuple[str, int]] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def refund(self, order: str, amount: int, key: str) -> str:
        if not (self.use_keys and key in self.seen):
            self.paid.append((order, amount))
            self.seen.add(key)
        if self.drop_first_reply:
            self.drop_first_reply = False
            raise PaymentError("connection lost before the reply")
        return f"refund {order}"


def reply(messages: Sequence[Message], **_: object) -> str:
    """The scripted model: one rule per prompt."""
    prompt = messages[-1].content
    if prompt.startswith("Find the order number"):
        found = re.search(r"\b[A-Z]\d{2}\b", prompt.split("Ticket:")[1])
        return found[0] if found else "none"
    if prompt.startswith("Ask"):
        return "Sorry about that. Could you send me the order number? It is in your receipt."
    item = re.search(r"Item: (.+)", prompt)[1]
    amount = re.search(r"Amount: (\d+)", prompt)[1]
    if "Decision: rejected" in prompt:
        return (
            f"I am sorry about the {item}. I cannot refund the {amount} euros, "
            "but I can offer a repair."
        )
    if "must state the amount" in prompt:
        return f"I am sorry about the {item}. I have refunded {amount} euros to your card."
    return f"I am sorry about the {item}. Your refund is on its way."


def scripted_model() -> ScriptedLLM:
    return ScriptedLLM(default=reply)


# region: build
def build(llm: LLM, payments: Payments) -> Graph:
    graph = Graph(start="read", pause_before={"approve"})
    graph.reducers["notes"] = lambda old, new: old + new  # several nodes add to it

    def ask_model(prompt: str) -> str:
        return llm.chat([Message.user(prompt)]).text

    def read(state: State) -> State:
        order = ask_model(f"Find the order number, or say none.\nTicket: {state['ticket']}")
        return {"order": order}

    def lookup(state: State) -> State:
        return {"details": ORDERS.get(state["order"])}

    def policy(state: State) -> State:
        in_time = state["details"]["days"] <= 30
        return {"notes": ["within 30 days" if in_time else "too late"]}

    def history(state: State) -> State:
        return {"notes": [f"earlier refunds: {PAST_REFUNDS[state['order']]}"]}

    def decide(state: State) -> State:
        auto = state["details"]["amount"] <= AUTO_LIMIT and "too late" not in state["notes"]
        return {"decision": "approved" if auto else "needs a person"}

    def approve(state: State) -> State:
        return {"decision": "approved" if state["answer"] == "yes" else "rejected"}

    def refund(state: State) -> State:
        order, amount = state["order"], state["details"]["amount"]
        return {"receipt": payments.refund(order, amount, key=f"refund-{order}")}

    def write(state: State) -> State:
        d = state["details"]
        prompt = (
            f"Write a reply to the customer.\nItem: {d['item']}\nAmount: {d['amount']}\n"
            f"Decision: {state['decision']}\n{state['problem']}"
        )
        return {"draft": ask_model(prompt), "drafts": state["drafts"] + 1}

    def check(state: State) -> State:
        ok = str(state["details"]["amount"]) in state["draft"]
        return {"problem": "" if ok else "The reply must state the amount."}

    def ask(state: State) -> State:
        return {"draft": ask_model("Ask the customer for the order number."), "drafts": 1}

    graph.node("read", read, then="lookup")
    graph.node("lookup", lookup, then=lambda s: ["policy", "history"] if s["details"] else "ask")
    graph.node("policy", policy, then="decide")
    graph.node("history", history, then="decide")
    graph.node(
        "decide", decide, then=lambda s: "refund" if s["decision"] == "approved" else "approve"
    )
    graph.node(
        "approve", approve, then=lambda s: "refund" if s["decision"] == "approved" else "write"
    )
    graph.node("refund", refund, then="write")
    graph.node("write", write, then="check")
    graph.node(
        "check", check, then=lambda s: "write" if s["problem"] and s["drafts"] < MAX_DRAFTS else END
    )
    graph.node("ask", ask, then=END)
    return graph


# endregion


#: Every arrow the edges above can choose, for drawing. A test checks that no run leaves them.
EDGES = (
    ("read", "lookup", ""),
    ("lookup", "policy", "found"),
    ("lookup", "history", "found"),
    ("lookup", "ask", "no order"),
    ("policy", "decide", ""),
    ("history", "decide", ""),
    ("decide", "refund", f"up to {AUTO_LIMIT}"),
    ("decide", "approve", f"above {AUTO_LIMIT}"),
    ("approve", "refund", "yes"),
    ("approve", "write", "no"),
    ("refund", "write", ""),
    ("write", "check", ""),
    ("check", "write", "try again"),
    ("check", END, "ok"),
    ("ask", END, ""),
)
MODEL_NODES = ("read", "write", "ask")


def initial(ticket: str) -> State:
    return {"ticket": TICKETS[ticket], "notes": [], "problem": "", "drafts": 0}


@dataclass(frozen=True)
class Result:
    """One scenario, start to finish."""

    history: list[Checkpoint]
    status: str
    model_calls: int
    paid: list[tuple[str, int]]
    events: list[tuple[int, str]]  # (step it happened after, what happened)


def run_ticket(ticket: str, answer: str | None = None) -> Result:
    """Run a ticket. If the graph pauses and there is an answer, give it and continue."""
    llm, payments = scripted_model(), Payments()
    graph = build(llm, payments)
    history = graph.begin(initial(ticket))
    status, events = graph.run(history), []
    if status == "paused":
        events.append((history[-1].step, "paused"))
        if answer is not None:
            history = edit(history, history[-1].step, answer=answer)
            status = graph.run(history)
    return Result(history, status, len(llm.calls), payments.paid, events)


# region: crash
def run_with_crash(*, resume: bool, use_keys: bool = True) -> Result:
    """The payment service pays and then loses the connection. Resume, or start again?"""
    llm, payments = scripted_model(), Payments(drop_first_reply=True, use_keys=use_keys)
    graph = build(llm, payments)
    history = graph.begin(initial("lamp"))
    try:
        graph.run(history)
    except PaymentError:
        events = [(history[-1].step, "crashed")]
    if not resume:
        history = graph.begin(initial("lamp"))  # forget everything and begin at the top
    status = graph.run(history)  # `refund` runs again: its step was never saved
    return Result(history, status, len(llm.calls), payments.paid, events)


# endregion


def main() -> None:
    for title, result in {
        "lamp, 30 euros": run_ticket("lamp"),
        "chair, 180 euros, person says yes": run_ticket("chair", "yes"),
        "chair, 180 euros, person says no": run_ticket("chair", "no"),
        "no order number": run_ticket("no_order"),
    }.items():
        path = " > ".join("+".join(c.ran) for c in result.history if c.ran)
        print(f"{title}\n  {path}\n  {result.model_calls} model calls, paid {result.paid}")
        print(f"  {result.history[-1].state['draft']}\n")
    print("payment service pays, then the connection drops")
    for title, kwargs in {
        "start again, with key": {"resume": False},
        "resume, with key": {"resume": True},
        "resume, no key": {"resume": True, "use_keys": False},
    }.items():
        r = run_with_crash(**kwargs)
        print(f"  {title:<22} {r.model_calls} model calls, refunds paid: {len(r.paid)}")


if __name__ == "__main__":
    main()
