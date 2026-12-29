package aiinsideout.m14_java_ai.l05_local_inference;

import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.jlama.JlamaChatModel;
import java.nio.file.Path;

/**
 * A chat model with half a billion weights in this JVM, with Jlama behind LangChain4j's interface.
 *
 * <p>The first run downloads 309 MB from Hugging Face. The README has the command, because the JVM
 * needs {@code --add-modules jdk.incubator.vector}. On JDK 21 the optional native library also needs
 * {@code --enable-preview}; without it, Jlama silently runs its Java code.
 */
public final class WithJlama {
  private WithJlama() {}

  // region: jlama
  static ChatModel model(Path cache) {
    return JlamaChatModel.builder()
        .modelName("tjake/Qwen2.5-0.5B-Instruct-JQ4") // 4 bits per weight
        .modelCachePath(cache)
        .temperature(0f)
        .maxTokens(100)
        .build();
  }

  // endregion

  public static void main(String[] args) {
    ChatModel model = model(Path.of(System.getProperty("user.home"), ".cache", "jlama"));
    for (int run = 1; run <= 3; run++) { // the first run includes the JIT compiler's work
      long start = System.nanoTime();
      String answer = model.chat("Explain in two sentences what a JVM is.");
      System.out.printf("%.1f s  %s%n", (System.nanoTime() - start) / 1e9, answer);
    }
  }
}
