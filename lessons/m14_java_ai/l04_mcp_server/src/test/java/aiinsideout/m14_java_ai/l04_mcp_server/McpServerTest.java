package aiinsideout.m14_java_ai.l04_mcp_server;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.Test;

class McpServerTest {
  private final McpServer server = new McpServer(new JavaTools(new AuctionHouse()));

  private JsonNode call(String item, int quantity) {
    return server.answer(Messages.call(7, "auctionPrice", item, quantity));
  }

  @Test
  void aCallAnswersWithTheSameIdAndTheValueTwice() {
    JsonNode reply = call("ice core", 2);
    assertEquals(7, reply.path("id").asInt());
    JsonNode result = reply.path("result");
    assertEquals(90, result.path("structuredContent").path("gold").asInt());
    assertEquals(
        "{\"item\":\"ice core\",\"quantity\":2,\"gold\":90}",
        result.path("content").path(0).path("text").asText());
    assertFalse(result.path("isError").asBoolean());
    assertEquals("complete", result.path("resultType").asText());
  }

  @Test
  void aToolErrorIsAResultTheModelCanRead() {
    JsonNode reply = call("ice cores", 2);
    assertFalse(reply.has("error"));
    assertTrue(reply.path("result").path("isError").asBoolean());
    assertEquals(
        "No item called ice cores. Items: ice core, iron bar, oak log.",
        reply.path("result").path("content").path(0).path("text").asText());
  }

  @Test
  void anInternalFailureDoesNotLeakItsDetails() {
    JsonNode result = call("ice core", 2_000_000_000).path("result");
    assertTrue(result.path("isError").asBoolean());
    assertFalse(result.toString().contains("overflow"), result.toString());
  }

  public static final class Broken {
    public record Order(String item) {
      public int getTotal() {
        throw new IllegalStateException("secret table name");
      }
    }

    @Expose("Fails while its result becomes JSON")
    public Order order() {
      return new Order("oak log");
    }
  }

  @Test
  void aResultThatCannotBecomeJsonDoesNotStopTheServer() {
    var broken = new McpServer(new JavaTools(new Broken()));
    JsonNode result = broken.answer(Messages.call(1, "order", "", 0)).path("result");
    assertTrue(result.path("isError").asBoolean());
    assertFalse(result.toString().contains("secret"), result.toString());
  }

  @Test
  void wrongRequestsAreProtocolErrors() {
    assertEquals(McpServer.PARSE_ERROR, code("hello?"));
    assertEquals(McpServer.PARSE_ERROR, code("{} and more"));
    assertEquals(McpServer.INVALID_REQUEST, code("[]"));
    assertEquals(McpServer.INVALID_REQUEST, code(""));
    assertEquals(
        McpServer.METHOD_NOT_FOUND, code(Messages.request(1, "prompts/list", Messages.params(""))));
    assertEquals(
        McpServer.INVALID_PARAMS, code(Messages.call(1, "closeForMaintenance", null, 0)));
    assertEquals(
        McpServer.INVALID_PARAMS, code("{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}"));
  }

  @Test
  void anotherRevisionIsRefusedWithTheOneWeSpeak() {
    String line = Messages.request(1, "tools/list", Messages.params("2025-11-25"));
    JsonNode error = server.answer(line).path("error");
    assertEquals(McpServer.UNSUPPORTED_VERSION, error.path("code").asInt());
    assertEquals("[\"2026-07-28\"]", error.path("data").path("supported").toString());
  }

  @Test
  void aNotificationGetsNoAnswer() {
    assertNull(server.answer("{\"jsonrpc\":\"2.0\",\"method\":\"notifications/cancelled\"}"));
  }

  private int code(String line) {
    return server.answer(line).path("error").path("code").asInt();
  }
}
