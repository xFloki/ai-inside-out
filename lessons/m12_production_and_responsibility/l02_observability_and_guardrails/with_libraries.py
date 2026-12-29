"""The same model span with OpenTelemetry, the open standard for traces.

The attribute names come from its conventions for generative AI. Without a configured
exporter, OpenTelemetry's calls do nothing, so instrumented code runs anywhere.
"""

from __future__ import annotations

from lessons.common.llm import LLM, Message


# region: otel
def traced_chat(llm: LLM, messages: list[Message], tracer=None):
    """One model call, in names every tracing tool can read."""
    if tracer is None:
        from opentelemetry import trace

        tracer = trace.get_tracer("ember-hollow.support")
    with tracer.start_as_current_span(f"chat {llm.model}") as span:
        note = span.set_attribute
        note("gen_ai.operation.name", "chat")
        note("gen_ai.request.model", llm.model)
        reply = llm.chat(messages)
        note("gen_ai.usage.input_tokens", reply.usage.input_tokens)
        note("gen_ai.usage.output_tokens", reply.usage.output_tokens)
        return reply


# endregion
