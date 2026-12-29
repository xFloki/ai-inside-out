package aiinsideout.m14_java_ai.l03_tools_and_agents;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonMappingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.MapperFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.cfg.CoercionAction;
import com.fasterxml.jackson.databind.cfg.CoercionInputShape;
import com.fasterxml.jackson.databind.json.JsonMapper;
import com.fasterxml.jackson.databind.type.LogicalType;
import java.lang.reflect.RecordComponent;
import java.util.function.Function;

// region: tool
/**
 * A method the model may ask for.
 *
 * @param description what it does, written for the model
 * @param arguments the record that holds its arguments
 */
record Tool<A extends Record>(
    String name, String description, Class<A> arguments, Function<A, Object> code) {

  Object call(JsonNode input) {
    return code.apply(parse(input));
  }

  // endregion

  private static final ObjectMapper JSON =
      JsonMapper.builder()
          .disable(MapperFeature.ALLOW_COERCION_OF_SCALARS)
          .disable(DeserializationFeature.ACCEPT_FLOAT_AS_INT)
          .withCoercionConfig(
              LogicalType.Textual,
              text -> {
                text.setCoercion(CoercionInputShape.Integer, CoercionAction.Fail);
                text.setCoercion(CoercionInputShape.Float, CoercionAction.Fail);
                text.setCoercion(CoercionInputShape.Boolean, CoercionAction.Fail);
              })
          .build();

  // region: parse
  /** JSON to record. Every problem becomes one sentence the model can act on. */
  A parse(JsonNode input) {
    for (RecordComponent component : arguments.getRecordComponents()) {
      if (!input.hasNonNull(component.getName())) {
        throw new ToolError("Missing argument: " + component.getName() + ".");
      }
    }
    try {
      return JSON.convertValue(input, arguments);
    } catch (IllegalArgumentException e) {
      throw new ToolError(explain(input, e));
    }
  }

  // endregion

  private String explain(JsonNode input, IllegalArgumentException e) {
    if (e.getCause() instanceof JsonMappingException problem && !problem.getPath().isEmpty()) {
      String field = problem.getPath().getFirst().getFieldName();
      for (RecordComponent component : arguments.getRecordComponents()) {
        if (component.getName().equals(field)) {
          return "Argument %s must be of type %s, but got %s."
              .formatted(field, Schemas.jsonType(component.getType()), input.get(field));
        }
      }
      return "Unknown argument: " + field + ".";
    }
    return "The arguments do not fit the schema.";
  }
}
