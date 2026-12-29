package aiinsideout.m14_java_ai.l01_calling_models;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer;
import java.util.List;
import org.junit.jupiter.api.Test;

/** The solution of the lesson's exercise: retry the errors that a second try can fix. */
class RetryExerciseTest {

  // region: retry
  /** Tries up to three times. Waits 100 ms, then 200 ms, between tries. */
  static MessagesClient.Response sendWithRetry(
      MessagesClient client, String system, List<Message> messages) {
    for (int attempt = 0; ; attempt++) {
      try {
        return client.send(system, messages);
      } catch (ApiException e) {
        boolean worthRetrying = e.status() == 429 || e.status() >= 500;
        if (!worthRetrying || attempt == 2) {
          throw e;
        }
        try {
          Thread.sleep(100L << attempt);
        } catch (InterruptedException interrupted) {
          Thread.currentThread().interrupt();
          throw e;
        }
      }
    }
  }

  // endregion

  private static final List<Message> QUESTION = List.of(Message.user(JavaTutor.QUESTIONS.get(0)));

  @Test
  void aRateLimitIsRetriedUntilItPasses() {
    try (ScriptedModelServer server = ScriptedModelServer.start(JavaTutor::reply)) {
      MessagesClient client = new MessagesClient(server.baseUrl(), "test-key", WithSdk.MODEL);
      server.failNext(429, "rate_limit_error", "Too many requests.");
      server.failNext(529, "overloaded_error", "Overloaded.");

      MessagesClient.Response response = sendWithRetry(client, JavaTutor.SYSTEM, QUESTION);

      assertTrue(response.text().startsWith("A virtual thread"));
      assertEquals(3, server.exchanges().size());
    }
  }

  @Test
  void aBadRequestIsNotRetried() {
    try (ScriptedModelServer server = ScriptedModelServer.start(JavaTutor::reply)) {
      MessagesClient client = new MessagesClient(server.baseUrl(), "test-key", WithSdk.MODEL);
      server.failNext(400, "invalid_request_error", "max_tokens: Field required");

      assertThrows(ApiException.class, () -> sendWithRetry(client, JavaTutor.SYSTEM, QUESTION));
      assertEquals(1, server.exchanges().size(), "the same request would fail the same way");
    }
  }
}
