package aiinsideout.m14_java_ai.l03_tools_and_agents;

import aiinsideout.common.ScriptedModelServer;
import com.anthropic.client.AnthropicClient;
import com.anthropic.client.okhttp.AnthropicOkHttpClient;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

/** Runs the agent against the scripted model and prints every message that crossed the wire. */
public final class Demo {
  private Demo() {}

  public static void main(String[] args) throws JsonProcessingException {
    try (ScriptedModelServer server = ScriptedModelServer.start(GameMaster::reply)) {
      AnthropicClient client =
          AnthropicOkHttpClient.builder().baseUrl(server.baseUrl().toString()).apiKey("none").build();
      Agent agent = new Agent(client, Game.SYSTEM, Game.toolbox(), 10);
      for (String question : new String[] {GameMaster.CRAFT, GameMaster.PRICE}) {
        int before = server.exchanges().size();
        System.out.println("you    " + question);
        agent.run(question);
        for (var exchange : server.exchanges().subList(before, server.exchanges().size())) {
          print(exchange);
        }
        System.out.println();
      }
      client.close();
    }
  }

  private static void print(ScriptedModelServer.Exchange exchange) throws JsonProcessingException {
    ObjectMapper json = new ObjectMapper();
    JsonNode messages = json.readTree(exchange.requestBody()).path("messages");
    for (JsonNode block : messages.get(messages.size() - 1).path("content")) {
      if (block.path("type").asText().equals("tool_result")) {
        String label = block.path("is_error").asBoolean() ? "error  " : "tool   ";
        System.out.println(label + block.path("content").asText());
      }
    }
    for (JsonNode block : json.readTree(exchange.responseBody()).path("content")) {
      System.out.println(
          block.has("text")
              ? "model  " + block.path("text").asText()
              : "model  " + block.path("name").asText() + " " + block.path("input"));
    }
  }
}
