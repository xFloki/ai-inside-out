package aiinsideout.m14_java_ai.l04_mcp_server;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.PrintStream;

/**
 * An MCP server from scratch, for protocol revision 2026-07-28 over stdio: one JSON-RPC message per
 * line in, one per line out. It offers tools and nothing else.
 */
public final class McpServer {
  static final String VERSION = "2026-07-28";
  static final String META = "io.modelcontextprotocol/";

  static final int PARSE_ERROR = -32700;
  static final int INVALID_REQUEST = -32600;
  static final int METHOD_NOT_FOUND = -32601;
  static final int INVALID_PARAMS = -32602;
  static final int UNSUPPORTED_VERSION = -32022;

  private static final System.Logger LOG = System.getLogger(McpServer.class.getName());
  private static final ObjectMapper JSON =
      new ObjectMapper().enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

  /** The request itself is wrong. It becomes a JSON-RPC error, for the client program to handle. */
  static final class RpcError extends Exception {
    private static final long serialVersionUID = 1L;
    final int code;
    final transient ObjectNode data;

    RpcError(int code, String message) {
      this(code, message, null);
    }

    RpcError(int code, String message, ObjectNode data) {
      super(message);
      this.code = code;
      this.data = data;
    }
  }

  private final JavaTools tools;

  public McpServer(JavaTools tools) {
    this.tools = tools;
  }

  // region: serve
  /** Reads a line, answers with a line, until the client closes the stream. */
  public void serve(BufferedReader in, PrintStream out) throws IOException {
    for (String line = in.readLine(); line != null; line = in.readLine()) {
      ObjectNode reply = answer(line);
      if (reply != null) {
        out.print(JSON.writeValueAsString(reply) + "\n");
        out.flush();
      }
    }
  }

  // endregion

  // region: answer
  /** One message in, one out. A notification has no id and gets no answer. */
  ObjectNode answer(String line) {
    ObjectNode reply = JSON.createObjectNode().put("jsonrpc", "2.0").putNull("id");
    try {
      JsonNode message = parse(line);
      if (!message.has("id")) {
        return null;
      }
      reply.set("id", message.get("id"));
      reply.set("result", result(message.path("method").asText(), message.path("params")));
    } catch (RpcError e) {
      ObjectNode error = reply.putObject("error").put("code", e.code).put("message", e.getMessage());
      if (e.data != null) {
        error.set("data", e.data);
      }
    }
    return reply;
  }

  // endregion

  // region: result
  private ObjectNode result(String method, JsonNode params) throws RpcError {
    ObjectNode result =
        switch (method) {
          case "server/discover" -> discover(params);
          case "tools/list" -> listTools(params);
          case "tools/call" -> callTool(params);
          default -> throw new RpcError(METHOD_NOT_FOUND, "Method not found: " + method);
        };
    result.put("resultType", "complete");
    ObjectNode me = result.putObject("_meta").putObject(META + "serverInfo");
    me.put("name", "auction-house").put("version", "1.0.0");
    return result;
  }

  // endregion

  // region: call-tool
  private ObjectNode callTool(JsonNode params) throws RpcError {
    checkMeta(params);
    String name = params.path("name").asText();
    if (!tools.has(name)) {
      throw new RpcError(INVALID_PARAMS, "Unknown tool: " + name);
    }
    try {
      JsonNode value = tools.call(name, params.path("arguments"));
      ObjectNode result = text(value.toString(), false);
      result.set("structuredContent", value);
      return result;
    } catch (ToolError e) {
      return text(e.getMessage(), true); // for the model, which can try again
    } catch (RuntimeException e) {
      LOG.log(System.Logger.Level.ERROR, "A tool failed", e); // for you
      return text("The tool failed. Its log has the details.", true);
    }
  }

  private static ObjectNode text(String text, boolean isError) {
    ObjectNode result = JSON.createObjectNode();
    result.putArray("content").addObject().put("type", "text").put("text", text);
    return result.put("isError", isError);
  }

  // endregion

  private ObjectNode discover(JsonNode params) throws RpcError {
    checkMeta(params);
    ObjectNode result = JSON.createObjectNode();
    result.putArray("supportedVersions").add(VERSION);
    result.putObject("capabilities").putObject("tools");
    return cacheable(result);
  }

  private ObjectNode listTools(JsonNode params) throws RpcError {
    checkMeta(params);
    ObjectNode result = JSON.createObjectNode();
    result.putArray("tools").addAll(tools.describeAll());
    return cacheable(result);
  }

  private static ObjectNode cacheable(ObjectNode result) {
    return result.put("ttlMs", 300_000).put("cacheScope", "public");
  }

  /** The protocol is stateless, so every request says which revision it speaks. */
  private static void checkMeta(JsonNode params) throws RpcError {
    JsonNode meta = params.path("_meta");
    if (!meta.has(META + "protocolVersion") || !meta.has(META + "clientCapabilities")) {
      throw new RpcError(
          INVALID_PARAMS, "_meta must carry protocolVersion and clientCapabilities");
    }
    String version = meta.get(META + "protocolVersion").asText();
    if (!version.equals(VERSION)) {
      ObjectNode data = JSON.createObjectNode().put("requested", version);
      data.putArray("supported").add(VERSION);
      throw new RpcError(UNSUPPORTED_VERSION, "Unsupported protocol version", data);
    }
  }

  private static JsonNode parse(String line) throws RpcError {
    try {
      JsonNode message = JSON.readTree(line);
      if (!message.isObject()) {
        throw new RpcError(INVALID_REQUEST, "A message must be one JSON object");
      }
      return message;
    } catch (JsonProcessingException e) {
      throw new RpcError(PARSE_ERROR, "Parse error");
    }
  }
}
