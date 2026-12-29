# Calling a model from Java

> Module 14, AI for Java programmers · lesson 1 · [open the interactive page](https://xfloki.github.io/ai-inside-out/java-ai/calling-models/)

A chat model is an HTTP endpoint: you POST the whole conversation as JSON and get the next message
back. This lesson builds that call with nothing but `java.net.http` and Jackson, keeps a
conversation going by resending the history, reads a streamed reply event by event, and then makes
the same call through the official Anthropic SDK, LangChain4j and Spring AI. A scripted server on
localhost stands in for the model, so everything runs offline and without an API key.

## What is here

| File (under `src/main/java/…/l01_calling_models/`) | What it does |
|---|---|
| `Message.java` | One turn of a conversation: a role and a text |
| `MessagesClient.java` | The from-scratch client: `send` (one POST) and `stream` (server-sent events) |
| `ServerSentEvents.java` | Groups the lines of a streamed body into events |
| `Conversation.java` | Memory: a list in your process that is sent whole on every turn |
| `ApiException.java` | An HTTP error status with the API's error type |
| `WithSdk.java`, `WithLangChain4j.java`, `WithSpringAi.java` | The same calls through the three libraries |
| `JavaTutor.java` | The scripted stand-in for the model: a lookup table that only uses what is in the request |
| `Demo.java` | Prints the three-turn conversation and one streamed reply |
| `Export.java` | Writes the data the page shows to `web/public/data/m14_java_ai/l01_calling_models/` |
| `../../common/…/ScriptedModelServer.java` | The localhost server that speaks the Messages API wire format |

The tests are in `src/test/java`: 21 of them, including the three libraries pointed at the scripted
server and `RetryExerciseTest`, the solution of the page's exercise.

## Run it

You need JDK 21 and Maven 3.9. From the repository root:

```bash
mvn -q -f lessons/m14_java_ai/pom.xml -pl l01_calling_models -am compile exec:java   # demo
mvn -q -f lessons/m14_java_ai/pom.xml -pl l01_calling_models -am compile exec:java \
    -Dexec.mainClass=aiinsideout.m14_java_ai.l01_calling_models.Export               # regenerate the page's data
mvn -q -f lessons/m14_java_ai/pom.xml -pl l01_calling_models -am test                # tests
```

The first run downloads the libraries from Maven Central. The demo prints (the port changes):

```text
No ANTHROPIC_API_KEY: talking to the scripted server at http://127.0.0.1:36043

you    > What is a virtual thread?
model  > A virtual thread is a lightweight thread that the JVM schedules onto a small pool of operating-system threads, so one program can run millions of them.
you    > Which Java version made them final?
model  > Java 21 made virtual threads a final feature, through JEP 444.
you    > Show me one line that starts one.
model  > Thread.ofVirtual().start(() -> System.out.println("hello"));

stream > [A ][virtual ][thread ][is ][a ][lightweight ][thread ][that ][the ][JVM ][schedules ][onto ][a ][small ][pool ][of ][operating-system ][threads, ][so ][one ][program ][can ][run ][millions ][of ][them.]
         stop_reason=end_turn, Usage[inputTokens=22, outputTokens=38]
Requests sent: 4
```

To send the same requests to the real API, set `ANTHROPIC_API_KEY` first. The demo then calls
`claude-opus-5-6` at `api.anthropic.com`, and the answers are the model's own.

## How it works

`MessagesClient.send` builds one `POST /v1/messages` with three headers (`content-type`,
`authorization`, `anthropic-version`) and a JSON body made from a record: `model`, `max_tokens`,
`system` and `messages`. The response is parsed into another record: a list of content blocks, a
`stop_reason` and the token usage. Nothing in the request refers to an earlier request, because
the API keeps no state. `Conversation.say` is where the memory lives: it appends your message to a
list, sends the entire list, and appends the reply. In the lesson's conversation the three
requests carry 1, 3 and 5 messages and cost 22, 68 and 92 input tokens (the scripted server
estimates one token per four characters). The total input over $n$ turns grows roughly as

$$
\sum_{k=1}^{n} (2k - 1) = n^2 \text{ messages sent.}
$$

`MessagesClient.stream` sends the same body with `"stream": true` and reads the response as lines.
`ServerSentEvents.parse` groups them into events; each `content_block_delta` carries a piece of
text, and `message_delta` near the end carries the stop reason and the output token count.

The three library classes do the same thing with less code. The tests prove it by pointing each
library at `ScriptedModelServer` and reading the request body the server received.

Versions used, as published on Maven Central on 2026-12-29: `anthropic-java` 3.27.0, LangChain4j
1.25.1, Spring AI 2.1.1. They are set in `lessons/m14_java_ai/pom.xml`.

## Go deeper

- Anthropic, _Messages_, Claude API reference: <https://platform.claude.com/docs/en/api/messages>
- Anthropic, _anthropic-sdk-java_: <https://github.com/anthropics/anthropic-sdk-java>
- LangChain4j, _AI Services_: <https://docs.langchain4j.dev/tutorials/ai-services>
- Spring, _Chat Client API_, Spring AI reference 2.1.1: <https://docs.spring.io/spring-ai/reference/api/chatclient.html>
- WHATWG, _HTML Standard_, section 9.2, "Server-sent events": <https://html.spec.whatwg.org/multipage/server-sent-events.html>
