package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** A vector store: a list of vectors, and a search that looks at every one of them. */
public final class VectorStore {
  // region: store
  /** A chunk that was found, and how close it is to the question. */
  public record Hit(Chunk chunk, float score) {}

  private record Entry(Chunk chunk, float[] vector) {}

  private final Embedder embedder;
  private final List<Entry> entries = new ArrayList<>();

  public VectorStore(Embedder embedder) {
    this.embedder = embedder;
  }

  /** Done once per chunk, before any question arrives. */
  public void add(Chunk chunk) {
    entries.add(new Entry(chunk, embedder.embed(chunk.content())));
  }

  /** The k chunks closest to the question, best first. */
  public List<Hit> search(String question, int k) {
    float[] query = embedder.embed(question);
    return entries.stream()
        .map(entry -> new Hit(entry.chunk(), Vectors.dot(query, entry.vector())))
        .sorted(Comparator.comparingDouble(Hit::score).reversed())
        .limit(k)
        .toList();
  }

  // endregion

  static VectorStore of(Embedder embedder, List<Chunk> chunks) {
    VectorStore store = new VectorStore(embedder);
    chunks.forEach(store::add);
    return store;
  }
}
