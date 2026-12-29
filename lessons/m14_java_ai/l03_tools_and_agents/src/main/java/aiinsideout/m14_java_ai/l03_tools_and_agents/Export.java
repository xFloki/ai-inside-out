package aiinsideout.m14_java_ai.l03_tools_and_agents;

import aiinsideout.common.DataExport;
import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Writes what the lesson page shows: every message of two agent runs, what a step limit does to
 * the first one, and the schema of a tool with what comes back for good and bad arguments.
 *
 * <p>Run from {@code lessons/m14_java_ai}:
 *
 * <pre>mvn -q -pl l03_tools_and_agents -am compile exec:java \
 *   -Dexec.mainClass=aiinsideout.m14_java_ai.l03_tools_and_agents.Export</pre>
 */
public final class Export {
  static final String LESSON_ID = "m14_java_ai/l03_tools_and_agents";
  private static final ObjectMapper JSON = new ObjectMapper();

  private Export() {}

  record Call(String id, String name, JsonNode input) {}

  record Answered(String id, String content, boolean isError) {}

  /**
   * One request to the model.
   *
   * @param results the tool results that were new in this request
   * @param messages how many messages the request carried
   * @param text the reply's text, or null when it has none
   */
  record Step(
      List<Answered> results,
      int messages,
      int inputTokens,
      List<Call> calls,
      String text,
      String stopReason) {}

  record Run(String question, List<Step> steps) {}

  /** What the first question gets with this limit; answer is null when the limit was too low. */
  record Limited(int maxSteps, int requests, String answer) {}

  record Component(String name, String javaType, String description) {}

  /**
   * One set of arguments and what came back.
   *
   * @param stoppedAt "record" when it did not become a record, "method" when the tool's own code
   *     refused it, null when it worked
   */
  record Attempt(String label, JsonNode input, String content, boolean isError, String stoppedAt) {}

  record ToolCard(
      String name,
      String description,
      String record,
      List<Component> components,
      JsonNode schema,
      List<Attempt> attempts) {}

  record AgentData(
      String system, List<String> tools, List<Run> runs, List<Limited> limits, ToolCard card) {}

  static AgentData build() throws JsonProcessingException {
    Toolbox toolbox = Game.toolbox();
    return new AgentData(
        Game.SYSTEM,
        toolbox.tools().stream().map(Tool::name).toList(),
        List.of(run(GameMaster.CRAFT), run(GameMaster.PRICE)),
        List.of(limited(1), limited(2), limited(3), limited(4), limited(5)),
        card(toolbox));
  }

  private static Run run(String question) throws JsonProcessingException {
    try (ScriptedModelServer server = ScriptedModelServer.start(GameMaster::reply)) {
      ask(server, question, 10);
      List<Step> steps = new ArrayList<>();
      for (var exchange : server.exchanges()) {
        steps.add(step(JSON.readTree(exchange.requestBody()), JSON.readTree(exchange.responseBody())));
      }
      return new Run(question, steps);
    }
  }

  private static Limited limited(int maxSteps) {
    try (ScriptedModelServer server = ScriptedModelServer.start(GameMaster::reply)) {
      String answer;
      try {
        answer = ask(server, GameMaster.CRAFT, maxSteps);
      } catch (Agent.TooManySteps e) {
        answer = null;
      }
      return new Limited(maxSteps, server.exchanges().size(), answer);
    }
  }

  private static String ask(ScriptedModelServer server, String question, int maxSteps) {
    AnthropicClient client =
        AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("none").build();
    try {
      return new Agent(client, Game.SYSTEM, Game.toolbox(), maxSteps).run(question);
    } finally {
      client.close();
    }
  }

  private static Step step(JsonNode request, JsonNode reply) {
    JsonNode messages = request.path("messages");
    List<Answered> results = new ArrayList<>();
    for (JsonNode block : messages.get(messages.size() - 1).path("content")) {
      if (block.path("type").asText().equals("tool_result")) {
        results.add(
            new Answered(
                shortId(block.path("tool_use_id")),
                block.path("content").asText(),
                block.path("is_error").asBoolean()));
      }
    }
    List<Call> calls = new ArrayList<>();
    String text = null;
    for (JsonNode block : reply.path("content")) {
      if (block.path("type").asText().equals("tool_use")) {
        calls.add(new Call(shortId(block.path("id")), block.path("name").asText(), block.path("input")));
      } else {
        text = block.path("text").asText();
      }
    }
    return new Step(
        results,
        messages.size(),
        reply.path("usage").path("input_tokens").asInt(),
        calls,
        text,
        reply.path("stop_reason").asText());
  }

  /** The scripted server's ids end in a counter: toolu_scripted_0003 becomes toolu_3. */
  private static String shortId(JsonNode id) {
    return "toolu_" + Integer.parseInt(id.asText().replaceAll("\\D", ""));
  }

  private static ToolCard card(Toolbox toolbox) throws JsonProcessingException {
    Tool<?> tool =
        toolbox.tools().stream().filter(t -> t.name().equals("auction_price")).findFirst().orElseThrow();
    List<Component> components =
        Arrays.stream(tool.arguments().getRecordComponents())
            .map(
                c ->
                    new Component(
                        c.getName(),
                        c.getType().getSimpleName(),
                        c.getAnnotation(Describe.class).value()))
            .toList();
    String[][] inputs = {
      {"Good", "{\"item\":\"ice core\",\"quantity\":2}"},
      {"Wrong name", "{\"item\":\"Ice Cores\",\"quantity\":2}"},
      {"Wrong type", "{\"item\":\"ice core\",\"quantity\":\"two\"}"},
      {"Missing", "{\"item\":\"ice core\"}"},
      {"Zero", "{\"item\":\"ice core\",\"quantity\":0}"},
      {"Extra", "{\"item\":\"ice core\",\"quantity\":2,\"server\":\"EU\"}"},
    };
    List<Attempt> attempts = new ArrayList<>();
    for (String[] input : inputs) {
      JsonNode json = JSON.readTree(input[1]);
      Toolbox.Result result = toolbox.run(tool.name(), json);
      attempts.add(new Attempt(input[0], json, result.content(), result.isError(), stoppedAt(tool, json)));
    }
    return new ToolCard(
        tool.name(),
        tool.description(),
        tool.arguments().getSimpleName(),
        components,
        Schemas.of(tool.arguments()),
        attempts);
  }

  private static String stoppedAt(Tool<?> tool, JsonNode input) {
    try {
      tool.parse(input);
    } catch (ToolError e) {
      return "record";
    }
    try {
      tool.call(input);
      return null;
    } catch (ToolError e) {
      return "method";
    }
  }

  public static void main(String[] args) throws JsonProcessingException {
    System.out.println("wrote " + DataExport.writeJson(LESSON_ID, "agent", build(), 0, Export.class));
  }
}
