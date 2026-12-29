package aiinsideout.m14_java_ai.l04_mcp_server;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.modelcontextprotocol.client.McpClient;
import io.modelcontextprotocol.client.transport.ServerParameters;
import io.modelcontextprotocol.client.transport.StdioClientTransport;
import io.modelcontextprotocol.json.McpJsonDefaults;
import io.modelcontextprotocol.modern.McpSchema.CallToolResult;
import io.modelcontextprotocol.modern.McpSchema.TextContent;
import io.modelcontextprotocol.modern.client.McpTimeoutException;
import io.modelcontextprotocol.spec.McpError;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.junit.jupiter.api.Test;

/** Each test starts a server in a JVM of its own, as a real client does. */
class InteropTest {
  private static final Duration LONG = Duration.ofSeconds(30);

  private static CallToolResult price(List<String> server, String item, Duration patience) {
    return WithSdkClient.call(
        server, "auctionPrice", Map.of("item", item, "quantity", 2), patience);
  }

  private static String text(CallToolResult result) {
    return ((TextContent) result.content().getFirst()).text();
  }

  @Test
  void theOfficialClientCanCallOurServer() {
    CallToolResult result = price(WithSdkClient.command(Main.class), "ice core", LONG);
    assertEquals(
        Map.of("item", "ice core", "quantity", 2, "gold", 90), result.structuredContent());
  }

  @Test
  void langChain4jFindsAndCallsOurTools() throws Exception {
    var client = WithLangChain4j.connect(WithSdkClient.command(Main.class));
    try {
      assertEquals(
          List.of("auctionPrice", "itemsUpTo"),
          client.listTools().stream().map(tool -> tool.name()).toList());
      var good =
          WithLangChain4j.call(client, "auctionPrice", "{\"item\":\"ice core\",\"quantity\":2}");
      assertTrue(good.resultText().contains("90"), good.resultText());
      // It turns an isError result into an exception with the same text.
      var typo =
          assertThrows(
              RuntimeException.class,
              () ->
                  WithLangChain4j.call(
                      client, "auctionPrice", "{\"item\":\"ice cores\",\"quantity\":2}"));
      assertTrue(typo.getMessage().startsWith("No item called ice cores."), typo.toString());
    } finally {
      client.close();
    }
  }

  @Test
  void theSdkServerGivesTheSameKindOfAnswers() {
    List<String> server = WithSdkClient.command(WithSdkServer.class);
    assertTrue(text(price(server, "ice core", LONG)).contains("gold=90"));
    CallToolResult typo = price(server, "ice cores", LONG);
    assertEquals(true, typo.isError());
    assertTrue(text(typo).startsWith("No item called ice cores."), text(typo));
    CallToolResult overflow =
        WithSdkClient.call(
            server, "auctionPrice", Map.of("item", "ice core", "quantity", 2_000_000_000), LONG);
    assertEquals(true, overflow.isError());
    assertEquals("The tool failed.", text(overflow));
  }

  @Test
  void theSdkServerChecksArgumentsAgainstTheSchemaForUs() {
    CallToolResult result =
        WithSdkClient.call(
            WithSdkClient.command(WithSdkServer.class),
            "auctionPrice",
            Map.of("item", "ice core"),
            LONG);
    assertEquals(true, result.isError());
    assertTrue(text(result).contains("quantity"), text(result));
  }

  @Test
  void thisClientSkipsAPrintedLineButLosesAnAnswerGluedToOne() {
    CallToolResult result =
        price(WithSdkClient.command(ChattyMain.class, "println"), "ice core", LONG);
    assertEquals(false, result.isError());
    List<String> glued = WithSdkClient.command(ChattyMain.class, "print");
    assertThrows(
        McpTimeoutException.class, () -> price(glued, "ice core", Duration.ofSeconds(4)));
  }

  @Test
  void aClientOfAnOlderRevisionCannotConnect() {
    for (Class<?> main : List.of(Main.class, WithSdkServer.class)) {
      List<String> command = WithSdkClient.command(main);
      var process =
          new ServerParameters.Builder(command.getFirst())
              .args(command.subList(1, command.size()))
              .build();
      var transport = new StdioClientTransport(process, McpJsonDefaults.getMapper());
      try (var client = McpClient.sync(transport).initializationTimeout(LONG).build()) {
        RuntimeException e = assertThrows(RuntimeException.class, client::initialize);
        assertTrue(e.getCause() instanceof McpError, e.toString());
      }
    }
  }

  /** The page's data is recorded inside one JVM. This is the same exchange with a real process. */
  @Test
  void theRecordingIsWhatARealProcessWrites() throws Exception {
    String input =
        Messages.all().stream().map(message -> message.line() + "\n").collect(Collectors.joining());
    for (String mode : Export.MODES) {
      var recorded = new StringBuilder();
      for (Messages.Message message : Messages.all()) {
        recorded.append(Export.record(mode, message.line()).wire());
      }
      Process process =
          new ProcessBuilder(WithSdkClient.command(ChattyMain.class, mode))
              .redirectError(ProcessBuilder.Redirect.DISCARD)
              .start();
      try (var toServer = process.getOutputStream()) {
        toServer.write(input.getBytes(StandardCharsets.UTF_8));
      }
      String wire =
          new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
      assertEquals(recorded.toString(), wire, mode);
      assertEquals(0, process.waitFor());
    }
  }
}
