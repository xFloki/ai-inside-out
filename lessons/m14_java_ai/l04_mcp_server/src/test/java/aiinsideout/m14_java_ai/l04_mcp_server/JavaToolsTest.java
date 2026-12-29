package aiinsideout.m14_java_ai.l04_mcp_server;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import org.junit.jupiter.api.Test;

class JavaToolsTest {
  private static final ObjectMapper JSON = new ObjectMapper();
  private final JavaTools tools = new JavaTools(new AuctionHouse());

  @Test
  void onlyExposedMethodsAreTools() {
    assertEquals(
        List.of("auctionPrice", "itemsUpTo"),
        tools.describeAll().stream().map(tool -> tool.path("name").asText()).toList());
    assertFalse(tools.has("closeForMaintenance"));
    assertFalse(tools.has("hashCode"));
  }

  @Test
  void theSchemaComesFromTheSignature() throws Exception {
    JsonNode expected =
        JSON.readTree(
            """
            {"type": "object",
             "properties": {
               "item": {"type": "string",
                        "description": "Singular and lower case, for example oak log"},
               "quantity": {"type": "integer", "description": "How many to buy, 1 or more"}},
             "required": ["item", "quantity"]}
            """);
    assertEquals(expected, tools.describeAll().getFirst().path("inputSchema"));
  }

  @Test
  void wrongArgumentsAreExplainedNotConverted() throws Exception {
    assertEquals(
        "Argument quantity must match {\"type\":\"integer\"}, but got nothing.",
        messageFor("{\"item\": \"oak log\"}"));
    assertEquals(
        "Argument quantity must match {\"type\":\"integer\"}, but got \"2\".",
        messageFor("{\"item\": \"oak log\", \"quantity\": \"2\"}"));
    assertEquals(
        "Argument quantity must match {\"type\":\"integer\"}, but got 2.5.",
        messageFor("{\"item\": \"oak log\", \"quantity\": 2.5}"));
  }

  @Test
  void aWholeNumberMayBeWrittenWithADecimalPoint() throws Exception {
    JsonNode given = JSON.readTree("{\"item\": \"oak log\", \"quantity\": 2.0}");
    assertEquals(2, tools.call("auctionPrice", given).path("quantity").asInt());
  }

  @Test
  void twoToolsCannotShareAName() {
    assertThrows(IllegalArgumentException.class, () -> new JavaTools(new Overloaded()));
  }

  private String messageFor(String arguments) throws Exception {
    JsonNode json = JSON.readTree(arguments);
    return assertThrows(ToolError.class, () -> tools.call("auctionPrice", json)).getMessage();
  }

  public static final class Overloaded {
    @Expose("one")
    public int size(@Expose("a") int a) {
      return a;
    }

    @Expose("two")
    public int size(@Expose("b") String b) {
      return b.length();
    }
  }
}
