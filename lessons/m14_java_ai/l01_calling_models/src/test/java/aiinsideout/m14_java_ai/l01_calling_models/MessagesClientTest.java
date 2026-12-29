package aiinsideout.m14_java_ai.l01_calling_models;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer;
import aiinsideout.common.ScriptedModelServer.Exchange;
import com.fasterxml.jackson.databind.JsonNode;
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

class MessagesClientTest {
  private ScriptedModelServer server;
  private MessagesClient client;

  @BeforeEach
  void start() {
    server = ScriptedModelServer.start(JavaTutor::reply);
    client = new MessagesClient(server.baseUrl(), "test-key", "claude-opus-5-6");
  }

  @AfterEach
  void stop() {
    server.close();
  }

  @Test
  void aCallIsOnePostWithThreeHeadersAndAJsonBody() {
    client.send(JavaTutor.SYSTEM, List.of(Message.user(JavaTutor.QUESTIONS.get(0))));

    Exchange exchange = server.exchanges().get(0);
    assertEquals("application/json", exchange.requestHeaders().get("content-type"));
    assertEquals("Bearer test-key", exchange.requestHeaders().get("authorization"));
    assertEquals(MessagesClient.API_VERSION, exchange.requestHeaders().get("anthropic-version"));

    JsonNode body = MessagesClient.parse(exchange.requestBody(), JsonNode.class);
    assertEquals("claude-opus-5-6", body.get("model").asText());
    assertEquals(1024, body.get("max_tokens").asInt());
    assertEquals(JavaTutor.SYSTEM, body.get("system").asText());
    assertEquals("user", body.get("messages").get(0).get("role").asText());
    assertFalse(body.has("stream"), "null fields are left out of the JSON");
  }

  @Test
  void theResponseCarriesTextAStopReasonAndTokenCounts() {
    MessagesClient.Response response =
        client.send(JavaTutor.SYSTEM, List.of(Message.user(JavaTutor.QUESTIONS.get(0))));

    assertTrue(response.text().startsWith("A virtual thread is a lightweight thread"));
    assertEquals("end_turn", response.stopReason());
    // The scripted server counts one token per four characters: system prompt plus question.
    int promptChars = JavaTutor.SYSTEM.length() + JavaTutor.QUESTIONS.get(0).length();
    assertEquals((promptChars + 3) / 4, response.usage().inputTokens());
  }

  @Test
  void aConversationResendsTheWholeHistoryOnEveryTurn() {
    Conversation conversation = new Conversation(client, JavaTutor.SYSTEM);
    List<String> answers = JavaTutor.QUESTIONS.stream().map(conversation::say).toList();

    assertEquals("Java 21 made virtual threads a final feature, through JEP 444.", answers.get(1));
    List<Integer> messagesPerRequest = new ArrayList<>();
    List<Integer> inputTokens = new ArrayList<>();
    for (Exchange exchange : server.exchanges()) {
      messagesPerRequest.add(
          MessagesClient.parse(exchange.requestBody(), JsonNode.class).get("messages").size());
      inputTokens.add(
          MessagesClient.parse(exchange.responseBody(), JsonNode.class)
              .path("usage")
              .path("input_tokens")
              .asInt());
    }
    assertEquals(List.of(1, 3, 5), messagesPerRequest);
    assertTrue(inputTokens.get(0) < inputTokens.get(1) && inputTokens.get(1) < inputTokens.get(2));
  }

  @Test
  void aFailedCallLeavesTheHistoryAsItWas() {
    Conversation conversation = new Conversation(client, JavaTutor.SYSTEM);
    server.failNext(429, "rate_limit_error", "Slow down");
    assertThrows(ApiException.class, () -> conversation.say("What is a virtual thread?"));
    assertEquals(List.of(), conversation.history());
    conversation.say("What is a virtual thread?");
    assertEquals(2, conversation.history().size());
  }

  @Test
  void withoutTheHistoryTheModelCannotKnowWhatThemMeans() {
    client.send(JavaTutor.SYSTEM, List.of(Message.user(JavaTutor.QUESTIONS.get(0))));
    MessagesClient.Response second =
        client.send(JavaTutor.SYSTEM, List.of(Message.user(JavaTutor.QUESTIONS.get(1))));

    assertTrue(second.text().startsWith("I can't tell what \"them\" refers to."));
  }

  @Test
  void streamingDeliversTheSameReplyInPieces() {
    List<Message> messages = List.of(Message.user(JavaTutor.QUESTIONS.get(0)));
    MessagesClient.Response whole = client.send(JavaTutor.SYSTEM, messages);

    List<String> pieces = new ArrayList<>();
    MessagesClient.Response streamed = client.stream(JavaTutor.SYSTEM, messages, pieces::add);

    assertTrue(pieces.size() > 10, "one piece per word");
    assertEquals("A ", pieces.get(0));
    assertEquals(whole.text(), String.join("", pieces));
    assertEquals(whole.text(), streamed.text());
    assertEquals("end_turn", streamed.stopReason());
    assertEquals(whole.usage(), streamed.usage());
    assertTrue(server.exchanges().get(1).streamed());
  }

  @Test
  void aStreamThatBreaksOffAfterThe200Throws() throws IOException {
    List<String> seen = new ArrayList<>();
    ApiException e =
        assertThrows(
            ApiException.class,
            () ->
                streamOf(
                    """
                    event: content_block_delta
                    data: {"delta":{"type":"text_delta","text":"Half an ans"}}

                    event: error
                    data: {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}

                    """,
                    seen));
    assertEquals("overloaded_error", e.type());
    assertEquals(List.of("Half an ans"), seen);
  }

  @Test
  void aStreamThatJustEndsIsNotAReply() {
    String half =
        """
        event: content_block_delta
        data: {"delta":{"type":"text_delta","text":"Half an ans"}}

        """;
    assertThrows(IllegalStateException.class, () -> streamOf(half, new ArrayList<>()));
  }

  @Test
  void onlyTextDeltasReachTheCaller() throws IOException {
    List<String> seen = new ArrayList<>();
    MessagesClient.Response response =
        streamOf(
            """
            event: content_block_delta
            data: {"delta":{"type":"thinking_delta","thinking":"Hmm."}}

            event: content_block_delta
            data: {"delta":{"type":"text_delta","text":"Hi."}}

            event: message_stop
            data: {"type":"message_stop"}

            """,
            seen);
    assertEquals(List.of("Hi."), seen);
    assertEquals("Hi.", response.text());
  }

  /** Streams a fixed body, for the cases the scripted server does not produce. */
  private static MessagesClient.Response streamOf(String events, List<String> seen)
      throws IOException {
    HttpServer raw = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), 0), 0);
    raw.createContext(
        "/",
        exchange -> {
          exchange.getRequestBody().readAllBytes();
          byte[] body = events.getBytes(StandardCharsets.UTF_8);
          exchange.sendResponseHeaders(200, body.length);
          exchange.getResponseBody().write(body);
          exchange.close();
        });
    raw.start();
    try {
      URI url = URI.create("http://localhost:" + raw.getAddress().getPort());
      return new MessagesClient(url, "test-key", "test-model")
          .stream("", List.of(Message.user("Hi")), seen::add);
    } finally {
      raw.stop(0);
    }
  }

  @Test
  void anErrorStatusBecomesATypedException() {
    server.failNext(429, "rate_limit_error", "Too many requests.");

    ApiException error =
        assertThrows(
            ApiException.class,
            () -> client.send(null, List.of(Message.user(JavaTutor.QUESTIONS.get(0)))));
    assertEquals(429, error.status());
    assertEquals("rate_limit_error", error.type());
  }

  @Test
  void aRequestWithoutMessagesIsRefused() {
    ApiException error = assertThrows(ApiException.class, () -> client.send(null, List.of()));
    assertEquals(400, error.status());
    assertEquals("invalid_request_error", error.type());
  }

  @Test
  void aRefusalIsNotRemembered() {
    try (var refusing =
        ScriptedModelServer.start(
            request -> new ScriptedModelServer.Reply(List.of(), "refusal"))) {
      var conversation =
          new Conversation(new MessagesClient(refusing.baseUrl(), "test-key", "m"), "");
      assertThrows(IllegalStateException.class, () -> conversation.say("Hi"));
      assertEquals(List.of(), conversation.history());
    }
  }
}
