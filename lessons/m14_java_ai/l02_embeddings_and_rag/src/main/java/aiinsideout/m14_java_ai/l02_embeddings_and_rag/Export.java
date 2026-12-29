package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import aiinsideout.common.DataExport;
import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.anthropic.models.messages.Message;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Writes what the lesson page shows: the chunks, how both embedders rank them for every question,
 * and what the prompt costs and answers for every k.
 *
 * <p>Run from {@code lessons/m14_java_ai}:
 *
 * <pre>mvn -q -pl l02_embeddings_and_rag -am compile exec:java \
 *   -Dexec.mainClass=aiinsideout.m14_java_ai.l02_embeddings_and_rag.Export</pre>
 */
public final class Export {
  static final String LESSON_ID = "m14_java_ai/l02_embeddings_and_rag";
  static final int MAX_K = 5;

  /** The question the flow diagram follows. */
  private static final int WALK_THROUGH = 2;

  private Export() {}

  /** A chunk's id and its score. */
  record Ranked(int id, float score) {}

  /** The request with the k best chunks, and the reply to it. */
  record Asked(int k, int inputTokens, String answer) {}

  /** One question with one embedder: all chunks, best first. */
  record Search(List<Ranked> ranking, List<Asked> asked) {}

  record QuestionData(String text, Integer answerChunk, String evidence, Map<String, Search> search) {}

  /** The first numbers of two MiniLM vectors, and how many there are: the walk-through shows them. */
  record Vectors384(int question, float[] questionStart, float[] chunkStart, int length) {}

  record Retrieval(
      String system,
      List<Chunk> chunks,
      int allChunksTokens,
      List<QuestionData> questions,
      Vectors384 vectors) {}

  static Retrieval build() {
    List<Chunk> chunks = Runbook.chunks();
    MiniLmEmbedder miniLm = new MiniLmEmbedder();
    Map<String, VectorStore> stores = new LinkedHashMap<>();
    stores.put("words", VectorStore.of(new WordCountEmbedder(), chunks));
    stores.put("minilm", VectorStore.of(miniLm, chunks));
    try (ScriptedModelServer server = ScriptedModelServer.start(RunbookReader::reply)) {
      AnthropicClient client =
          AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("none").build();
      List<QuestionData> questions = new ArrayList<>();
      for (RunbookReader.Question question : RunbookReader.QUESTIONS) {
        Map<String, Search> search = new LinkedHashMap<>();
        stores.forEach((name, store) -> search.put(name, search(store, client, question.text())));
        Integer answerChunk =
            chunks.stream()
                .filter(c -> c.title().equals(question.section()))
                .map(Chunk::id)
                .findFirst()
                .orElse(null);
        questions.add(new QuestionData(question.text(), answerChunk, question.evidence(), search));
      }
      int everything =
          inputTokens(new Rag(stores.get("minilm"), client, chunks.size()).ask(questions.get(0).text()));
      return new Retrieval(Rag.SYSTEM, chunks, everything, questions, walkThrough(miniLm, chunks, questions));
    }
  }

  private static Search search(VectorStore store, AnthropicClient client, String question) {
    List<Ranked> ranking =
        store.search(question, Integer.MAX_VALUE).stream()
            .map(hit -> new Ranked(hit.chunk().id(), hit.score()))
            .toList();
    List<Asked> asked = new ArrayList<>();
    for (int k = 0; k <= MAX_K; k++) {
      Message reply = new Rag(store, client, k).ask(question);
      asked.add(new Asked(k, inputTokens(reply), Rag.text(reply)));
    }
    return new Search(ranking, asked);
  }

  private static Vectors384 walkThrough(
      Embedder embedder, List<Chunk> chunks, List<QuestionData> questions) {
    QuestionData question = questions.get(WALK_THROUGH);
    float[] asked = embedder.embed(question.text());
    float[] found = embedder.embed(chunks.get(question.answerChunk()).content());
    return new Vectors384(
        WALK_THROUGH, Arrays.copyOf(asked, 6), Arrays.copyOf(found, 6), asked.length);
  }

  private static int inputTokens(Message message) {
    return Math.toIntExact(message.usage().inputTokens());
  }

  public static void main(String[] args) {
    System.out.println("wrote " + DataExport.writeJson(LESSON_ID, "retrieval", build(), 0, Export.class));
  }
}
