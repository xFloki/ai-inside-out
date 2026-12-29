package aiinsideout.m14_java_ai.l03_tools_and_agents;

import com.anthropic.client.AnthropicClient;
import com.anthropic.core.JsonValue;
import com.anthropic.models.messages.ContentBlock;
import com.anthropic.models.messages.ContentBlockParam;
import com.anthropic.models.messages.Message;
import com.anthropic.models.messages.MessageCreateParams;
import com.anthropic.models.messages.StopReason;
import com.anthropic.models.messages.TextBlock;
import com.anthropic.models.messages.ToolResultBlockParam;
import com.anthropic.models.messages.ToolUseBlock;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.util.List;
import java.util.Optional;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.Collectors;

/** A model, a toolbox and a loop. */
public final class Agent {
  /** The model every example in this lesson asks for. */
  public static final String MODEL = "claude-opus-5-6";

  /** The loop reached its limit and the model still wanted tools. */
  public static final class TooManySteps extends RuntimeException {
    private static final long serialVersionUID = 1L;

    TooManySteps(int steps) {
      super("No answer after " + steps + " requests to the model.");
    }
  }

  private final AnthropicClient client;
  private final String system;
  private final Toolbox toolbox;
  private final int maxSteps;

  Agent(AnthropicClient client, String system, Toolbox toolbox, int maxSteps) {
    this.client = client;
    this.system = system;
    this.toolbox = toolbox;
    this.maxSteps = maxSteps;
  }

  // region: loop
  public String run(String question) {
    MessageCreateParams.Builder conversation = start(question);
    for (int step = 1; step <= maxSteps; step++) {
      Message reply = client.messages().create(conversation.build());
      if (!wantsTools(reply)) {
        return answer(reply);
      }
      conversation.addMessage(reply);
      conversation.addUserMessageOfContentBlockParams(runTools(reply));
    }
    throw new TooManySteps(maxSteps);
  }

  // endregion

  // region: start
  private MessageCreateParams.Builder start(String question) {
    MessageCreateParams.Builder conversation =
        MessageCreateParams.builder()
            .model(MODEL)
            .maxTokens(4096L)
            .system(system)
            .addUserMessage(question);
    toolbox.tools().forEach(tool -> conversation.addTool(definition(tool)));
    return conversation;
  }

  static com.anthropic.models.messages.Tool definition(Tool<?> tool) {
    ObjectNode schema = Schemas.of(tool.arguments());
    return com.anthropic.models.messages.Tool.builder()
        .name(tool.name())
        .description(tool.description())
        .inputSchema(JsonValue.fromJsonNode(schema).convert(
            com.anthropic.models.messages.Tool.InputSchema.class))
        .build();
  }

  // endregion

  // region: parallel
  /** Runs the calls of one reply at the same time. One message answers all. */
  private List<ContentBlockParam> runTools(Message reply) {
    List<Future<ContentBlockParam>> results;
    try (ExecutorService threads = Executors.newVirtualThreadPerTaskExecutor()) {
      results =
          reply.content().stream()
              .flatMap(block -> block.toolUse().stream())
              .map(call -> threads.submit(() -> runTool(call)))
              .toList();
    } // close() waits for every tool to finish
    return results.stream().map(Future::resultNow).toList();
  }

  private ContentBlockParam runTool(ToolUseBlock call) {
    JsonNode input = call._input().convert(JsonNode.class);
    Toolbox.Result result = toolbox.run(call.name(), input);
    return ContentBlockParam.ofToolResult(
        ToolResultBlockParam.builder()
            .toolUseId(call.id())
            .content(result.content())
            .isError(result.isError())
            .build());
  }

  // endregion

  private static boolean wantsTools(Message reply) {
    return reply.stopReason().equals(Optional.of(StopReason.TOOL_USE));
  }

  /** The text of a finished reply. One that was cut off or refused is not an answer. */
  private static String answer(Message reply) {
    if (!reply.stopReason().equals(Optional.of(StopReason.END_TURN))) {
      throw new IllegalStateException("The reply ended early: " + reply.stopReason());
    }
    return reply.content().stream()
        .map(ContentBlock::text)
        .flatMap(Optional::stream)
        .map(TextBlock::text)
        .collect(Collectors.joining("\n"));
  }
}
