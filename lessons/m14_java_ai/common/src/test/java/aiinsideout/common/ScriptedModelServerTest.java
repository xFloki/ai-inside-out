package aiinsideout.common;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer.Reply;
import aiinsideout.common.ScriptedModelServer.Script;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.Map;
import org.junit.jupiter.api.Test;

class ScriptedModelServerTest {
  private static final ObjectMapper JSON = new ObjectMapper();
  private static final String BODY =
      "{\"model\":\"m\",\"max_tokens\":16,\"messages\":[{\"role\":\"user\",\"content\":\"12345678\"}]}";

  private static HttpResponse<String> post(ScriptedModelServer server, String body, boolean auth)
      throws IOException, InterruptedException {
    HttpRequest.Builder request =
        HttpRequest.newBuilder(server.baseUrl().resolve("/v1/messages"))
            .header("anthropic-version", "2026-10-21")
            .POST(HttpRequest.BodyPublishers.ofString(body));
    if (auth) {
      request.header("x-api-key", "k");
    }
    return HttpClient.newHttpClient().send(request.build(), HttpResponse.BodyHandlers.ofString());
  }

  @Test
  void answersWithAMessageAndEstimatedTokenCounts() throws Exception {
    try (ScriptedModelServer server = ScriptedModelServer.start(request -> Reply.text("four"))) {
      JsonNode message = JSON.readTree(post(server, BODY, true).body());

      assertEquals("four", message.at("/content/0/text").asText());
      assertEquals("end_turn", message.get("stop_reason").asText());
      assertEquals(2, message.at("/usage/input_tokens").asInt(), "8 characters, 4 per token");
      assertEquals(1, message.at("/usage/output_tokens").asInt());
      assertEquals(1, server.exchanges().size());
    }
  }

  @Test
  void aToolCallStopsWithToolUse() throws Exception {
    Script script = Script.sequence(Reply.toolUse("add", Map.of("a", 1)), Reply.text("done"));
    try (ScriptedModelServer server = ScriptedModelServer.start(script)) {
      JsonNode first = JSON.readTree(post(server, BODY, true).body());
      JsonNode second = JSON.readTree(post(server, BODY, true).body());

      assertEquals("tool_use", first.get("stop_reason").asText());
      assertEquals("add", first.at("/content/0/name").asText());
      assertEquals(1, first.at("/content/0/input/a").asInt());
      assertEquals("toolu_scripted_0001", first.at("/content/0/id").asText());
      assertEquals("done", second.at("/content/0/text").asText());
    }
  }

  @Test
  void streamsTheSameMessageAsServerSentEvents() throws Exception {
    try (ScriptedModelServer server = ScriptedModelServer.start(r -> Reply.text("one two"))) {
      String body = BODY.replace("{\"model\"", "{\"stream\":true,\"model\"");
      String events = post(server, body, true).body();

      assertTrue(events.startsWith("event: message_start\ndata: {\"type\":\"message_start\""));
      assertEquals(2, events.split("event: content_block_delta", -1).length - 1, "one per word");
      assertTrue(events.endsWith("event: message_stop\ndata: {\"type\":\"message_stop\"}\n\n"));
    }
  }

  @Test
  void rejectsWhatTheRealApiRejects() throws Exception {
    try (ScriptedModelServer server = ScriptedModelServer.start(request -> Reply.text("ok"))) {
      assertEquals(401, post(server, BODY, false).statusCode());
      assertEquals(400, post(server, "{\"model\":\"m\",\"messages\":[]}", true).statusCode());
      server.failNext(529, "overloaded_error", "Overloaded.");
      HttpResponse<String> overloaded = post(server, BODY, true);
      assertEquals(529, overloaded.statusCode());
      assertEquals("overloaded_error", JSON.readTree(overloaded.body()).at("/error/type").asText());
    }
  }
}
