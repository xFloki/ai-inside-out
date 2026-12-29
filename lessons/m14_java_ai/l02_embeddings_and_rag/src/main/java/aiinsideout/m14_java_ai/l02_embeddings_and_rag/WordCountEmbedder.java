package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import java.util.Locale;
import java.util.Set;

/** An embedder without a model: it counts words, so it can only match words that are equal. */
public final class WordCountEmbedder implements Embedder {
  private static final int SIZE = 4096;

  /** Words that appear in every text and say nothing about its topic. */
  private static final Set<String> STOP_WORDS =
      Set.of(
          "a", "about", "after", "an", "and", "are", "at", "be", "do", "does", "for", "how", "i",
          "if", "in", "is", "it", "its", "many", "may", "me", "my", "not", "of", "on", "or", "so",
          "that", "the", "them", "then", "there", "they", "this", "to", "was", "we", "what", "when",
          "where", "which", "who", "with", "you");

  // region: count
  /** Each word adds 1 at the position its hash points to. */
  @Override
  public float[] embed(String text) {
    float[] counts = new float[SIZE];
    for (String word : text.toLowerCase(Locale.ROOT).split("[^a-z0-9]+")) {
      if (!word.isEmpty() && !STOP_WORDS.contains(word)) {
        counts[Math.floorMod(word.hashCode(), SIZE)] += 1;
      }
    }
    return Vectors.normalize(counts);
  }
  // endregion
}
