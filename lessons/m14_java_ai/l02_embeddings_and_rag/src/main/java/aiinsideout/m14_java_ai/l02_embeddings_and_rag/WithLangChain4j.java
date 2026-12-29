package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import dev.langchain4j.data.segment.TextSegment;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.embedding.EmbeddingModel;
import dev.langchain4j.rag.content.retriever.EmbeddingStoreContentRetriever;
import dev.langchain4j.service.AiServices;
import dev.langchain4j.store.embedding.inmemory.InMemoryEmbeddingStore;
import java.util.List;

/** The same pipeline with LangChain4j ({@code dev.langchain4j:langchain4j}). */
public final class WithLangChain4j {
  private WithLangChain4j() {}

  // region: retriever
  interface RunbookAssistant {
    String answer(String question);
  }

  static RunbookAssistant assistant(
      ChatModel chat, EmbeddingModel embeddings, List<Chunk> chunks, int k) {
    var store = new InMemoryEmbeddingStore<TextSegment>();
    for (Chunk chunk : chunks) {
      TextSegment segment = TextSegment.from(chunk.content());
      store.add(embeddings.embed(segment).content(), segment);
    }
    var retriever =
        EmbeddingStoreContentRetriever.builder()
            .embeddingStore(store)
            .embeddingModel(embeddings)
            .maxResults(k)
            .build();
    return AiServices.builder(RunbookAssistant.class)
        .chatModel(chat)
        .systemMessage(Rag.SYSTEM)
        .contentRetriever(retriever)
        .build();
  }
  // endregion
}
