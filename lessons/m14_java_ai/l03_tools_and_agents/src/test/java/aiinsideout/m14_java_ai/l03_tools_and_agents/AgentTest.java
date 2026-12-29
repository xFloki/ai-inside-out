package aiinsideout.m14_java_ai.l03_tools_and_agents;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.ScriptedModelServer;
import aiinsideout.common.ScriptedModelServer.Reply;
import aiinsideout.common.ScriptedModelServer.Script;
import aiinsideout.common.ScriptedModelServer.Text;
import aiinsideout.common.ScriptedModelServer.ToolUse;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import dev.langchain4j.model.anthropic.AnthropicChatModel;
import dev.langchain4j.service.AiServices;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.ai.anthropic.AnthropicChatOptions;
import org.springframework.ai.chat.client.ChatClient;

class AgentTest {
  private static final ObjectMapper JSON = new ObjectMapper();
  private static final String CRAFT_ANSWER =
      "90 gold. Ada has the iron bars, but needs 2 ice cores.";

  private ScriptedModelServer server;
  private AnthropicClient client;

  private Agent agent(Script script, Toolbox toolbox, int maxSteps) {
    server = ScriptedModelServer.start(script);
    client = AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("k").build();
    return new Agent(client, Game.SYSTEM, toolbox, maxSteps);
  }

  @AfterEach
  void stop() {
    client.close();
    server.close();
  }

  private JsonNode messages(int request) throws Exception {
    return JSON.readTree(server.exchanges().get(request).requestBody()).path("messages");
  }

  /** The contents of all tool results in the last request, in order. */
  private List<String> toolResults() throws Exception {
    List<String> results = new ArrayList<>();
    for (JsonNode message : messages(server.exchanges().size() - 1)) {
      for (JsonNode block : message.path("content")) {
        if (block.path("type").asText().equals("tool_result")) {
          JsonNode content = block.path("content");
          results.add(content.isTextual() ? content.asText() : content.path(0).path("text").asText());
        }
      }
    }
    return results;
  }

  @Test
  void fourRequestsAnswerAQuestionThatNeedsFourCalls() throws Exception {
    Agent agent = agent(GameMaster::reply, Game.toolbox(), 4);
    assertEquals(CRAFT_ANSWER, agent.run(GameMaster.CRAFT));
    assertEquals(4, server.exchanges().size());
    // Each request repeats the whole conversation: 1, 3, 5 and 7 messages.
    for (int i = 0; i < 4; i++) {
      assertEquals(2 * i + 1, messages(i).size());
    }
  }

  @Test
  void bothResultsOfOneReplyGoBackInOneMessageWithTheirIds() throws Exception {
    agent(GameMaster::reply, Game.toolbox(), 4).run(GameMaster.CRAFT);
    JsonNode calls = messages(2).get(3).path("content");
    JsonNode results = messages(2).get(4).path("content");
    assertEquals(2, calls.size());
    assertEquals(2, results.size());
    for (int i = 0; i < 2; i++) {
      assertEquals(calls.get(i).path("id"), results.get(i).path("tool_use_id"));
    }
  }

  @Test
  void callsOfOneReplyRunAtTheSameTime() {
    CyclicBarrier both = new CyclicBarrier(2);
    Tool<Game.FindRecipe> waits =
        new Tool<>(
            "waits",
            "Returns only when a second call is running too.",
            Game.FindRecipe.class,
            a -> {
              try {
                return both.await(5, TimeUnit.SECONDS) >= 0;
              } catch (Exception e) {
                throw new IllegalStateException(e);
              }
            });
    ToolUse call = new ToolUse("waits", Map.of("item", "x"));
    Script script = Script.sequence(Reply.of(call, call), Reply.text("done"));
    assertEquals("done", agent(script, new Toolbox(List.of(waits)), 2).run("Go"));
    assertTrue(server.exchanges().getLast().requestBody().contains("\"is_error\":false"));
    assertTrue(!server.exchanges().getLast().requestBody().contains("\"is_error\":true"));
  }

  @Test
  void anErrorGoesBackToTheModelWhichCorrectsItself() throws Exception {
    Agent agent = agent(GameMaster::reply, Game.toolbox(), 4);
    assertEquals("Two ice cores cost 90 gold today.", agent.run(GameMaster.PRICE));
    assertEquals(3, server.exchanges().size());
    assertEquals(
        List.of(
            "No item called Ice Cores. Items: ice core, iron bar, oak log.",
            "{\"item\":\"ice core\",\"quantity\":2,\"gold\":90}"),
        toolResults());
  }

  @Test
  void aReplyThatWasCutOffIsNotAnAnswer() {
    Reply cut = new Reply(List.of(new Text("Ada still needs")), "max_tokens");
    Agent agent = agent(Script.sequence(cut), Game.toolbox(), 4);
    assertThrows(IllegalStateException.class, () -> agent.run("Go"));
  }

  @Test
  void theLimitStopsALoopThatNeverEnds() {
    Agent agent = agent(GameMaster::reply, Game.toolbox(), 5);
    assertThrows(Agent.TooManySteps.class, () -> agent.run(GameMaster.LOOP));
    assertEquals(5, server.exchanges().size());
  }

  @Test
  void aLimitBelowTheNeedStopsAGoodRunToo() {
    Agent agent = agent(GameMaster::reply, Game.toolbox(), 3);
    assertThrows(Agent.TooManySteps.class, () -> agent.run(GameMaster.CRAFT));
  }

  private WithLangChain4j.Helper langChain4j(int maxSteps) {
    agent(GameMaster::reply, Game.toolbox(), 1);
    return WithLangChain4j.helper(langChain4jModel(), maxSteps);
  }

  private AnthropicChatModel langChain4jModel() {
    return AnthropicChatModel.builder()
        .baseUrl(server.baseUrl() + "/v1/")
        .apiKey("k")
        .modelName(Agent.MODEL)
        .maxTokens(4096)
        .build();
  }

  private org.springframework.ai.anthropic.AnthropicChatModel springAi() {
    agent(GameMaster::reply, Game.toolbox(), 1);
    return springAiModel();
  }

  private org.springframework.ai.anthropic.AnthropicChatModel springAiModel() {
    return org.springframework.ai.anthropic.AnthropicChatModel.builder()
        .anthropicClient(client)
        .options(AnthropicChatOptions.builder().model(Agent.MODEL).maxTokens(4096).build())
        .build();
  }

  @Test
  void langChain4jRunsTheSameLoop() throws Exception {
    var helper = langChain4j(10);
    assertEquals(CRAFT_ANSWER, helper.answer(GameMaster.CRAFT));
    assertEquals(4, server.exchanges().size());
    assertEquals("Two ice cores cost 90 gold today.", helper.answer(GameMaster.PRICE));
    assertEquals(
        "No item called Ice Cores. Items: ice core, iron bar, oak log.", toolResults().getFirst());
  }

  /** Five round trips of model and tools, and then a sixth request before it gives up. */
  @Test
  void langChain4jThrowsAtItsLimit() {
    var helper = langChain4j(5);
    assertThrows(RuntimeException.class, () -> helper.answer(GameMaster.LOOP));
    assertEquals(6, server.exchanges().size());
  }

  @Test
  void springAiRunsTheSameLoop() throws Exception {
    var chat = springAi();
    assertEquals(CRAFT_ANSWER, WithSpringAi.ask(chat, GameMaster.CRAFT));
    assertEquals(4, server.exchanges().size());
    assertEquals("Two ice cores cost 90 gold today.", WithSpringAi.ask(chat, GameMaster.PRICE));
    assertEquals(
        "No item called Ice Cores. Items: ice core, iron bar, oak log.", toolResults().getFirst());
  }

  /** Spring AI does not throw: after 40 calls of one tool, its own message becomes the answer. */
  @Test
  void springAiReturnsAMessageAtItsLimit() {
    String answer = WithSpringAi.ask(springAi(), GameMaster.LOOP);
    assertTrue(answer.startsWith("Tool call limit (40) exceeded for tool 'auction_price'."), answer);
    assertEquals(41, server.exchanges().size());
  }

  /** How many calls of one reply were running at once, at most. */
  static final class Overlap {
    private final AtomicInteger running = new AtomicInteger();
    private final AtomicInteger most = new AtomicInteger();

    @dev.langchain4j.agent.tool.Tool("Waits a moment.")
    @org.springframework.ai.tool.annotation.Tool(description = "Waits a moment.")
    public String pause() throws InterruptedException {
      most.accumulateAndGet(running.incrementAndGet(), Math::max);
      Thread.sleep(300);
      running.decrementAndGet();
      return "ok";
    }
  }

  @Test
  void bothLibrariesRunTheCallsOfOneReplyInTurnByDefault() {
    ToolUse pause = new ToolUse("pause", Map.of());
    Script script =
        Script.sequence(
            Reply.of(pause, pause), Reply.text("a"),
            Reply.of(pause, pause), Reply.text("b"),
            Reply.of(pause, pause), Reply.text("c"));
    agent(script, Game.toolbox(), 1);
    var chat = langChain4jModel();

    Overlap inTurn = new Overlap();
    AiServices.builder(WithLangChain4j.Helper.class).chatModel(chat).tools(inTurn).build().answer("Go");
    assertEquals(1, inTurn.most.get());

    Overlap together = new Overlap();
    AiServices.builder(WithLangChain4j.Helper.class)
        .chatModel(chat)
        .tools(together)
        .executeToolsConcurrently()
        .build()
        .answer("Go");
    assertEquals(2, together.most.get());

    Overlap spring = new Overlap();
    ChatClient.create(springAiModel()).prompt().tools(spring).user("Go").call().content();
    assertEquals(1, spring.most.get());
  }

  /** Two ways to fail, for both libraries. */
  static final class Failing {
    @dev.langchain4j.agent.tool.Tool(name = "runtime", value = "Fails.")
    @org.springframework.ai.tool.annotation.Tool(name = "runtime", description = "Fails.")
    public String runtime() {
      throw new IllegalStateException("db-7 refused");
    }

    @dev.langchain4j.agent.tool.Tool(name = "checked", value = "Fails.")
    @org.springframework.ai.tool.annotation.Tool(name = "checked", description = "Fails.")
    public String checked() throws IOException {
      throw new IOException("db-7 refused");
    }
  }

  private void callOnce(String tool, Map<String, Object> input) {
    agent(Script.sequence(Reply.toolUse(tool, input), Reply.text("ok")), Game.toolbox(), 1);
  }

  private void assertTheModelReadTheException() throws Exception {
    assertTrue(toolResults().getFirst().contains("db-7 refused"));
    client.close();
    server.close();
  }

  @Test
  void whatTheLibrariesDoWhenAMethodThrows() throws Exception {
    for (String tool : List.of("runtime", "checked")) {
      callOnce(tool, Map.of());
      AiServices.builder(WithLangChain4j.Helper.class)
          .chatModel(langChain4jModel())
          .tools(new Failing())
          .build()
          .answer("Go");
      assertTheModelReadTheException();
    }
    callOnce("runtime", Map.of());
    ChatClient.create(springAiModel()).prompt().tools(new Failing()).user("Go").call().content();
    assertTheModelReadTheException();

    // Spring AI lets a checked exception out, and the run is over.
    callOnce("checked", Map.of());
    var request = ChatClient.create(springAiModel()).prompt().tools(new Failing()).user("Go").call();
    assertThrows(RuntimeException.class, request::content);
    assertEquals(1, server.exchanges().size());
  }

  @Test
  void aMissingIntEndsTheRunInBothLibraries() {
    callOnce("auction_price", Map.of("item", "ice core"));
    var helper = WithLangChain4j.helper(langChain4jModel(), 5);
    assertThrows(RuntimeException.class, () -> helper.answer("Go"));
    assertEquals(1, server.exchanges().size());
    stop();

    callOnce("auction_price", Map.of("item", "ice core"));
    var chat = springAiModel();
    assertThrows(RuntimeException.class, () -> WithSpringAi.ask(chat, "Go"));
    assertEquals(1, server.exchanges().size());
  }
}
