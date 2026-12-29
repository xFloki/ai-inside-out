# Tools and agents in Java

> Module 14, AI for Java programmers · lesson 3 · [open the interactive page](https://xfloki.github.io/ai-inside-out/java-ai/tools-and-agents/)

Tool calling as a loop of typed messages: records for arguments, a registry of tools and an agent loop.

![An agent answers one question: the model asks for a recipe, then for two counts at once, then for a price, and the conversation grows with every call and result](../../../web/public/media/m14_java_ai/l03_tools_and_agents/agent-loop.gif)

## What is here

| File | What it does |
|---|---|
| `src/main/java/…/Schemas.java`, `Describe.java` | A record's components become a JSON Schema |
| `src/main/java/…/Tool.java` | Name, description, argument record and code; turns JSON into the record and explains what does not fit |
| `src/main/java/…/Toolbox.java` | Finds a tool by name and runs it; a failure becomes a result the model can read |
| `src/main/java/…/Agent.java` | The loop: ask, run the calls on virtual threads, add the results, repeat, up to a limit |
| `src/main/java/…/Game.java` | The invented game: a recipe, two bags, an auction house and three tools |
| `src/main/java/…/GameMaster.java` | The scripted stand-in for the model |
| `src/main/java/…/WithLangChain4j.java`, `WithSpringAi.java` | The same agent with each library |
| `src/main/java/…/Demo.java` | Prints every message of two runs |
| `src/main/java/…/Export.java` | Writes the data the page shows to `web/public/data/m14_java_ai/l03_tools_and_agents/` |
| `src/test/java/…` | Schemas, bad arguments, parallel calls, the step limit, both libraries, the page's data and the exercise |

## Run it

You need JDK 21 and Maven 3.9. From the repository root:

```bash
mvn -q -f lessons/m14_java_ai/pom.xml -pl l03_tools_and_agents -am compile exec:java                                              # demo
mvn -q -f lessons/m14_java_ai/pom.xml -pl l03_tools_and_agents -am compile exec:java -Dexec.mainClass=aiinsideout.m14_java_ai.l03_tools_and_agents.Export     # regenerate the page's data
mvn -q -f lessons/m14_java_ai/pom.xml -pl l03_tools_and_agents -am test                                                           # tests
```

Expected output of the demo:

```text
you    How much gold does Ada still need for a Frostblade?
model  find_recipe {"item":"Frostblade"}
tool   {"item":"Frostblade","needs":{"ice core":2,"iron bar":3}}
model  count_item {"player":"Ada","item":"ice core"}
model  count_item {"player":"Ada","item":"iron bar"}
tool   {"player":"Ada","item":"ice core","count":0}
tool   {"player":"Ada","item":"iron bar","count":5}
model  auction_price {"item":"ice core","quantity":2}
tool   {"item":"ice core","quantity":2,"gold":90}
model  90 gold. Ada has the iron bars, but needs 2 ice cores.

you    What do two ice cores cost?
model  auction_price {"item":"Ice Cores","quantity":2}
error  No item called Ice Cores. Items: ice core, iron bar, oak log.
model  auction_price {"item":"ice core","quantity":2}
tool   {"item":"ice core","quantity":2,"gold":90}
model  Two ice cores cost 90 gold today.
```

## How it works

Each request to the model lists the tools: a name, a description and a JSON Schema. `Schemas.of`
builds the schema from the components of a record, so the Java type is the only definition of the
arguments.

When the reply stops with `tool_use`, `Agent.run` takes every `tool_use` block, finds the tool by
name, turns the input into the record and calls the function. The calls of one reply run on virtual
threads. The reply goes into the conversation unchanged, followed by one user message with a
`tool_result` for each call, paired by id. The next request sends all of it again. A finished
reply without a call is the answer. After `maxSteps` requests without one, the agent throws.

No exception of a tool leaves `Toolbox.run`. A `ToolError` carries a sentence for the model and becomes an
error result ("No item called Ice Cores. Items: …"), which the model can correct. Any other
exception is logged, and the model gets a fixed sentence.

The demo and the tests need no key and no network: `ScriptedModelServer` speaks the wire format of
the Messages API, and `GameMaster` decides the replies by rules written by hand. LangChain4j and
Spring AI run against the same server and ask for the same tool calls in four requests.

## Go deeper

- Anthropic, [*Tool use with Claude*](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), documentation.
- LangChain4j, [*Tools*](https://docs.langchain4j.dev/tutorials/tools/), documentation.
- Spring, [*Tool Call Confirmation*](https://docs.spring.io/spring-ai/reference/tools/confirmation.html), Spring AI reference.
- Anthropic, [_Parallel tool use_](https://platform.claude.com/docs/en/agents-and-tools/tool-use/parallel-tool-use), documentation. Why all results belong in one message.
