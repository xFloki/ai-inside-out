package aiinsideout.m14_java_ai.l03_tools_and_agents;

import static org.junit.jupiter.api.Assertions.assertEquals;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Predicate;
import org.junit.jupiter.api.Test;

/** The solution of the exercise on the page. */
class ApprovalExerciseTest {
  record BuyItem(String item, int quantity) {}

  // region: ask-first
  static <A extends Record> Tool<A> askFirst(Tool<A> tool, Predicate<A> approve) {
    return new Tool<>(
        tool.name(),
        tool.description(),
        tool.arguments(),
        arguments -> {
          if (!approve.test(arguments)) {
            throw new ToolError("The player said no. Do not ask again.");
          }
          return tool.code().apply(arguments);
        });
  }

  // endregion

  // region: ask-first-test
  @Test
  void nothingIsBoughtWithoutAYes() throws Exception {
    List<BuyItem> bought = new ArrayList<>();
    Tool<BuyItem> buy =
        new Tool<>("buy_item", "Buys an item.", BuyItem.class, bought::add);
    Predicate<BuyItem> onlySmall = order -> order.quantity() <= 5;
    Toolbox toolbox = new Toolbox(List.of(askFirst(buy, onlySmall)));

    toolbox.run("buy_item", json("{\"item\":\"ice core\",\"quantity\":2}"));
    var refused =
        toolbox.run("buy_item", json("{\"item\":\"ice core\",\"quantity\":99}"));

    assertEquals(List.of(new BuyItem("ice core", 2)), bought);
    assertEquals("The player said no. Do not ask again.", refused.content());
  }

  // endregion

  private static JsonNode json(String text) throws Exception {
    return new ObjectMapper().readTree(text);
  }
}
