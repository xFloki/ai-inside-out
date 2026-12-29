package aiinsideout.m14_java_ai.l01_calling_models;

import aiinsideout.common.DataExport;
import aiinsideout.common.ScriptedModelServer;
import aiinsideout.common.ScriptedModelServer.Exchange;
import com.fasterxml.jackson.databind.JsonNode;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/**
 * Writes what the lesson page shows: the real request and response bodies of one conversation,
 * sent twice (with the history and without it), and the events of one streamed reply.
 *
 * <p>Run from {@code lessons/m14_java_ai}:
 *
 * <pre>mvn -q -pl l01_calling_models -am compile exec:java \
 *   -Dexec.mainClass=aiinsideout.m14_java_ai.l01_calling_models.Export</pre>
 */
public final class Export {
  private Export() {}

  static final String LESSON_ID = "m14_java_ai/l01_calling_models";

  record Turn(
      String user,
      JsonNode request,
      JsonNode response,
      int requestBytes,
      int inputTokens,
      int outputTokens) {}

  record Run(List<Turn> turns, int totalInputTokens, int totalRequestBytes) {}

  record StreamEvent(String event, JsonNode data, String textSoFar) {}

  record Streamed(JsonNode request, List<StreamEvent> events, String text) {}

  record Wire(
      String model,
      String endpoint,
      Map<String, String> headers,
      Run withHistory,
      Run withoutHistory,
      Streamed stream) {}

  public static void main(String[] args) {
    System.out.println("wrote " + DataExport.writeJson(LESSON_ID, "wire", build(), 0, Export.class));
  }

  static Wire build() {
    try (ScriptedModelServer server = ScriptedModelServer.start(JavaTutor::reply)) {
      MessagesClient client =
          new MessagesClient(server.baseUrl(), "YOUR_API_KEY", WithSdk.MODEL);

      // Run 1: a Conversation, which sends the whole history on every turn.
      Conversation conversation = new Conversation(client, JavaTutor.SYSTEM);
      JavaTutor.QUESTIONS.forEach(conversation::say);
      Run withHistory = run(server.exchanges().subList(0, 3));

      // Run 2: the classic mistake. Every request carries only the newest message.
      for (String question : JavaTutor.QUESTIONS) {
        client.send(JavaTutor.SYSTEM, List.of(Message.user(question)));
      }
      Run withoutHistory = run(server.exchanges().subList(3, 6));

      // One streamed reply, event by event.
      client.stream(JavaTutor.SYSTEM, List.of(Message.user(JavaTutor.QUESTIONS.get(0))), t -> {});
      Exchange streamed = server.exchanges().get(6);
      List<StreamEvent> events = new ArrayList<>();
      StringBuilder text = new StringBuilder();
      ServerSentEvents.parse(streamed.responseBody().lines())
          .forEach(
              event -> {
                JsonNode data = MessagesClient.parse(event.data(), JsonNode.class);
                text.append(data.path("delta").path("text").asText(""));
                events.add(new StreamEvent(event.name(), data, text.toString()));
              });

      // The three headers the from-scratch client sent, as the server received them.
      Map<String, String> headers = new TreeMap<>(server.exchanges().get(0).requestHeaders());
      headers.keySet().retainAll(List.of("content-type", "authorization", "anthropic-version"));

      return new Wire(
          WithSdk.MODEL,
          "POST /v1/messages",
          headers,
          withHistory,
          withoutHistory,
          new Streamed(
              MessagesClient.parse(streamed.requestBody(), JsonNode.class),
              events,
              text.toString()));
    }
  }

  private static Run run(List<Exchange> exchanges) {
    List<Turn> turns = new ArrayList<>();
    int totalInputTokens = 0;
    int totalRequestBytes = 0;
    for (Exchange exchange : exchanges) {
      JsonNode request = MessagesClient.parse(exchange.requestBody(), JsonNode.class);
      JsonNode response = MessagesClient.parse(exchange.responseBody(), JsonNode.class);
      JsonNode messages = request.path("messages");
      int bytes = exchange.requestBody().getBytes(StandardCharsets.UTF_8).length;
      int inputTokens = response.path("usage").path("input_tokens").asInt();
      turns.add(
          new Turn(
              messages.get(messages.size() - 1).path("content").asText(),
              request,
              response,
              bytes,
              inputTokens,
              response.path("usage").path("output_tokens").asInt()));
      totalInputTokens += inputTokens;
      totalRequestBytes += bytes;
    }
    return new Run(turns, totalInputTokens, totalRequestBytes);
  }
}
