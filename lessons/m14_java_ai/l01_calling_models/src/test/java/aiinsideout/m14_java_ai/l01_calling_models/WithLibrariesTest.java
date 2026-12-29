package aiinsideout.m14_java_ai.l01_calling_models;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.fasterxml.jackson.databind.JsonNode;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/** The libraries are real; only the server they talk to is the scripted one. */
class WithLibrariesTest {
  private ScriptedModelServer server;

  @BeforeEach
  void start() {
    server = ScriptedModelServer.start(JavaTutor::reply);
  }

  @AfterEach
  void stop() {
    server.close();
  }

  private JsonNode requestBody(int index) {
    return MessagesClient.parse(server.exchanges().get(index).requestBody(), JsonNode.class);
  }

  @Test
  void theOfficialSdkSendsTheSameRequest() {
    AnthropicClient sdk = WithSdk.client(server.baseUrl(), "test-key");

    String answer = WithSdk.ask(sdk, JavaTutor.QUESTIONS.get(0));

    assertTrue(answer.startsWith("A virtual thread is a lightweight thread"));
    JsonNode body = requestBody(0);
    assertEquals("claude-opus-5-6", body.get("model").asText());
    assertEquals(1024, body.get("max_tokens").asInt());
    assertEquals("user", body.get("messages").get(0).get("role").asText());
    Map<String, String> headers = server.exchanges().get(0).requestHeaders();
    assertEquals(MessagesClient.API_VERSION, headers.get("anthropic-version"));
    assertEquals("Bearer test-key", headers.get("authorization"));
  }

  @Test
  void theOfficialSdkRetriesARateLimitByItself() {
    AnthropicClient sdk = WithSdk.client(server.baseUrl(), "test-key");
    server.failNext(429, "rate_limit_error", "Too many requests.");

    String answer = WithSdk.ask(sdk, JavaTutor.QUESTIONS.get(0));

    assertTrue(answer.startsWith("A virtual thread"));
    assertEquals(2, server.exchanges().size(), "one 429, then the retry that succeeded");
    assertEquals(429, server.exchanges().get(0).status());
  }

  @Test
  void theOfficialSdkStreamsTheSameEvents() {
    AnthropicClient sdk = WithSdk.client(server.baseUrl(), "test-key");
    List<String> pieces = new ArrayList<>();

    String stopReason = WithSdk.stream(sdk, JavaTutor.QUESTIONS.get(0), pieces::add);

    assertEquals("end_turn", stopReason);
    assertTrue(pieces.size() > 10);
    assertTrue(String.join("", pieces).startsWith("A virtual thread"));
    assertTrue(requestBody(0).get("stream").asBoolean());
  }

  @Test
  void langchain4jMemoryIsTheSameHistoryList() {
    WithLangChain4j.Tutor tutor =
        WithLangChain4j.tutor(WithLangChain4j.model(server.baseUrl(), "test-key"));

    tutor.chat(JavaTutor.QUESTIONS.get(0));
    String second = tutor.chat(JavaTutor.QUESTIONS.get(1));

    assertEquals("Java 21 made virtual threads a final feature, through JEP 444.", second);
    assertEquals(1, requestBody(0).get("messages").size());
    assertEquals(3, requestBody(1).get("messages").size(), "question, answer, question");
    // LangChain4j 1.25.1 still sends the older key header and an older API version.
    Map<String, String> headers = server.exchanges().get(0).requestHeaders();
    assertEquals("test-key", headers.get("x-api-key"));
    assertEquals("2023-06-01", headers.get("anthropic-version"));
  }

  @Test
  void langchain4jMemoryWindowMayStartWithAnAssistantMessage() {
    WithLangChain4j.Tutor tutor =
        WithLangChain4j.tutor(WithLangChain4j.model(server.baseUrl(), "test-key"));

    for (int turn = 0; turn < 14; turn++) {
      tutor.chat(JavaTutor.QUESTIONS.get(0));
    }

    JsonNode messages = requestBody(13).get("messages");
    assertTrue(messages.size() <= 20, "the window drops the oldest messages");
    assertEquals("assistant", messages.get(0).get("role").asText());
  }

  @Test
  void langchain4jRetriesAServerErrorByItself() {
    WithLangChain4j.Tutor tutor =
        WithLangChain4j.tutor(WithLangChain4j.model(server.baseUrl(), "test-key"));
    server.failNext(500, "api_error", "Internal server error");

    assertTrue(tutor.chat(JavaTutor.QUESTIONS.get(0)).startsWith("A virtual thread"));
    assertEquals(2, server.exchanges().size(), "one 500, then the retry that succeeded");
  }

  @Test
  void springAiEndsInTheSameRequestToo() {
    AnthropicClient sdk = WithSdk.client(server.baseUrl(), "test-key");

    String answer =
        WithSpringAi.ask(WithSpringAi.chatClient(sdk), JavaTutor.QUESTIONS.get(0));

    assertTrue(answer.startsWith("A virtual thread is a lightweight thread"));
    JsonNode body = requestBody(0);
    assertEquals("claude-opus-5-6", body.get("model").asText());
    assertEquals(1024, body.get("max_tokens").asInt());
    assertEquals(JavaTutor.SYSTEM, JavaTutor.text(body.get("system")));
  }
}
