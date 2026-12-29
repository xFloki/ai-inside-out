package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

// region: embedder
/** Turns a text into a vector of length 1. */
@FunctionalInterface
public interface Embedder {
  float[] embed(String text);
}
// endregion
