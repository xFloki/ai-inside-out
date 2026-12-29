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
  private final List<Message> history = new ArrayList<>();

  public Conversation(MessagesClient client, String system) {
    this.client = client;
    this.system = system;
  }

  // region: say
  /** Adds your message, sends the whole history, and remembers the answer. */
  public String say(String text) {
    history.add(Message.user(text));
    // The whole history, every time.
    MessagesClient.Response response = client.send(system, history);
    history.add(Message.assistant(response.text()));
    return response.text();
  }

  // endregion

  /** Everything said so far, oldest first. */
  public List<Message> history() {
    return List.copyOf(history);
  }
}
