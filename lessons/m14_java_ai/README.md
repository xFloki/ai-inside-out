# Module 14: AI for Java programmers

The same ideas from the JVM: calling models, RAG, tools, agents and local inference in Java. Each lesson has runnable code here and an interactive page on the site.

| Lesson | You will understand | Page |
| --- | --- | --- |
| [l01_calling_models](l01_calling_models/) | A model API is an HTTP call with a list of messages: build it with java.net.http, stream the answer, then use an SDK. | [Calling a model from Java](https://xfloki.github.io/ai-inside-out/java-ai/calling-models/) |
| [l02_embeddings_and_rag](l02_embeddings_and_rag/) | Vectors, cosine similarity and retrieval in plain Java, then with the libraries Java teams use. | [Embeddings and RAG in Java](https://xfloki.github.io/ai-inside-out/java-ai/embeddings-and-rag/) |
| [l03_tools_and_agents](l03_tools_and_agents/) | Tool calling as a loop of typed messages: records for arguments, a registry of tools and an agent loop. | [Tools and agents in Java](https://xfloki.github.io/ai-inside-out/java-ai/tools-and-agents/) |
| [l04_mcp_server](l04_mcp_server/) | What an MCP server is on the wire, and how to expose Java code as tools an MCP client can call. | [An MCP server in Java](https://xfloki.github.io/ai-inside-out/java-ai/mcp-server/) |
| [l05_local_inference](l05_local_inference/) | Running a small model inside the JVM: tensors, a forward pass and what a runtime does for you. | [A model inside the JVM](https://xfloki.github.io/ai-inside-out/java-ai/local-inference/) |

The ideas of modules 5 to 8 again, for people who work in Java: first with nothing but the JDK, then
with the libraries Java teams use. The Python lessons explain the ideas in more depth. These show what
they look like on the JVM.

```bash
mvn -f lessons/m14_java_ai/pom.xml test      # every test of the module (JDK 21, Maven 3.9)
```
