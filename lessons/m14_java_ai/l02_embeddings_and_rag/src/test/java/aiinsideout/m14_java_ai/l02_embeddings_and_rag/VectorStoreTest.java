package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Arrays;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class VectorStoreTest {

  @Test
  void cosineOfThePageExample() {
    float[] question = {3, 4};
    assertEquals(1.0f, Vectors.cosine(question, new float[] {6, 8}), 1e-6);
    assertEquals(0.96f, Vectors.cosine(question, new float[] {4, 3}), 1e-6);
    assertEquals(0.0f, Vectors.cosine(question, new float[] {-4, 3}), 1e-6);
  }

  @Test
  void aZeroVectorIsNotCloseToAnything() {
    assertArrayEquals(new float[] {0, 0}, Vectors.normalize(new float[] {0, 0}));
    assertEquals(0f, Vectors.cosine(new float[] {0, 0}, new float[] {1, 2}));
  }

  @Test
  void vectorsFromTwoModelsDoNotMix() {
    assertThrows(IllegalArgumentException.class, () -> Vectors.dot(new float[384], new float[768]));
  }

  @Test
  void searchReturnsTheKClosestBestFirst() {
    Map<String, float[]> vectors =
        Map.of("far\n", new float[] {-0.8f, 0.6f}, "near\n", new float[] {0.8f, 0.6f},
            "same\n", new float[] {0.6f, 0.8f}, "question", new float[] {0.6f, 0.8f});
    VectorStore store = new VectorStore(vectors::get);
    store.add(new Chunk(0, "far", ""));
    store.add(new Chunk(1, "near", ""));
    store.add(new Chunk(2, "same", ""));

    List<VectorStore.Hit> hits = store.search("question", 2);

    assertEquals(List.of("same", "near"), hits.stream().map(h -> h.chunk().title()).toList());
    assertEquals(1.0f, hits.get(0).score(), 1e-6);
    assertEquals(0.96f, hits.get(1).score(), 1e-6);
  }

  @Test
  void theRunbookSplitsIntoOneChunkPerSection() {
    List<Chunk> chunks = Runbook.chunks();
    assertEquals(13, chunks.size());
    assertEquals("Deploying", chunks.getFirst().title());
    assertTrue(chunks.getLast().text().startsWith("The database is copied every night"));
  }

  @Test
  void everyEvidenceQuoteIsInItsSection() {
    for (RunbookReader.Question question : RunbookReader.QUESTIONS) {
      if (question.section() == null) {
        continue;
      }
      Chunk chunk =
          Runbook.chunks().stream()
              .filter(c -> c.title().equals(question.section()))
              .findFirst()
              .orElseThrow();
      assertTrue(chunk.text().contains(question.evidence()), question.text());
    }
  }

  @Test
  void countingWordsFindsACodeButNotASynonym() {
    VectorStore store = VectorStore.of(new WordCountEmbedder(), Runbook.chunks());
    assertEquals("Error LK-207", best(store, "What does LK-207 mean?"));
    assertEquals(
        0f, store.search("What happens to a purchase when the card company is down?", 1).getFirst().score());
  }

  @Test
  void aWordScoreAboveZeroMeansASharedWord() {
    VectorStore store = VectorStore.of(new WordCountEmbedder(), Runbook.chunks());
    for (RunbookReader.Question question : RunbookReader.QUESTIONS) {
      List<String> asked = WordCountEmbedder.words(question.text());
      for (VectorStore.Hit hit : store.search(question.text(), 13)) {
        boolean shared =
            WordCountEmbedder.words(hit.chunk().content()).stream().anyMatch(asked::contains);
        assertEquals(shared, hit.score() > 0, question.text() + " / " + hit.chunk().title());
      }
    }
  }

  @Test
  void theModelReadsOnly126TokensOfAText() {
    Embedder embedder = new MiniLmEmbedder();
    String read = "dog ".repeat(125);
    String cut = "dog ".repeat(126);
    assertFalse(Arrays.equals(embedder.embed(read + "penguin"), embedder.embed(read + "invoice")));
    assertArrayEquals(embedder.embed(cut + "penguin"), embedder.embed(cut + "invoice"));
  }

  @Test
  void theEmbeddingModelFindsTheSectionForEveryAnswerableQuestion() {
    VectorStore store = VectorStore.of(new MiniLmEmbedder(), Runbook.chunks());
    for (RunbookReader.Question question : RunbookReader.QUESTIONS) {
      if (question.section() != null) {
        assertEquals(question.section(), best(store, question.text()), question.text());
      }
    }
  }

  private static String best(VectorStore store, String question) {
    return store.search(question, 1).getFirst().chunk().title();
  }
}
