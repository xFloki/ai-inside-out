package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import com.anthropic.client.AnthropicClient;
import com.anthropic.models.messages.Message;
import com.anthropic.models.messages.MessageCreateParams;
import com.anthropic.models.messages.TextBlock;
import java.util.List;
import java.util.stream.Collectors;

/** Retrieval-augmented generation: search, paste what was found into the prompt, ask. */
public final class Rag {
  /** The model every example in this lesson asks for. */
  public static final String MODEL = "claude-opus-5-6";

  // region: rag
  static final String SYSTEM =
      """
      You answer questions about the Larkspur service. Use only the runbook excerpts in the \
      message. If they do not contain the answer, say that the runbook does not say.""";

  private final VectorStore store;
  private final AnthropicClient client;
  private final int k;

  public Rag(VectorStore store, AnthropicClient client, int k) {
    this.store = store;
    this.client = client;
    this.k = k;
  }

  /** The excerpts first, the question last. */
  static String prompt(String question, List<VectorStore.Hit> hits) {
    String excerpts =
        hits.stream()
            .map(hit -> hit.chunk())
            .map(c -> "<excerpt title=\"" + c.title() + "\">\n" + c.text() + "\n</excerpt>\n")
            .collect(Collectors.joining());
    return excerpts + "\nQuestion: " + question;
  }

  public Message ask(String question) {
    MessageCreateParams params =
        MessageCreateParams.builder()
            .model(MODEL)
            .maxTokens(1024L)
            .system(SYSTEM)
            .addUserMessage(prompt(question, store.search(question, k)))
            .build();
    return client.messages().create(params);
  }

  // endregion

  static String text(Message message) {
    return message.content().stream()
        .flatMap(block -> block.text().stream())
        .map(TextBlock::text)
        .collect(Collectors.joining());
  }
}
