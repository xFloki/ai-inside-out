package aiinsideout.m14_java_ai.l03_tools_and_agents;

/** A problem the model can do something about. Its message is written for the model to read. */
final class ToolError extends RuntimeException {
  private static final long serialVersionUID = 1L;

  ToolError(String messageForTheModel) {
    super(messageForTheModel);
  }
}
