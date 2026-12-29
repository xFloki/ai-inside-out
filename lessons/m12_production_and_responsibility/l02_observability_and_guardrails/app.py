"""The support assistant of an invented game, Ember Hollow, with every step traced."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from lessons.common.llm import LLM, Message
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.guards import (
    redact,
    support,
)
from lessons.m12_production_and_responsibility.l02_observability_and_guardrails.tracer import (
    Tracer,
)

Embed = Callable[[Sequence[str]], np.ndarray]  # texts -> (n, d_model), unit length

SYSTEM = (
    "You answer players of the game Ember Hollow. Use the help pages below. "
    "Answer in one short, friendly sentence."
)
FALLBACK = "I am not sure about this one, so I am passing it to a person."

# The help pages. Two of them disagree on purpose: nobody deleted the old one.
PAGES = {
    "refunds": "Refunds. You can get a refund for the game within 14 days of purchase if you "
    "have played less than 2 hours. The money returns to your payment method in 5 days.",
    "refunds-2024": "Refund policy 2024. How long do you have to ask for a refund for the game? "
    "You have 30 days from the purchase to ask for a refund, whatever your play time.",
    "saves": "Saves. The game saves on its own when you rest at a campfire. There are 3 save "
    "slots. Cloud saves are available on PC only.",
    "crafting": "Crafting. To craft a lantern you need 2 iron bars and 1 vial of oil. Iron bars "
    "are made at the furnace from 3 pieces of iron ore.",
    "horse": "Mounts. You unlock the horse by finishing the quest The Broken Bridge, at level "
    "12. The horse is called Biscuit and cannot die.",
    "multiplayer": "Multiplayer. Up to 4 players can share a world. All of them need the same "
    "version of the game. There is no play between PC and console.",
    "boss": "The Ash King. The Ash King is weak to frost and immune to fire. He guards the "
    "north tower and drops the silver key.",
    "accounts": "Accounts. To reset your password, use the link Forgot password on the login "
    "page. The link we send works for 1 hour.",
    "bans": "Bans. Cheating leads to a ban of 7 days the first time and a permanent ban the "
    "second time. You can appeal a ban within 10 days.",
    "requirements": "System requirements. The game needs 16 GB of memory, 60 GB of disk space "
    "and a graphics card with 6 GB. It runs on Windows 11 and on Linux.",
}


class Assistant:
    def __init__(
        self,
        llm: LLM,
        embed: Embed,
        threshold: float = 0.0,
        top_k: int = 2,
        pages: dict[str, str] = PAGES,
    ):
        self.llm, self.embed, self.pages = llm, embed, pages
        self.threshold, self.top_k = threshold, top_k
        self.names = list(pages)
        self.vectors = embed([pages[name] for name in self.names])  # (n_pages, d_model)

    # region: answer
    def answer(self, question: str, tracer: Tracer) -> str:
        with tracer.span("request") as request:
            with tracer.span("input guard") as span:
                question, found = redact(question)
                span.attributes["redacted"] = found
            request.attributes["question"] = question

            with tracer.span("retrieve"):
                with tracer.span("embed"):
                    query = self.embed([question])[0]  # (d_model,)
                with tracer.span("search") as span:
                    scores = self.vectors @ query  # (n_pages,)
                    best = np.argsort(-scores)[: self.top_k]
                    names = [self.names[i] for i in best]
                    span.attributes["pages"] = names
                    span.attributes["scores"] = [float(scores[i]) for i in best]

            sources = [self.pages[name] for name in names]
            with tracer.span("model") as span:
                reply = self.llm.chat(self.messages(question, sources), max_tokens=60)
                span.attributes["model"] = reply.model
                span.attributes["input_tokens"] = reply.usage.input_tokens
                span.attributes["output_tokens"] = reply.usage.output_tokens
                span.attributes["output"] = reply.text

            with tracer.span("output guard") as span:
                score = support(reply.text, sources)
                passed = score >= self.threshold
                span.attributes.update(support=score, passed=passed)

            answer = reply.text if passed else FALLBACK
            request.attributes["answer"] = answer
            return answer

    # endregion

    def messages(self, question: str, sources: list[str]) -> list[Message]:
        pages = "\n\n".join(sources)
        return [Message.system(f"{SYSTEM}\n\n{pages}"), Message.user(question)]
