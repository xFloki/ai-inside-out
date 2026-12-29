# An MCP server in Java

> Module 14, AI for Java programmers · lesson 4 · [open the interactive page](https://xfloki.github.io/ai-inside-out/java-ai/mcp-server/)

What an MCP server is on the wire, and how to expose Java code as tools an MCP client can call.

## What is here

| File | What it does |
|---|---|
| `src/main/java/…/AuctionHouse.java`, `Expose.java` | An ordinary class of an invented game, and the annotation that marks what clients may call |
| `src/main/java/…/JavaTools.java` | Finds the marked methods, describes them as JSON Schema and calls them |
| `src/main/java/…/McpServer.java`, `Main.java` | The server: one JSON-RPC message per line in, one per line out |
| `src/main/java/…/ChattyMain.java` | The same server with a leftover print in a tool |
| `src/main/java/…/WithSdkServer.java`, `WithSdkClient.java`, `WithLangChain4j.java` | A server and two clients made with libraries |
| `src/main/java/…/Demo.java` | Sends eight messages by hand, then lets the SDK's client start the server |
| `src/main/java/…/Export.java` | Writes the data the page shows to `web/public/data/m14_java_ai/l04_mcp_server/` |
| `src/test/java/…` | The protocol, the schemas, both clients against a real child process, the page's data and the exercise |

## Run it

You need JDK 21 and Maven 3.9. From the repository root:

```bash
mvn -q -f lessons/m14_java_ai/pom.xml -pl l04_mcp_server -am compile exec:java                                              # demo
mvn -q -f lessons/m14_java_ai/pom.xml -pl l04_mcp_server -am compile exec:java -Dexec.mainClass=aiinsideout.m14_java_ai.l04_mcp_server.Export     # regenerate the page's data
mvn -q -f lessons/m14_java_ai/pom.xml -pl l04_mcp_server -am test                                                           # tests
```

Expected output of the demo, shortened. The stack trace in between is the log of a tool that fails on purpose:

```text
client: {"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"_meta":{…},"name":"closeForMaintenance","arguments":{}}}
server: {"jsonrpc":"2.0","id":5,"error":{"code":-32602,"message":"Unknown tool: closeForMaintenance"}}
…
client: hello?
server: {"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}

The official SDK's client got: {item=ice core, quantity=2, gold=90}
```

## How it works

`JavaTools` looks for public methods with `@Expose`. For each one it builds an entry with the
method's name, the description and a JSON Schema made from the parameters. The module is compiled
with `-parameters`, so the schema has the real names of the parameters.

`McpServer.serve` reads one line at a time and writes at most one line back. A request gets a
`result` or an `error` with the same `id`; a notification gets nothing. The server knows three
methods of MCP revision 2026-07-28: `server/discover`, `tools/list` and `tools/call`. The revision
is stateless, so every request brings the protocol version in `_meta`, and the server checks it.

Failures go to whoever can fix them. A `ToolError` becomes a result with `isError: true`, and its
text is for the model. An unknown tool or a broken line becomes a JSON-RPC error, for the client
program. Any other exception goes to the log, and the client gets a fixed sentence.

Standard output is the connection. `Main` keeps it for the server and points `System.out` at
standard error, so that a `println` in a tool ends up in the log. `ChattyMain` shows what happens
without that: the SDK's client skips a printed line, but it loses an answer that shares its line
with a print, and waits until its time limit.

The tests start the servers as child processes, on this machine and without a network, and call
them with the official Java SDK 2.2.1 and LangChain4j 1.25.1.

## Go deeper

- Model Context Protocol, [*stdio transport*](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio), specification, revision 2026-07-28.
- LangChain4j, [*Model Context Protocol*](https://docs.langchain4j.dev/tutorials/mcp), documentation.
- Spring, [*MCP 2026-07-28 ("Modern") Servers*](https://docs.spring.io/spring-ai/reference/mcp/server/modern.html), Spring AI reference.
