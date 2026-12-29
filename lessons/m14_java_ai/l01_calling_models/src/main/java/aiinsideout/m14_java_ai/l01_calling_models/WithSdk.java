package aiinsideout.m14_java_ai.l01_calling_models;

import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.anthropic.core.http.StreamResponse;
import com.anthropic.helpers.MessageAccumulator;
import com.anthropic.models.messages.MessageCreateParams;
import com.anthropic.models.messages.RawMessageStreamEvent;
import com.anthropic.models.messages.TextBlock;
import java.net.URI;
import java.util.function.Consumer;
import java.util.stream.Collectors;

/** The same call through the official Anthropic Java SDK ({@code com.anthropic:anthropic-java}). */
public final class WithSdk {
  private WithSdk() {}

  /** The model every example in this lesson asks for. */
  public static final String MODEL = "claude-opus-5-6";

  /**
   * A client for a given address, so the tests can point it at the scripted server. In an
   * application, {@code AnthropicOkHttpClient.fromEnv()} reads the address and the credentials
   * from the environment.
   */
  static AnthropicClient client(URI baseUrl, String apiKey) {
    return AnthropicOkHttpClient.builder().baseUrl(baseUrl.toString()).apiKey(apiKey).build();
  }

  // region: ask
  static String ask(AnthropicClient client, String question) {
    MessageCreateParams params =
        MessageCreateParams.builder()
            .model(MODEL)
            .maxTokens(1024L)
            .system(JavaTutor.SYSTEM)
            .addUserMessage(question)
            .build();
    return client.messages().create(params).content().stream()
        .flatMap(block -> block.text().stream())
        .map(TextBlock::text)
        .collect(Collectors.joining());
  }

  // endregion

  // region: stream
  /** The SDK parses the events; the accumulator rebuilds the complete message from them. */
  static String stream(AnthropicClient client, String question, Consumer<String> onText) {
    MessageCreateParams params =
        MessageCreateParams.builder().model(MODEL).maxTokens(1024L).addUserMessage(question).build();
    MessageAccumulator accumulator = MessageAccumulator.create();
    try (StreamResponse<RawMessageStreamEvent> events =
        client.messages().createStreaming(params)) {
      events.stream()
          .peek(accumulator::accumulate)
          .flatMap(event -> event.contentBlockDelta().stream())
          .flatMap(delta -> delta.delta().text().stream())
          .forEach(text -> onText.accept(text.text()));
    }
    return accumulator.message().stopReason().map(Object::toString).orElse("unknown");
  }
  // endregion
}
