package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import java.util.List;
import java.util.stream.IntStream;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatModel;
import org.springframework.ai.document.Document;
import org.springframework.ai.embedding.Embedding;
import org.springframework.ai.embedding.EmbeddingModel;
import org.springframework.ai.embedding.EmbeddingRequest;
import org.springframework.ai.embedding.EmbeddingResponse;
import org.springframework.ai.rag.advisor.RetrievalAugmentationAdvisor;
import org.springframework.ai.rag.retrieval.search.VectorStoreDocumentRetriever;
import org.springframework.ai.vectorstore.SimpleVectorStore;

/** The same pipeline with Spring AI ({@code org.springframework.ai:spring-ai-rag}). */
public final class WithSpringAi {
  private WithSpringAi() {}

  // region: advisor
  static ChatClient assistant(
      ChatModel chat, EmbeddingModel embeddings, List<Chunk> chunks, int k) {
    SimpleVectorStore store = SimpleVectorStore.builder(embeddings).build();
    store.add(chunks.stream().map(chunk -> new Document(chunk.content())).toList());

    var retriever =
        VectorStoreDocumentRetriever.builder()
            .vectorStore(store)
            .topK(k)
            .build();
    var advisor =
        RetrievalAugmentationAdvisor.builder()
            .documentRetriever(retriever)
            .build();
    return ChatClient.builder(chat)
        .defaultSystem(Rag.SYSTEM)
        .defaultAdvisors(advisor)
        .build();
  }

  // endregion

  /** Any function from text to vector can be a Spring AI embedding model. */
  record Adapter(Embedder embedder) implements EmbeddingModel {
    @Override
    public EmbeddingResponse call(EmbeddingRequest request) {
      List<String> texts = request.getInstructions();
      return new EmbeddingResponse(
          IntStream.range(0, texts.size())
              .mapToObj(i -> new Embedding(embedder.embed(texts.get(i)), i))
              .toList());
    }

    @Override
    public float[] embed(Document document) {
      return embedder.embed(document.getText());
    }
  }
}
