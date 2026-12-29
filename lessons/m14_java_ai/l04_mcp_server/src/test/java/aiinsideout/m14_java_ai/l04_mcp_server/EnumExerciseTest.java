package aiinsideout.m14_java_ai.l04_mcp_server;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import org.junit.jupiter.api.Test;

/** The solution to the page's exercise: parameters that are Java enums. */
class EnumExerciseTest {
  private static final ObjectMapper JSON = new ObjectMapper();

  public enum Quality {
    COMMON,
    RARE
  }

  public static final class Shop {
    @Expose("Gold for one ore of a quality.")
    public int orePrice(@Expose("Quality of the ore") Quality quality) {
      return quality == Quality.RARE ? 30 : 2;
    }
  }

  // region: enum
  static class EnumTools extends JavaTools {
    EnumTools(Object target) {
      super(target);
    }

    @Override
    ObjectNode schemaOf(Class<?> type) {
      if (!type.isEnum()) {
        return super.schemaOf(type);
      }
      ObjectNode schema = super.schemaOf(String.class);
      var names = schema.putArray("enum");
      for (Object constant : type.getEnumConstants()) {
        names.add(((Enum<?>) constant).name());
      }
      return schema;
    }

    @Override
    Object convert(JsonNode given, Class<?> type) {
      if (!type.isEnum()) {
        return super.convert(given, type);
      }
      for (Object constant : type.getEnumConstants()) {
        if (((Enum<?>) constant).name().equals(given.textValue())) {
          return constant;
        }
      }
      return null; // JavaTools turns this into a sentence for the model
    }
  }

  // endregion

  private final JavaTools tools = new EnumTools(new Shop());

  @Test
  void theSchemaListsTheConstants() throws Exception {
    assertEquals(
        JSON.readTree(
            """
            {"type": "string", "enum": ["COMMON", "RARE"], "description": "Quality of the ore"}
            """),
        tools.describeAll().getFirst().at("/inputSchema/properties/quality"));
  }

  @Test
  void aGoodNameIsConvertedAndAWrongOneIsExplained() throws Exception {
    assertEquals(30, call("{\"quality\": \"RARE\"}").asInt());
    ToolError error = assertThrows(ToolError.class, () -> call("{\"quality\": \"epic\"}"));
    assertEquals(
        "Argument quality must match {\"type\":\"string\",\"enum\":[\"COMMON\",\"RARE\"]},"
            + " but got \"epic\".",
        error.getMessage());
    assertThrows(ToolError.class, () -> call("{}"));
  }

  private JsonNode call(String arguments) throws Exception {
    return tools.call("orePrice", JSON.readTree(arguments));
  }
}
