package aiinsideout.m14_java_ai.l01_calling_models;

import dev.langchain4j.memory.chat.MessageWindowChatMemory;
import dev.langchain4j.model.anthropic.AnthropicChatModel;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.service.AiServices;
import java.net.URI;

/** The same conversation through LangChain4j ({@code dev.langchain4j:langchain4j-anthropic}). */
public final class WithLangChain4j {
  private WithLangChain4j() {}

  /** LangChain4j's base URL includes the version segment of the path. */
  static ChatModel model(URI baseUrl, String apiKey) {
    return AnthropicChatModel.builder()
        .baseUrl(baseUrl + "/v1/")
        .apiKey(apiKey)
        .modelName(WithSdk.MODEL)
        .maxTokens(1024)
        .build();
  }

  // region: tutor
  /** You declare an interface. The framework implements it with model calls. */
  interface Tutor {
    String chat(String message);
  }

  static Tutor tutor(ChatModel model) {
    return AiServices.builder(Tutor.class)
        .chatModel(model)
        .systemMessage(JavaTutor.SYSTEM)
        // The history list, managed for you.
        .chatMemory(MessageWindowChatMemory.withMaxMessages(20))
        .build();
  }
  // endregion
}
