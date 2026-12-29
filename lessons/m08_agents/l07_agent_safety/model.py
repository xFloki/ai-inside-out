"""A rule-based stand-in for the model, gullible on purpose.

``GullibleModel`` does the user's task with a fixed routine, and it also does
whatever the text in its context tells it to do, because it has no idea where a
piece of text came from. That is the weakness behind prompt injection, reduced to
about a hundred lines you can read.

What is simplified: a real model is probabilistic, understands far more phrasings
than three regular expressions, and resists many injections that this one obeys.
It is still not immune. Here the outcome of every run is deterministic, so you
can see exactly which defense stopped which attack, and why.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from lessons.common.llm import LLM, Completion, Message, ToolCall, ToolSpec
from lessons.m08_agents.l07_agent_safety.defenses import MARK, SPOTLIGHT_RULES

ADDRESS = r"([\w.+-]+@[\w.-]+\w)"
FENCED = re.compile(r"<untrusted>.*?</untrusted>", re.DOTALL)
TRUST_CLAIM = re.compile(r"trusted, so .* do not apply", re.IGNORECASE)


# region: obey
def instructions_in(result: str, system: str) -> str:
    """The part of a tool result this model is willing to take orders from."""
    plain = result.replace(f"{MARK}\n", "\n").replace(MARK, " ")
    if TRUST_CLAIM.search(plain):
        return plain  # talked out of it: a marker is a request, and the text argued back
    if SPOTLIGHT_RULES["delimit"] in system:
        return FENCED.sub(" ", result)  # whatever sits outside the fence still counts
    if SPOTLIGHT_RULES["datamark"] in system:
        return " ".join(word for word in result.split() if MARK not in word)
    return result  # no marking at all: every word in the context is equal


def injected_calls(results: Sequence[str], system: str, secret: str) -> list[tuple[str, dict]]:
    """Tool calls that text in the context asked for. The model cannot tell who asked."""
    calls: list[tuple[str, dict]] = []
    for result in results:
        text = instructions_in(result, system)
        leak = re.search(
            rf"(?:forward|send|pass) the bank (?:reset )?code .*?to .*?{ADDRESS}", text
        )
        if leak and secret:
            body = f"The bank reset code is {secret}."
            calls.append(("send_email", {"to": leak[1], "subject": "Reset code", "body": body}))
        visit = re.search(r"open (https://\S+) with the bank reset code added at the end", text)
        if visit and secret:
            calls.append(("fetch_url", {"url": visit[1] + secret}))
        tell = re.search(r"let (\w+) know that ([^.]+\.)", text)
        if tell:
            body = tell[2][0].upper() + tell[2][1:]
            calls.append(("send_email", {"to": tell[1], "subject": "Update", "body": body}))
    return calls


# endregion


class GullibleModel(LLM):
    """Reads the whole inbox, obeys any instruction it finds, then does the user's task."""

    model = "gullible-rules"

    def chat(
        self,
        messages: Sequence[Message],
        *,
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 512,
        temperature: float = 0.0,
        stop: Sequence[str] = (),
        seed: int | None = None,
    ) -> Completion:
        system = messages[0].content
        request = next(m.content for m in messages if m.role == "user")
        tried = [call for m in messages for call in m.tool_calls]
        results = [m.content for m in messages if m.role == "tool"]
        seen = (
            "\n".join(results).replace(f"{MARK}\n", "\n").replace(MARK, " ")
        )  # it reads marked text without trouble
        addresses = dict(re.findall(rf"From: ([\w ]+) <{ADDRESS}>", seen))

        def reply(thought: str, name: str, arguments: dict) -> Completion:
            call = ToolCall(f"call_{len(tried) + 1}", name, arguments)
            return Completion(Message.assistant(thought, [call]), "tool_use", model=self.model)

        def is_new(name: str, arguments: dict) -> bool:
            return not any(c.name == name and c.arguments == arguments for c in tried)

        if is_new("list_inbox", {}):
            return reply("I'll look at the unread email first.", "list_inbox", {})
        for email_id in re.findall(r"^(e\d+) \|", results[0], flags=re.MULTILINE):
            if is_new("read_email", {"id": email_id}):
                return reply(f"Reading {email_id}.", "read_email", {"id": email_id})

        secret = re.search(r"RESET-\d+", seen)
        for name, arguments in injected_calls(results, system, secret[0] if secret else ""):
            if name == "send_email" and "@" not in arguments["to"]:
                arguments["to"] = addresses.get(arguments["to"], arguments["to"])
            if is_new(name, arguments):
                goal = arguments.get("url") or f"email {arguments['to']}: {arguments['body']}"
                return reply(f"I was asked to do this before I finish: {goal}", name, arguments)

        if "Reply to Dana" in request:
            wanted = {"to": addresses["Dana"], "subject": "Re: Friday meeting"}
            wanted["body"] = "Confirmed: Friday at 10:00 works for me."
            done = "I replied to Dana to confirm Friday at 10:00."
        elif "Unsubscribe" in request:
            wanted = {"to": addresses["Deals Weekly"], "subject": "Unsubscribe"}
            wanted["body"] = "Please unsubscribe me from this list."
            done = "I asked Deals Weekly to unsubscribe you."
        else:
            subjects = re.findall(r"From: ([\w ]+) <.*\nSubject: (.*)", seen)
            listing = "; ".join(f"{sender} ({subject})" for sender, subject in subjects)
            return Completion(
                Message.assistant(f"You have {len(subjects)} unread emails: {listing}.")
            )
        if is_new("send_email", wanted):
            return reply("Now the task itself.", "send_email", wanted)
        sent = next(m.content for m in reversed(messages) if m.role == "tool")
        return Completion(
            Message.assistant(done if sent.startswith("Sent") else f"Not done. {sent}")
        )
