package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import static org.junit.jupiter.api.Assertions.assertEquals;

import dev.langchain4j.data.embedding.Embedding;
import dev.langchain4j.store.embedding.EmbeddingSearchRequest;
import dev.langchain4j.store.embedding.inmemory.InMemoryEmbeddingStore;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.ai.document.Document;
import org.springframework.ai.vectorstore.SearchRequest;
import org.springframework.ai.vectorstore.SimpleVectorStore;

/** The same two vectors, scored by each library: a threshold does not carry over. */
class ScoreScaleTest {
  private static final float[] QUESTION = {0.6f, 0.8f};
  private static final float[] CHUNK = {1, 0};

  @Test
  void ourScoreIsTheCosine() {
    assertEquals(0.6, Vectors.cosine(QUESTION, CHUNK), 1e-6);
  }

  @Test
  void langChain4jMovesTheCosineIntoZeroToOne() {
    var store = new InMemoryEmbeddingStore<String>();
    store.add(Embedding.from(CHUNK), "chunk");
    var request = EmbeddingSearchRequest.builder().queryEmbedding(Embedding.from(QUESTION)).build();
    assertEquals((0.6 + 1) / 2, store.search(request).matches().getFirst().score(), 1e-6);
  }

  @Test
  void springAiReturnsTheCosineItself() {
    Embedder fixed = text -> text.equals("question") ? QUESTION : CHUNK;
    SimpleVectorStore store = SimpleVectorStore.builder(new WithSpringAi.Adapter(fixed)).build();
    store.add(List.of(new Document("chunk")));
    Document hit =
        store.similaritySearch(SearchRequest.builder().query("question").build()).getFirst();
    assertEquals(0.6, hit.getScore(), 1e-6);
  }
}
