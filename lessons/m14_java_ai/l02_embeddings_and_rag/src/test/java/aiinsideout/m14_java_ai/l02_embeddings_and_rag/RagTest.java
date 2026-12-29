package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import dev.langchain4j.model.anthropic.AnthropicChatModel;
import java.util.List;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.ai.anthropic.AnthropicChatOptions;

class RagTest {
  private static final MiniLmEmbedder MINILM = new MiniLmEmbedder();
  private static final RunbookReader.Question MEMORY = RunbookReader.QUESTIONS.get(2);

  private ScriptedModelServer server;
  private AnthropicClient client;

  @BeforeEach
  void start() {
    server = ScriptedModelServer.start(RunbookReader::reply);
    client = AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("k").build();
  }

  @AfterEach
  void stop() {
    client.close();
    server.close();
  }

  @Test
  void thePromptHoldsTheExcerptsAndThenTheQuestion() {
    Chunk chunk = new Chunk(0, "Logs", "Kept for 30 days.");
    assertEquals(
        "<excerpt title=\"Logs\">\nKept for 30 days.\n</excerpt>\n\nQuestion: How long?",
        Rag.prompt("How long?", List.of(new VectorStore.Hit(chunk, 1f))));
  }

  @Test
  void theAnswerDependsOnWhatWasRetrieved() {
    Rag neural = new Rag(VectorStore.of(MINILM, Runbook.chunks()), client, 1);
    Rag words = new Rag(VectorStore.of(new WordCountEmbedder(), Runbook.chunks()), client, 1);

    assertEquals(MEMORY.answer(), Rag.text(neural.ask(MEMORY.text())));
    assertEquals(RunbookReader.NOT_FOUND, Rag.text(words.ask(MEMORY.text())));
  }

  @Test
  void langChain4jSendsTheSameExcerpt() {
    var chat =
        AnthropicChatModel.builder()
            .baseUrl(server.baseUrl() + "/v1/")
            .apiKey("k")
            .modelName(Rag.MODEL)
            .maxTokens(1024)
            .build();

    String answer =
        WithLangChain4j.assistant(chat, MINILM.model(), Runbook.chunks(), 1).answer(MEMORY.text());

    assertEquals(MEMORY.answer(), answer);
    assertOnlyTheMemoryChunkWasSent();
  }

  @Test
  void springAiSendsTheSameExcerpt() {
    var chat =
        org.springframework.ai.anthropic.AnthropicChatModel.builder()
            .anthropicClient(client)
            .options(AnthropicChatOptions.builder().model(Rag.MODEL).maxTokens(1024).build())
            .build();

    String answer =
        WithSpringAi.assistant(chat, new WithSpringAi.Adapter(MINILM), Runbook.chunks(), 1)
            .prompt()
            .user(MEMORY.text())
            .call()
            .content();

    assertEquals(MEMORY.answer(), answer);
    assertOnlyTheMemoryChunkWasSent();
  }

  private void assertOnlyTheMemoryChunkWasSent() {
    String body = server.exchanges().getLast().requestBody();
    assertTrue(body.contains("/var/dumps"));
    assertFalse(body.contains("larkctl undo"));
  }
}
