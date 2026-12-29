package aiinsideout.m14_java_ai.l01_calling_models;

import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;

/**
 * A parser for the part of the server-sent events format that model APIs use.
 *
 * <p>The format is lines of text. {@code event: name} and {@code data: payload} lines build up one
 * event, and an empty line ends it.
 */
public final class ServerSentEvents {
  private ServerSentEvents() {}

  /** One event: its name and its payload (JSON, for a model API). */
  public record Event(String name, String data) {}

  // region: parse
  /** Groups the lines of a response body into events, lazily, as the lines arrive. */
  public static Stream<Event> parse(Stream<String> lines) {
    String[] name = {"message"}; // the default event name in the format
    List<String> data = new ArrayList<>();
    return lines.mapMulti(
        (line, emit) -> {
          if (line.startsWith("event:")) {
            name[0] = line.substring("event:".length()).strip();
          } else if (line.startsWith("data:")) {
            data.add(line.substring("data:".length()).stripLeading());
          } else if (line.isEmpty() && !data.isEmpty()) {
            emit.accept(new Event(name[0], String.join("\n", data)));
            name[0] = "message";
            data.clear();
          }
        });
  }
  // endregion
}
