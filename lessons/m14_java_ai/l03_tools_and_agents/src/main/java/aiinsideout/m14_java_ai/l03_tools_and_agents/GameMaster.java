package aiinsideout.m14_java_ai.l03_tools_and_agents;

import aiinsideout.common.ScriptedModelServer.Block;
import aiinsideout.common.ScriptedModelServer.Reply;
import aiinsideout.common.ScriptedModelServer.ToolUse;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

/**
 * The scripted stand-in for the model. It decides each step from the tool results in the request
 * and takes every number from them. The decisions are written by hand; a real model makes its own.
 */
final class GameMaster {
  static final String CRAFT = "How much gold does Ada still need for a Frostblade?";
  static final String PRICE = "What do two ice cores cost?";
  static final String LOOP = "Tell me when ice cores drop below 40 gold.";

  private static final ObjectMapper JSON = new ObjectMapper();

  private GameMaster() {}

  /** A tool result as the model sees it. */
  private record Seen(String content) {
    JsonNode json() {
      try {
        return JSON.readTree(content);
      } catch (JsonProcessingException e) {
        throw new IllegalStateException("Not JSON: " + content, e);
      }
    }
  }

  static Reply reply(JsonNode request) {
    List<Seen> seen = new ArrayList<>();
    for (JsonNode message : request.path("messages")) {
      for (JsonNode block : message.path("content")) {
        if (block.path("type").asText().equals("tool_result")) {
          JsonNode content = block.path("content");
          String text = content.isTextual() ? content.asText() : content.path(0).path("text").asText();
          seen.add(new Seen(text));
        }
      }
    }
    String conversation = request.path("messages").toString();
    if (conversation.contains(CRAFT)) return craft(seen);
    if (conversation.contains(PRICE)) return price(seen);
    if (conversation.contains(LOOP)) return priceCall("ice core", 1);
    throw new IllegalArgumentException("The script does not know this question.");
  }

  private static Reply craft(List<Seen> seen) {
    if (seen.isEmpty()) {
      return Reply.toolUse("find_recipe", Map.of("item", "Frostblade"));
    }
    if (seen.size() == 1) {
      List<Block> calls = new ArrayList<>();
      seen.get(0).json().path("needs").fieldNames().forEachRemaining(
          item -> calls.add(new ToolUse("count_item", ordered("player", "Ada", "item", item))));
      return Reply.of(calls.toArray(Block[]::new));
    }
    if (seen.size() == 3) {
      JsonNode needs = seen.get(0).json().path("needs");
      List<Block> calls = new ArrayList<>();
      for (Seen bag : seen.subList(1, 3)) {
        String item = bag.json().path("item").asText();
        int missing = needs.path(item).asInt() - bag.json().path("count").asInt();
        if (missing > 0) {
          calls.add(new ToolUse("auction_price", ordered("item", item, "quantity", missing)));
        }
      }
      return Reply.of(calls.toArray(Block[]::new));
    }
    JsonNode price = seen.get(3).json();
    return Reply.text(
        "%d gold. Ada has the iron bars, but needs %d ice cores."
            .formatted(price.path("gold").asInt(), price.path("quantity").asInt()));
  }

  private static Reply price(List<Seen> seen) {
    if (seen.isEmpty()) {
      return priceCall("Ice Cores", 2);
    }
    Seen last = seen.getLast();
    if (!last.content().startsWith("{")) {
      return priceCall(nameFrom(last.content(), "ice cores"), 2);
    }
    return Reply.text("Two ice cores cost %d gold today.".formatted(last.json().path("gold").asInt()));
  }

  /** Picks the known name that the wanted one starts with, from "Items: a, b, c." in an error. */
  private static String nameFrom(String error, String wanted) {
    String list = error.substring(error.indexOf("Items: ") + "Items: ".length(), error.length() - 1);
    return Arrays.stream(list.split(", ")).filter(wanted::startsWith).findFirst().orElseThrow();
  }

  private static Reply priceCall(String item, int quantity) {
    return Reply.of(new ToolUse("auction_price", ordered("item", item, "quantity", quantity)));
  }

  private static Map<String, Object> ordered(String k1, Object v1, String k2, Object v2) {
    Map<String, Object> map = new java.util.LinkedHashMap<>();
    map.put(k1, v1);
    map.put(k2, v2);
    return map;
  }
}
