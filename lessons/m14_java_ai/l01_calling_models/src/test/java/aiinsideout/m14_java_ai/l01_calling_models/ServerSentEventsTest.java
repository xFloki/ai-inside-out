package aiinsideout.m14_java_ai.l01_calling_models;

import static org.junit.jupiter.api.Assertions.assertEquals;

import aiinsideout.m14_java_ai.l01_calling_models.ServerSentEvents.Event;
import java.util.List;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;

class ServerSentEventsTest {

  @Test
  void anEmptyLineEndsAnEvent() {
    Stream<String> lines =
        Stream.of(
            "event: content_block_delta",
            "data: {\"delta\":{\"text\":\"Hel\"}}",
            "",
            "event: content_block_delta",
            "data: {\"delta\":{\"text\":\"lo\"}}",
            "",
            "event: message_stop",
            "data: {}",
            "");

    List<Event> events = ServerSentEvents.parse(lines).toList();

    assertEquals(3, events.size());
    assertEquals(new Event("content_block_delta", "{\"delta\":{\"text\":\"Hel\"}}"), events.get(0));
    assertEquals("message_stop", events.get(2).name());
  }

  @Test
  void commentsAndUnfinishedEventsAreIgnored() {
    Stream<String> lines = Stream.of(": keep-alive", "", "event: ping", "data: {}");

    assertEquals(List.of(), ServerSentEvents.parse(lines).toList());
  }
}
