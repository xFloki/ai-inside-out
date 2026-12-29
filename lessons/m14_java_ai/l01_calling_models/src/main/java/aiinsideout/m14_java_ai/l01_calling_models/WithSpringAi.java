package aiinsideout.m14_java_ai.l01_calling_models;

import com.anthropic.client.AnthropicClient;
import org.springframework.ai.anthropic.AnthropicChatModel;
import org.springframework.ai.anthropic.AnthropicChatOptions;
import org.springframework.ai.chat.client.ChatClient;

/**
 * The same call through Spring AI ({@code org.springframework.ai:spring-ai-anthropic}).
 *
 * <p>In a Spring Boot application the starter builds the {@code ChatModel} from properties and
 * you inject a {@code ChatClient.Builder}. Here the pieces are wired by hand so the whole path is
 * visible: Spring AI's model for Claude is a layer on top of the official SDK client.
 */
public final class WithSpringAi {
  private WithSpringAi() {}

  // region: chat-client
  static ChatClient chatClient(AnthropicClient sdk) {
    AnthropicChatOptions options =
        AnthropicChatOptions.builder().model(WithSdk.MODEL).maxTokens(1024).build();
    AnthropicChatModel model =
        AnthropicChatModel.builder().anthropicClient(sdk).options(options).build();
    return ChatClient.builder(model).defaultSystem(JavaTutor.SYSTEM).build();
  }

  static String ask(ChatClient chat, String question) {
    return chat.prompt().user(question).call().content();
  }
  // endregion
}
