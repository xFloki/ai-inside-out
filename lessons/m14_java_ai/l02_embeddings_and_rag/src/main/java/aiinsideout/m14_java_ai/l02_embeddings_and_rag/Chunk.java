package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

/** One piece of a document: small enough to be about one thing. */
public record Chunk(int id, String title, String text) {

  /** What gets embedded. The title says what the text is about, so it goes in too. */
  String content() {
    return title + "\n" + text;
  }
}
