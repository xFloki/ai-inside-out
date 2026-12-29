package aiinsideout.m14_java_ai.l01_calling_models;

// region: message
/** One turn of a conversation. The API knows two roles here: "user" and "assistant". */
public record Message(String role, String content) {

  public static Message user(String content) {
    return new Message("user", content);
  }

  public static Message assistant(String content) {
    return new Message("assistant", content);
  }
}
// endregion
