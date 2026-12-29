package aiinsideout.m14_java_ai.l01_calling_models;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class ExportTest {

  @Test
  void theExportIsTheSameOnEveryRun() {
    String first = MessagesClient.toJson(Export.build());
    String second = MessagesClient.toJson(Export.build());

    assertEquals(first, second);
  }

  @Test
  void resendingTheHistoryCostsMoreInputTokensThanForgettingIt() {
    Export.Wire wire = Export.build();

    assertEquals(3, wire.withHistory().turns().size());
    assertEquals(3, wire.withoutHistory().turns().size());
    assertTrue(wire.withHistory().totalInputTokens() > wire.withoutHistory().totalInputTokens());
    assertEquals(
        wire.withHistory().turns().get(0).inputTokens(),
        wire.withoutHistory().turns().get(0).inputTokens(),
        "the first request is the same in both runs");
    assertEquals("message_start", wire.stream().events().get(0).event());
    assertEquals("message_stop", wire.stream().events().getLast().event());
  }
}
