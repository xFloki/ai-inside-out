package aiinsideout.m14_java_ai.l04_mcp_server;

/** A problem the model can do something about. Its message is written for the model to read. */
public final class ToolError extends RuntimeException {
  private static final long serialVersionUID = 1L;

  public ToolError(String messageForTheModel) {
    super(messageForTheModel);
  }
}
