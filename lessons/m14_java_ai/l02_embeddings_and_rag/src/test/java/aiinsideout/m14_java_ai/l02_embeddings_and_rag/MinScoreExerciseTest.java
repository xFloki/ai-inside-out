package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;

/** The solution of the page's exercise: a search that may return fewer than k chunks. */
class MinScoreExerciseTest {

  // region: min-score
  /** Like {@code store.search}, without the hits that score below {@code minScore}. */
  static List<VectorStore.Hit> search(VectorStore store, String question, int k, float minScore) {
    return store.search(question, k).stream().filter(hit -> hit.score() >= minScore).toList();
  }

  // endregion

  private final VectorStore store = VectorStore.of(new MiniLmEmbedder(), Runbook.chunks());

  // region: min-score-tests
  @Test
  void aQuestionTheRunbookCannotAnswerFindsNothing() {
    assertEquals(List.of(), search(store, "What is the office Wi-Fi password?", 3, 0.32f));
  }

  @Test
  void butTheSameThresholdLosesAQuestionItCouldAnswer() {
    String question = "Who do I wake up at 3 in the morning?";
    assertEquals("On-call", store.search(question, 1).getFirst().chunk().title());
    assertTrue(search(store, question, 3, 0.32f).isEmpty());
  }
  // endregion
}
