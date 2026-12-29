package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import dev.langchain4j.model.embedding.EmbeddingModel;
import dev.langchain4j.model.embedding.onnx.allminilml6v2q.AllMiniLmL6V2QuantizedEmbeddingModel;

/**
 * A real embedding model inside the JVM: {@code all-MiniLM-L6-v2} with 8-bit weights, run by ONNX
 * Runtime. The weights are a resource in a jar on the classpath, so nothing is downloaded at run
 * time and no text leaves the process.
 */
public final class MiniLmEmbedder implements Embedder {
  // region: minilm
  private final EmbeddingModel model = new AllMiniLmL6V2QuantizedEmbeddingModel();

  @Override
  public float[] embed(String text) {
    return Vectors.normalize(model.embed(text).content().vector()); // 384 numbers
  }

  // endregion

  /** The LangChain4j model itself, for the version with real libraries. */
  EmbeddingModel model() {
    return model;
  }
}
