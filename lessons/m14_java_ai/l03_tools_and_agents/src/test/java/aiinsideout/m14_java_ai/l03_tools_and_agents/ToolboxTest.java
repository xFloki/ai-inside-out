package aiinsideout.m14_java_ai.l03_tools_and_agents;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import org.junit.jupiter.api.Test;

class ToolboxTest {
  private static final ObjectMapper JSON = new ObjectMapper();
  private final Toolbox toolbox = Game.toolbox();

  private Toolbox.Result run(String tool, String input) throws Exception {
    return toolbox.run(tool, JSON.readTree(input));
  }

  private void assertError(String message, String tool, String input) throws Exception {
    assertEquals(new Toolbox.Result(message, true), run(tool, input));
  }

  @Test
  void aRecordBecomesASchema() throws Exception {
    JsonNode expected =
        JSON.readTree(
            """
            {"type": "object",
             "properties": {
               "item": {"type": "string", "description": "Singular and lower case, for example oak log"},
               "quantity": {"type": "integer", "description": "How many to buy, 1 or more"}},
             "required": ["item", "quantity"]}""");
    assertEquals(expected, Schemas.of(Game.AuctionPrice.class));
  }

  @Test
  void aTypeWithoutASchemaIsRefusedAtStartup() {
    record Bad(Object anything) {}
    assertThrows(IllegalArgumentException.class, () -> Schemas.of(Bad.class));
  }

  @Test
  void aCallReturnsTheResultAsJson() throws Exception {
    assertEquals(
        new Toolbox.Result("{\"item\":\"ice core\",\"quantity\":2,\"gold\":90}", false),
        run("auction_price", "{\"item\":\"ice core\",\"quantity\":2}"));
  }

  @Test
  void everyMistakeComesBackAsASentence() throws Exception {
    assertError(
        "quantity must be 10000 or less, but got 100000000.",
        "auction_price",
        "{\"item\":\"ice core\",\"quantity\":100000000}");
    assertError("Missing argument: quantity.", "auction_price", "{\"item\":\"ice core\"}");
    assertError(
        "Missing argument: quantity.", "auction_price", "{\"item\":\"ice core\",\"quantity\":null}");
    assertError(
        "Argument quantity must be of type integer, but got \"two\".",
        "auction_price",
        "{\"item\":\"ice core\",\"quantity\":\"two\"}");
    assertError(
        "Argument quantity must be of type integer, but got 1.5.",
        "auction_price",
        "{\"item\":\"ice core\",\"quantity\":1.5}");
    assertError(
        "Argument item must be of type string, but got 7.",
        "auction_price",
        "{\"item\":7,\"quantity\":2}");
    assertError(
        "Unknown argument: server.",
        "auction_price",
        "{\"item\":\"ice core\",\"quantity\":2,\"server\":\"EU\"}");
    assertError(
        "quantity must be 1 or more, but got 0.",
        "auction_price",
        "{\"item\":\"ice core\",\"quantity\":0}");
    assertError(
        "No item called Ice Cores. Items: ice core, iron bar, oak log.",
        "auction_price",
        "{\"item\":\"Ice Cores\",\"quantity\":2}");
    assertError("No tool called buy. Tools: [find_recipe, count_item, auction_price]", "buy", "{}");
  }

  /** URI.create throws an IllegalArgumentException with the whole address in its message. */
  @Test
  void anUnexpectedExceptionDoesNotReachTheModel() {
    Tool<Game.FindRecipe> broken =
        new Tool<>(
            "broken",
            "Fails.",
            Game.FindRecipe.class,
            a -> java.net.URI.create("jdbc://db-7/prod password=" + a.item()));
    var result = new Toolbox(List.of(broken)).run("broken", JSON.createObjectNode().put("item", "x"));
    assertEquals(new Toolbox.Result("The tool failed. Do not retry it.", true), result);
  }

  /** The reason parse() checks for missing arguments itself. */
  @Test
  void plainJackson2FillsAMissingIntWithZero() throws Exception {
    assertEquals(
        new Game.AuctionPrice("ice core", 0),
        JSON.readValue("{\"item\":\"ice core\"}", Game.AuctionPrice.class));
    assertEquals(
        new Game.AuctionPrice("ice core", 1),
        JSON.readValue("{\"item\":\"ice core\",\"quantity\":1.9}", Game.AuctionPrice.class));
  }
}
