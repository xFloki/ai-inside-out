package aiinsideout.m14_java_ai.l04_mcp_server;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.List;

/** The lines a client could send. The demo, the tests and the page's data all use these. */
final class Messages {
  private static final ObjectMapper JSON = new ObjectMapper();

  record Message(String name, String line) {}

  private Messages() {}

  static List<Message> all() {
    return List.of(
        new Message("list", request(1, "tools/list", params(McpServer.VERSION))),
        new Message("call", call(2, "auctionPrice", "ice core", 2)),
        new Message("typo", call(3, "auctionPrice", "ice cores", 2)),
        new Message("overflow", call(4, "auctionPrice", "ice core", 2_000_000_000)),
        new Message("hidden", call(5, "closeForMaintenance", null, 0)),
        new Message("old-client", request(6, "initialize", JSON.createObjectNode())),
        new Message("notification", notification()),
        new Message("not-json", "hello?"));
  }

  static String request(int id, String method, ObjectNode params) {
    ObjectNode message = JSON.createObjectNode().put("jsonrpc", "2.0").put("id", id);
    message.put("method", method).set("params", params);
    return message.toString();
  }

  static String call(int id, String tool, String item, int quantity) {
    ObjectNode params = params(McpServer.VERSION).put("name", tool);
    ObjectNode arguments = params.putObject("arguments");
    if (item != null) {
      arguments.put("item", item).put("quantity", quantity);
    }
    return request(id, "tools/call", params);
  }

  static ObjectNode params(String version) {
    ObjectNode params = JSON.createObjectNode();
    ObjectNode meta = params.putObject("_meta").put(McpServer.META + "protocolVersion", version);
    meta.putObject(McpServer.META + "clientCapabilities");
    return params;
  }

  private static String notification() {
    ObjectNode message = JSON.createObjectNode().put("jsonrpc", "2.0");
    message.put("method", "notifications/cancelled").putObject("params").put("requestId", 2);
    return message.toString();
  }
}
