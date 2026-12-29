package aiinsideout.common;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.io.UncheckedIOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * A stand-in for a hosted chat model, for tests and exports that must run offline.
 *
 * <p>It is a real HTTP server on localhost that speaks the wire format of the Claude Messages API
 * ({@code POST /v1/messages}): the same headers, the same JSON, the same server-sent events when
 * the request says {@code "stream": true}. Only the answers are fake: they come from a {@link
 * Script} instead of a neural network. Because the wire format is real, the same server can sit
 * behind hand-written HTTP code, the official SDK, LangChain4j or Spring AI.
 *
 * <pre>{@code
 * try (var server = ScriptedModelServer.start(request -> Reply.text("Hello from the script."))) {
 *     URI baseUrl = server.baseUrl();          // http://127.0.0.1:<port>
 *     ...                                      // point any client at it
 *     server.exchanges();                      // every request and response, as sent
 * }
 * }</pre>
 *
 * <p>Token counts are an estimate (one token per four characters, rounded up). A real API counts
 * with the model's tokenizer.
 */
public final class ScriptedModelServer implements AutoCloseable {

  /** Decides the model's reply from the parsed request body. */
  @FunctionalInterface
  public interface Script {
    Reply reply(JsonNode request);

    /** Replies in order, one per request, whatever the request says. */
    static Script sequence(Reply... replies) {
      Deque<Reply> queue = new ArrayDeque<>(List.of(replies));
      return request -> {
        synchronized (queue) {
          if (queue.isEmpty()) {
            throw new IllegalStateException("The script has no reply left for this request.");
          }
          return queue.removeFirst();
        }
      };
    }
  }

  /** One block of the assistant's message. */
  public sealed interface Block permits Text, ToolUse {}

  /** A piece of text. */
  public record Text(String text) implements Block {}

  /** A request to call a tool with these arguments. */
  public record ToolUse(String name, Map<String, Object> input) implements Block {}

  /** The assistant's message: its blocks and why it stopped. */
  public record Reply(List<Block> content, String stopReason) {

    /** A plain text answer that ends the turn. */
    public static Reply text(String text) {
      return new Reply(List.of(new Text(text)), "end_turn");
    }

    /** A single tool call. */
    public static Reply toolUse(String name, Map<String, Object> input) {
      return new Reply(List.of(new ToolUse(name, input)), "tool_use");
    }

    /** Several blocks. The stop reason is {@code tool_use} when any block is a tool call. */
    public static Reply of(Block... blocks) {
      boolean callsTool = false;
      for (Block block : blocks) {
        callsTool |= block instanceof ToolUse;
      }
      return new Reply(List.of(blocks), callsTool ? "tool_use" : "end_turn");
    }
  }

  /** One request and the response it got, exactly as they crossed the wire. */
  public record Exchange(
      Map<String, String> requestHeaders,
      String requestBody,
      int status,
      String responseBody,
      boolean streamed) {}

  private record QueuedError(int status, String type, String message) {}

  private static final ObjectMapper JSON = new ObjectMapper();
  private static final Pattern WORD = Pattern.compile("\\S+\\s*");

  private final HttpServer server;
  private final ExecutorService executor;
  private final Script script;
  private final List<Exchange> exchanges = new ArrayList<>();
  private final Deque<QueuedError> errors = new ArrayDeque<>();
  private int messageCount;
  private int toolUseCount;

  private ScriptedModelServer(HttpServer server, ExecutorService executor, Script script) {
    this.server = server;
    this.executor = executor;
    this.script = script;
  }

  /** Starts a server on a free port of the loopback interface. */
  public static ScriptedModelServer start(Script script) {
    try {
      HttpServer http =
          HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
      ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor();
      ScriptedModelServer scripted = new ScriptedModelServer(http, executor, script);
      http.createContext("/", scripted::handle);
      http.setExecutor(executor);
      http.start();
      return scripted;
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
  }

  /** The address to give a client as its base URL, without a trailing slash. */
  public URI baseUrl() {
    return URI.create("http://127.0.0.1:" + server.getAddress().getPort());
  }

  /** Every exchange so far, oldest first. */
  public synchronized List<Exchange> exchanges() {
    return List.copyOf(exchanges);
  }

  /** Makes the next request fail with this HTTP status and API error type. */
  public synchronized void failNext(int status, String type, String message) {
    errors.addLast(new QueuedError(status, type, message));
  }

  /** The estimate this server uses for token counts: one token per four characters. */
  public static int estimateTokens(String text) {
    return (text.length() + 3) / 4;
  }

  @Override
  public void close() {
    server.stop(0);
    executor.shutdownNow();
  }

  // ------------------------------------------------------------------ request handling

  private void handle(HttpExchange http) throws IOException {
    try (http) {
      String body = new String(http.getRequestBody().readAllBytes(), StandardCharsets.UTF_8);
      Map<String, String> headers = new LinkedHashMap<>();
      http.getRequestHeaders()
          .forEach((name, values) -> headers.put(name.toLowerCase(), String.join(", ", values)));

      QueuedError queued;
      synchronized (this) {
        queued = errors.pollFirst();
      }
      QueuedError problem = queued != null ? queued : validate(http, headers, body);
      if (problem != null) {
        ObjectNode error = JSON.createObjectNode();
        error.put("type", "error");
        error.putObject("error").put("type", problem.type()).put("message", problem.message());
        error.put("request_id", "req_scripted");
        String json = JSON.writeValueAsString(error);
        if (problem.status() == 429) {
          http.getResponseHeaders().set("retry-after", "0");
        }
        record(headers, body, problem.status(), json, false);
        send(http, problem.status(), "application/json", json);
        return;
      }

      JsonNode request = JSON.readTree(body);
      Reply reply = script.reply(request);
      ObjectNode message = messageJson(request, reply);
      boolean stream = request.path("stream").asBoolean(false);
      if (stream) {
        String events = serverSentEvents(message);
        record(headers, body, 200, events, true);
        send(http, 200, "text/event-stream", events);
      } else {
        String json = JSON.writeValueAsString(message);
        record(headers, body, 200, json, false);
        send(http, 200, "application/json", json);
      }
    }
  }

  /** The checks a real API makes before it runs the model. Returns null when the request is fine. */
  private static QueuedError validate(HttpExchange http, Map<String, String> headers, String body) {
    if (!http.getRequestMethod().equals("POST")
        || !http.getRequestURI().getPath().equals("/v1/messages")) {
      return new QueuedError(404, "not_found_error", "Only POST /v1/messages exists here.");
    }
    if (!headers.containsKey("x-api-key") && !headers.containsKey("authorization")) {
      return new QueuedError(401, "authentication_error", "authorization header is required");
    }
    if (!headers.containsKey("anthropic-version")) {
      return new QueuedError(
          400, "invalid_request_error", "anthropic-version: header is required");
    }
    JsonNode request;
    try {
      request = JSON.readTree(body);
    } catch (IOException e) {
      return new QueuedError(400, "invalid_request_error", "The request body is not valid JSON.");
    }
    if (!request.path("model").isTextual()) {
      return new QueuedError(400, "invalid_request_error", "model: Field required");
    }
    if (!request.path("max_tokens").isInt()) {
      return new QueuedError(400, "invalid_request_error", "max_tokens: Field required");
    }
    JsonNode messages = request.path("messages");
    if (!messages.isArray() || messages.isEmpty()) {
      return new QueuedError(
          400, "invalid_request_error", "messages: at least one message is required");
    }
    if (!messages.get(0).path("role").asText().equals("user")) {
      return new QueuedError(
          400, "invalid_request_error", "messages: first message must use the \"user\" role");
    }
    return null;
  }

  /** Called before the response leaves, so a caller that has its answer also finds the exchange. */
  private synchronized void record(
      Map<String, String> headers, String body, int status, String response, boolean streamed) {
    exchanges.add(new Exchange(Map.copyOf(headers), body, status, response, streamed));
  }

  private static void send(HttpExchange http, int status, String contentType, String body)
      throws IOException {
    byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
    http.getResponseHeaders().set("content-type", contentType);
    http.sendResponseHeaders(status, bytes.length);
    try (OutputStream out = http.getResponseBody()) {
      out.write(bytes);
    }
  }

  // ------------------------------------------------------------------ the wire format

  /** The JSON of a complete response message. */
  private synchronized ObjectNode messageJson(JsonNode request, Reply reply) {
    ObjectNode message = JSON.createObjectNode();
    message.put("id", "msg_scripted_%04d".formatted(++messageCount));
    message.put("type", "message");
    message.put("role", "assistant");
    message.put("model", request.path("model").asText());
    ArrayNode content = message.putArray("content");
    StringBuilder produced = new StringBuilder();
    for (Block block : reply.content()) {
      switch (block) {
        case Text text -> {
          content.addObject().put("type", "text").put("text", text.text());
          produced.append(text.text());
        }
        case ToolUse call -> {
          ObjectNode node = content.addObject();
          node.put("type", "tool_use");
          node.put("id", "toolu_scripted_%04d".formatted(++toolUseCount));
          node.put("name", call.name());
          node.set("input", JSON.valueToTree(call.input()));
          produced.append(call.name()).append(node.get("input"));
        }
      }
    }
    message.put("stop_reason", reply.stopReason());
    message.putNull("stop_sequence");
    ObjectNode usage = message.putObject("usage");
    usage.put("input_tokens", estimateTokens(promptText(request)));
    usage.put("output_tokens", estimateTokens(produced.toString()));
    return message;
  }

  /** Everything the model would read: system prompt, tool definitions and all messages. */
  private static String promptText(JsonNode request) {
    StringBuilder text = new StringBuilder();
    appendText(request.path("system"), text);
    if (request.has("tools")) {
      text.append(request.get("tools"));
    }
    for (JsonNode message : request.path("messages")) {
      appendText(message.path("content"), text);
    }
    return text.toString();
  }

  private static void appendText(JsonNode content, StringBuilder out) {
    if (content.isTextual()) {
      out.append(content.asText());
    } else if (content.isArray()) {
      for (JsonNode block : content) {
        if (block.has("text")) {
          out.append(block.get("text").asText());
        } else if (block.has("content")) {
          appendText(block.get("content"), out);
        } else if (block.has("input")) {
          out.append(block.path("name").asText()).append(block.get("input"));
        }
      }
    }
  }

  /** The same message as a stream of server-sent events, one word per text delta. */
  private static String serverSentEvents(ObjectNode message) {
    StringBuilder out = new StringBuilder();
    ObjectNode start = message.deepCopy();
    start.putArray("content");
    start.putNull("stop_reason");
    ObjectNode startUsage = (ObjectNode) start.get("usage");
    startUsage.put("output_tokens", 1);
    event(out, "message_start", JSON.createObjectNode().set("message", start));

    int index = 0;
    for (JsonNode block : message.get("content")) {
      ObjectNode blockStart = JSON.createObjectNode().put("index", index);
      ObjectNode empty = block.deepCopy();
      if (block.path("type").asText().equals("text")) {
        empty.put("text", "");
        event(out, "content_block_start", blockStart.set("content_block", empty));
        Matcher words = WORD.matcher(block.get("text").asText());
        while (words.find()) {
          ObjectNode delta = JSON.createObjectNode().put("index", index);
          delta.putObject("delta").put("type", "text_delta").put("text", words.group());
          event(out, "content_block_delta", delta);
        }
      } else {
        empty.putObject("input");
        event(out, "content_block_start", blockStart.set("content_block", empty));
        ObjectNode delta = JSON.createObjectNode().put("index", index);
        delta
            .putObject("delta")
            .put("type", "input_json_delta")
            .put("partial_json", block.get("input").toString());
        event(out, "content_block_delta", delta);
      }
      event(out, "content_block_stop", JSON.createObjectNode().put("index", index));
      index++;
    }

    ObjectNode end = JSON.createObjectNode();
    end.putObject("delta")
        .put("stop_reason", message.get("stop_reason").asText())
        .putNull("stop_sequence");
    end.putObject("usage").put("output_tokens", message.path("usage").path("output_tokens").asInt());
    event(out, "message_delta", end);
    event(out, "message_stop", JSON.createObjectNode());
    return out.toString();
  }

  private static void event(StringBuilder out, String type, JsonNode payload) {
    ObjectNode data = JSON.createObjectNode().put("type", type);
    data.setAll((ObjectNode) payload);
    out.append("event: ").append(type).append('\n');
    out.append("data: ").append(data).append("\n\n");
  }
}
