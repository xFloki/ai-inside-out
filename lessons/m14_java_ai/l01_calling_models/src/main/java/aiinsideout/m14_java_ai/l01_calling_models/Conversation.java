package aiinsideout.m14_java_ai.l01_calling_models;

import java.util.ArrayList;
import java.util.List;

/**
 * A conversation with memory. The memory lives here, in your process: by default the API
 * keeps nothing between two requests.
 */
public final class Conversation {
  private final MessagesClient client;
  private final String system;
  private List<Message> history = List.of();

  public Conversation(MessagesClient client, String system) {
    this.client = client;
    this.system = system;
  }

  // region: say
  /** Adds your message, sends the whole history, and remembers the answer. */
  public String say(String text) {
    List<Message> messages = new ArrayList<>(history);
    messages.add(Message.user(text));
    // The whole conversation, every time. If this throws, the history is unchanged.
    MessagesClient.Response response = client.send(system, messages);
    if ("refusal".equals(response.stopReason())) {
      throw new IllegalStateException("The model declined, so this turn is not remembered.");
    }
    // Text is enough here. With a real model, send back all its content blocks unchanged.
    messages.add(Message.assistant(response.text()));
    history = messages;
    return response.text();
  }

  // endregion

  /** Everything said so far, oldest first. */
  public List<Message> history() {
    return List.copyOf(history);
  }
}
