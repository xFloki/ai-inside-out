package aiinsideout.m14_java_ai.l04_mcp_server;

import dev.langchain4j.agent.tool.ToolExecutionRequest;
import dev.langchain4j.mcp.client.DefaultMcpClient;
import dev.langchain4j.mcp.client.McpClient;
import dev.langchain4j.mcp.client.transport.stdio.StdioMcpTransport;
import dev.langchain4j.service.tool.ToolExecutionResult;
import java.util.List;

/** LangChain4j as the client ({@code langchain4j-mcp}). It knows nothing about our server. */
public final class WithLangChain4j {
  private WithLangChain4j() {}

  // region: langchain4j
  static McpClient connect(List<String> command) {
    return DefaultMcpClient.builder()
        .key("auction-house")
        .transport(StdioMcpTransport.builder().command(command).build())
        .build();
  }

  static ToolExecutionResult call(McpClient client, String tool, String argumentsAsJson) {
    return client.executeTool(
        ToolExecutionRequest.builder().name(tool).arguments(argumentsAsJson).build());
  }
  // endregion
}
