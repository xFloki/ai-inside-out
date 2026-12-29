package aiinsideout.m14_java_ai.l01_calling_models;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;
import java.util.function.Consumer;
import java.util.stream.Collectors;
import java.util.stream.Stream;

/**
 * A chat model called with nothing but the JDK and a JSON library.
 *
 * <p>This is the whole "integration": one POST with three headers and a JSON body. Every Java SDK
 * and framework in this module is a typed wrapper around this request.
 */
public final class MessagesClient {

  /** The version of the API's wire format this code was written against. */
  public static final String API_VERSION = "2026-10-21";

  /** The most tokens the model may write in one reply. The request is rejected without it. */
  public static final int MAX_TOKENS = 1024;

  // region: wire
  /** The request body. Null fields are left out of the JSON. */
  @JsonInclude(JsonInclude.Include.NON_NULL)
  record Request(
      String model,
      @JsonProperty("max_tokens") int maxTokens,
      String system,
      List<Message> messages,
      Boolean stream) {}

  /** The response body. Unknown fields are ignored, because the API may add new ones. */
  @JsonIgnoreProperties(ignoreUnknown = true)
  public record Response(
      String id,
      String model,
      List<ContentBlock> content,
      @JsonProperty("stop_reason") String stopReason,
      Usage usage) {

    /** The reply as one string: the text blocks, joined. */
    public String text() {
      return content.stream()
          .filter(block -> block.type().equals("text"))
          .map(ContentBlock::text)
          .collect(Collectors.joining());
    }
  }

  @JsonIgnoreProperties(ignoreUnknown = true)
  public record ContentBlock(String type, String text) {}

  @JsonIgnoreProperties(ignoreUnknown = true)
  public record Usage(
      @JsonProperty("input_tokens") int inputTokens,
      @JsonProperty("output_tokens") int outputTokens) {}

  // endregion

  private static final ObjectMapper JSON = new ObjectMapper();

  private final HttpClient http = HttpClient.newHttpClient();
  private final URI baseUrl;
  private final String apiKey;
  private final String model;

  public MessagesClient(URI baseUrl, String apiKey, String model) {
    this.baseUrl = baseUrl;
    this.apiKey = apiKey;
    this.model = model;
  }

  // region: send
  /** Sends the whole conversation and returns the model's next message. */
  public Response send(String system, List<Message> messages) {
    Request body = new Request(model, MAX_TOKENS, system, messages, null);
    HttpResponse<String> response = post(body, HttpResponse.BodyHandlers.ofString());
    if (response.statusCode() != 200) {
      throw error(response.statusCode(), response.body());
    }
    return parse(response.body(), Response.class);
  }

  private <T> HttpResponse<T> post(Request body, HttpResponse.BodyHandler<T> handler) {
    HttpRequest request =
        HttpRequest.newBuilder(baseUrl.resolve("/v1/messages"))
            .header("content-type", "application/json")
            .header("authorization", "Bearer " + apiKey)
            .header("anthropic-version", API_VERSION)
            .timeout(Duration.ofMinutes(10))
            .POST(HttpRequest.BodyPublishers.ofString(toJson(body)))
            .build();
    try {
      return http.send(request, handler);
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    } catch (InterruptedException e) {
      Thread.currentThread().interrupt();
      throw new IllegalStateException("Interrupted while waiting for the model", e);
    }
  }

  // endregion

  // region: stream
  /**
   * Same request with {@code "stream": true}. The reply arrives as server-sent events; each piece
   * of text is handed to {@code onText} the moment it arrives.
   */
  public Response stream(String system, List<Message> messages, Consumer<String> onText) {
    Request body = new Request(model, MAX_TOKENS, system, messages, true);
    HttpResponse<Stream<String>> response = post(body, HttpResponse.BodyHandlers.ofLines());
    try (Stream<String> lines = response.body()) {
      if (response.statusCode() != 200) {
        throw error(response.statusCode(), lines.collect(Collectors.joining("\n")));
      }
      StreamedReply reply = new StreamedReply();
      ServerSentEvents.parse(lines)
          .forEach(
              event -> {
                JsonNode data = parse(event.data(), JsonNode.class);
                switch (event.name()) {
                  case "message_start" -> reply.start(data.path("message"));
                  case "content_block_delta" -> {
                    JsonNode delta = data.path("delta");
                    if (delta.path("type").asText().equals("text_delta")) {
                      reply.text.append(delta.path("text").asText());
                      onText.accept(delta.path("text").asText());
                    }
                  }
                  case "message_delta" -> reply.finish(data);
                  // The 200 was already sent, so a failure from here on is an event.
                  case "error" -> throw error(response.statusCode(), event.data());
                  case "message_stop" -> reply.complete = true;
                  default -> {} // content_block_start, content_block_stop, ping
                }
              });
      if (!reply.complete) {
        throw new IllegalStateException("The stream ended before the reply was complete.");
      }
      return reply.toResponse();
    }
  }

  // endregion

  /** What the events of one stream add up to. */
  private static final class StreamedReply {
    private final StringBuilder text = new StringBuilder();
    private String id;
    private String model;
    private String stopReason;
    private boolean complete;
    private int inputTokens;
    private int outputTokens;

    void start(JsonNode message) {
      id = message.path("id").asText();
      model = message.path("model").asText();
      inputTokens = message.path("usage").path("input_tokens").asInt();
    }

    void finish(JsonNode delta) {
      stopReason = delta.path("delta").path("stop_reason").asText();
      outputTokens = delta.path("usage").path("output_tokens").asInt();
    }

    Response toResponse() {
      List<ContentBlock> content = List.of(new ContentBlock("text", text.toString()));
      return new Response(id, model, content, stopReason, new Usage(inputTokens, outputTokens));
    }
  }

  /** Turns {@code {"type":"error","error":{"type":…,"message":…}}} into an exception. */
  private static ApiException error(int status, String body) {
    JsonNode error = parse(body, JsonNode.class).path("error");
    return new ApiException(
        status, error.path("type").asText("unknown"), error.path("message").asText(body));
  }

  static String toJson(Object value) {
    try {
      return JSON.writeValueAsString(value);
    } catch (JsonProcessingException e) {
      throw new IllegalArgumentException(e);
    }
  }

  static <T> T parse(String json, Class<T> type) {
    try {
      return JSON.readValue(json, type);
    } catch (JsonProcessingException e) {
      throw new IllegalArgumentException("Not the JSON this code expects: " + json, e);
    }
  }
}
