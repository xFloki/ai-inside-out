package aiinsideout.m14_java_ai.l03_tools_and_agents;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.lang.reflect.RecordComponent;

/** Turns a record into the JSON Schema that tells a model which arguments a tool takes. */
final class Schemas {
  private static final ObjectMapper JSON = new ObjectMapper();

  private Schemas() {}

  // region: schema
  static ObjectNode of(Class<? extends Record> arguments) {
    ObjectNode schema = JSON.createObjectNode().put("type", "object");
    ObjectNode properties = schema.putObject("properties");
    ArrayNode required = schema.putArray("required");
    for (RecordComponent component : arguments.getRecordComponents()) {
      ObjectNode property = properties.putObject(component.getName());
      property.put("type", jsonType(component.getType()));
      Describe description = component.getAnnotation(Describe.class);
      if (description != null) {
        property.put("description", description.value());
      }
      required.add(component.getName());
    }
    return schema;
  }

  static String jsonType(Class<?> type) {
    if (type == String.class) return "string";
    if (type == int.class || type == long.class) return "integer";
    if (type == double.class) return "number";
    if (type == boolean.class) return "boolean";
    throw new IllegalArgumentException("No JSON type for " + type);
  }
  // endregion
}
