package aiinsideout.m14_java_ai.l04_mcp_server;

import io.modelcontextprotocol.json.McpJsonDefaults;
import io.modelcontextprotocol.modern.McpSchema.CallToolOutcome;
import io.modelcontextprotocol.modern.McpSchema.CallToolRequest;
import io.modelcontextprotocol.modern.McpSchema.CallToolResult;
import io.modelcontextprotocol.modern.McpSchema.Implementation;
import io.modelcontextprotocol.modern.McpSchema.TextContent;
import io.modelcontextprotocol.modern.McpSchema.Tool;
import io.modelcontextprotocol.modern.server.McpRequestContext;
import io.modelcontextprotocol.modern.server.McpServer;
import io.modelcontextprotocol.modern.server.McpSyncResponse;
import io.modelcontextprotocol.modern.server.feature.McpSyncTool;
import io.modelcontextprotocol.modern.server.feature.McpSyncToolRepository;
import io.modelcontextprotocol.modern.server.feature.ToolsFeature;
import io.modelcontextprotocol.modern.server.feature.ToolsPage;
import io.modelcontextprotocol.modern.server.transport.StdioMcpTransport;
import java.util.List;

/** One of the same tools behind the official Java SDK, {@code io.modelcontextprotocol.sdk:mcp}. */
public final class WithSdkServer {
  private static final System.Logger LOG = System.getLogger(WithSdkServer.class.getName());

  private static final String PRICE_SCHEMA =
      """
      {"type": "object", "required": ["item", "quantity"], "properties": {
        "item": {"type": "string", "description": "Singular and lower case, for example oak log"},
        "quantity": {"type": "integer", "description": "How many to buy, 1 or more"}}}
      """;

  private WithSdkServer() {}

  public static void main(String[] args) {
    // The SDK reads standard output once, here, so later prints can be sent to the log.
    var transport =
        new StdioMcpTransport(build(), McpJsonDefaults.getMapper(), System.in, System.out);
    System.setOut(System.err);
    transport.start().block();
  }

  // region: sdk-server
  static final AuctionHouse HOUSE = new AuctionHouse();

  static McpServer build() {
    var price =
        Tool.builder("auctionPrice", McpJsonDefaults.getMapper(), PRICE_SCHEMA)
            .description("Today's total price in gold for some units of an item.")
            .build();
    return McpServer.builder()
        .serverInfo(Implementation.builder("auction-house", "1.0.0").build())
        .feature(ToolsFeature.ofSync(new OneTool(McpSyncTool.of(price, WithSdkServer::price))))
        .build();
  }

  private static McpSyncResponse<CallToolOutcome> price(
      McpRequestContext context, CallToolRequest request) {
    var result = CallToolResult.builder();
    try {
      var args = request.arguments();
      var price = HOUSE.auctionPrice((String) args.get("item"), (Integer) args.get("quantity"));
      result.addContent(TextContent.builder(price.toString()).build());
    } catch (ToolError e) {
      result.addContent(TextContent.builder(e.getMessage()).build()).isError(true);
    } catch (RuntimeException e) { // what escapes from here becomes a JSON-RPC error
      LOG.log(System.Logger.Level.ERROR, "A tool failed", e);
      result.addContent(TextContent.builder("The tool failed.").build()).isError(true);
    }
    return McpSyncResponse.result(result.build());
  }

  // endregion

  /** The SDK asks a repository for tools, so that a server can offer different ones per caller. */
  private record OneTool(McpSyncTool tool) implements McpSyncToolRepository {
    @Override
    public ToolsPage list(McpRequestContext context, String cursor) {
      return ToolsPage.of(List.of(tool.definition()));
    }

    @Override
    public McpSyncTool find(McpRequestContext context, String name) {
      return tool.definition().name().equals(name) ? tool : null;
    }
  }
}
