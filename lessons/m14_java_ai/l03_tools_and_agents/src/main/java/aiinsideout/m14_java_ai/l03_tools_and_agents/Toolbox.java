package aiinsideout.m14_java_ai.l03_tools_and_agents;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The tools an agent has, by name. An exception in one is a result too. */
final class Toolbox {
  private static final System.Logger LOG = System.getLogger(Toolbox.class.getName());
  private static final ObjectMapper JSON = new ObjectMapper();

  /** What goes back to the model. */
  record Result(String content, boolean isError) {}

  private final Map<String, Tool<?>> tools = new LinkedHashMap<>();

  Toolbox(List<Tool<?>> tools) {
    for (Tool<?> tool : tools) {
      if (this.tools.put(tool.name(), tool) != null) {
        throw new IllegalArgumentException("Two tools are called " + tool.name());
      }
    }
  }

  Collection<Tool<?>> tools() {
    return tools.values();
  }

  // region: run
  Result run(String name, JsonNode input) {
    Tool<?> tool = tools.get(name);
    if (tool == null) {
      return new Result(
          "No tool called " + name + ". Tools: " + tools.keySet(), true);
    }
    try {
      return new Result(JSON.writeValueAsString(tool.call(input)), false);
    } catch (ToolError e) {
      return new Result(e.getMessage(), true);
    } catch (RuntimeException | JsonProcessingException e) {
      LOG.log(System.Logger.Level.WARNING, "Tool " + name + " failed", e);
      return new Result("The tool failed. Do not retry it.", true);
    }
  }
  // endregion
}
