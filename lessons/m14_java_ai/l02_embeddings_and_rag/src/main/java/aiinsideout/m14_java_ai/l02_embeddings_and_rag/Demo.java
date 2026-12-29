package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import java.util.List;
import java.util.Locale;

/**
 * Asks the runbook every question of the lesson, with both embedders.
 *
 * <p>The search is real. Without {@code ANTHROPIC_API_KEY} the answers come from the scripted
 * server, so the demo works offline.
 */
public final class Demo {
  private static final int K = 3;

  private Demo() {}

  public static void main(String[] args) {
    List<Chunk> chunks = Runbook.chunks();
    VectorStore words = VectorStore.of(new WordCountEmbedder(), chunks);
    VectorStore neural = VectorStore.of(new MiniLmEmbedder(), chunks);
    System.out.println("Indexed " + chunks.size() + " chunks. Closest chunk by word counts and by MiniLM:\n");

    String key = System.getenv("ANTHROPIC_API_KEY");
    boolean real = key != null && !key.isBlank();
    try (ScriptedModelServer server = ScriptedModelServer.start(RunbookReader::reply)) {
      AnthropicClient client =
          real
              ? AnthropicOkHttpClient.fromEnv()
              : AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("none").build();
      Rag rag = new Rag(neural, client, K);
      for (RunbookReader.Question question : RunbookReader.QUESTIONS) {
        System.out.println(question.text());
        System.out.println("  words  " + best(words, question.text()));
        System.out.println("  MiniLM " + best(neural, question.text()));
        System.out.println("  answer " + Rag.text(rag.ask(question.text())));
      }
    }
  }

  private static String best(VectorStore store, String question) {
    VectorStore.Hit hit = store.search(question, 1).getFirst();
    return String.format(Locale.ROOT, "%.2f  %s", hit.score(), hit.chunk().title());
  }
}
