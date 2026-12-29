package aiinsideout.m14_java_ai.l04_mcp_server;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Parameter;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

/** Finds the methods marked with {@link Expose} on an object, describes them and calls them. */
public class JavaTools {
  private static final ObjectMapper JSON = new ObjectMapper();

  private final Object target;
  private final Map<String, Method> methods = new TreeMap<>();

  // region: find
  public JavaTools(Object target) {
    this.target = target;
    for (Method method : target.getClass().getMethods()) {
      if (method.isAnnotationPresent(Expose.class)
          && methods.put(method.getName(), method) != null) {
        throw new IllegalArgumentException("Two exposed methods are called " + method.getName());
      }
    }
  }

  // endregion

  // region: describe
  /** What a client learns about a method: one entry of the answer to tools/list. */
  ObjectNode describe(Method method) {
    ObjectNode tool = JSON.createObjectNode();
    tool.put("name", method.getName());
    tool.put("description", method.getAnnotation(Expose.class).value());
    ObjectNode schema = tool.putObject("inputSchema").put("type", "object");
    ObjectNode properties = schema.putObject("properties");
    ArrayNode required = schema.putArray("required");
    for (Parameter parameter : method.getParameters()) {
      ObjectNode property = schemaOf(parameter.getType());
      property.put("description", parameter.getAnnotation(Expose.class).value());
      properties.set(parameter.getName(), property);
      required.add(parameter.getName());
    }
    return tool;
  }

  // endregion

  public List<ObjectNode> describeAll() {
    return methods.values().stream().map(this::describe).toList();
  }

  public boolean has(String name) {
    return methods.containsKey(name);
  }

  // region: call
  /** Turns the JSON arguments into Java values, calls the method, turns its result into JSON. */
  public JsonNode call(String name, JsonNode arguments) {
    Method method = methods.get(name);
    Object[] values =
        Arrays.stream(method.getParameters()).map(p -> argument(p, arguments)).toArray();
    try {
      return JSON.valueToTree(method.invoke(target, values));
    } catch (InvocationTargetException e) { // the method itself threw
      if (e.getCause() instanceof ToolError error) {
        throw error;
      }
      throw new IllegalStateException(name + " failed", e.getCause());
    } catch (IllegalAccessException e) {
      throw new IllegalStateException(name + " cannot be called", e);
    }
  }

  // endregion

  private Object argument(Parameter parameter, JsonNode arguments) {
    JsonNode given = arguments.path(parameter.getName());
    Object value = convert(given, parameter.getType());
    if (value == null) {
      throw new ToolError(
          "Argument %s must match %s, but got %s."
              .formatted(
                  parameter.getName(),
                  schemaOf(parameter.getType()),
                  given.isMissingNode() ? "nothing" : given));
    }
    return value;
  }

  // region: types
  /** The schema of one Java type. */
  ObjectNode schemaOf(Class<?> type) {
    if (type == String.class) {
      return JSON.createObjectNode().put("type", "string");
    }
    if (type == int.class) {
      return JSON.createObjectNode().put("type", "integer");
    }
    throw new IllegalArgumentException("No schema for " + type);
  }

  /** The Java value of one argument, or null if it does not fit the type. */
  Object convert(JsonNode given, Class<?> type) {
    if (type == String.class && given.isTextual()) {
      return given.textValue();
    }
    if (type == int.class && given.canConvertToExactIntegral() && given.canConvertToInt()) {
      return given.intValue();
    }
    return null;
  }
  // endregion
}
