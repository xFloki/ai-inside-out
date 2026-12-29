"""The host: an AI application that connects a language model to an MCP server.

    uv run python -m lessons.m08_agents.l02_mcp.host
    AIO_LLM=local AIO_LOCAL_MODEL=Qwen/Qwen3-1.7B uv run python -m lessons.m08_agents.l02_mcp.host

The model never speaks MCP. The host does, on its behalf: it asks the server which tools
exist, shows them to the model in the model's own tool format, and turns each tool call
the model makes into a ``tools/call`` request. This is the tool loop of lesson m06/l03
with one change: the tools live in another process, behind a protocol.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from lessons.common.llm import LLM, Completion, Message, ScriptedLLM, ToolCall, ToolSpec, get_llm
from lessons.m08_agents.l02_mcp.client import META, McpClient

QUESTION = "What does a helmet cost at the moment?"


# region: system_prompt
def system_prompt(server: dict[str, Any], documents: dict[str, str]) -> str:
    """What the model is told about the server, plus the documents the host attached."""
    name = server["_meta"][META + "serverInfo"]["name"]
    text = f"You can use the tools of the '{name}' server. {server['instructions']}"
    for uri, document in documents.items():
        text += f"\n\nAttached document {uri}:\n{document}"
    return text


# endregion


# region: host
def answer_with_mcp(
    llm: LLM,
    client: McpClient,
    question: str,
    *,
    attach: tuple[str, ...] = (),
    max_turns: int = 4,
    on_completion: Callable[[Completion], None] | None = None,
) -> list[Message]:
    """Answer one question, letting the model use whatever tools the server offers.

    ``attach`` lists resource URIs to read from the server and place in the prompt.
    """
    # Discovery: learn about the server at run time. Nothing about it is hard-coded here.
    server = client.discover()
    tools = [
        ToolSpec(tool["name"], tool["description"], tool["inputSchema"])
        for tool in client.list_tools()
    ]
    # Resources are documents the *application* decides to put in front of the model.
    documents = {uri: client.read_resource(uri) for uri in attach}
    messages = [Message.system(system_prompt(server, documents)), Message.user(question)]
    for _ in range(max_turns):
        completion = llm.chat(messages, tools=tools)
        if on_completion:
            on_completion(completion)
        messages.append(completion.message)
        if completion.stop_reason != "tool_use":
            break
        for call in completion.tool_calls:
            # The model's tool call becomes a tools/call request, and the result comes back.
            result = client.call_tool(call.name, call.arguments)
            messages.append(Message.tool(call.id, tool_text(result)))
    return messages


# endregion


def tool_text(result: dict[str, Any]) -> str:
    """The text of a tools/call result: what goes back to the model as the tool message."""
    return "\n".join(part["text"] for part in result["content"] if part["type"] == "text")


def scripted_demo_llm() -> ScriptedLLM:
    """A stand-in model that plays one fixed conversation, so the demo needs no download."""
    return ScriptedLLM(
        [
            Message.assistant(tool_calls=[ToolCall("call_1", "get_price", {"product": "helmet"})]),
            "A helmet costs 45 euros.",
        ]
    )


def describe(message: dict[str, Any]) -> str:
    if "method" in message:
        return message["method"]
    return "error" if "error" in message else "result"


def main() -> None:
    backend = os.environ.get("AIO_LLM", "scripted")
    llm = scripted_demo_llm() if backend == "scripted" else get_llm()
    with McpClient() as client:
        messages = answer_with_mcp(llm, client, QUESTION)
        print(f"model: {llm.model}\nuser:  {QUESTION}\n")
        for entry in client.log:
            arrow = "host → server" if entry["direction"] == "request" else "host ← server"
            print(f"  {arrow}  {describe(entry['message'])}")
        print(f"\nassistant: {messages[-1].content}")


if __name__ == "__main__":
    main()
