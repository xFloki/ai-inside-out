package aiinsideout.m14_java_ai.l05_local_inference;

import static org.junit.jupiter.api.Assertions.assertEquals;

import aiinsideout.common.DataExport;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import org.junit.jupiter.api.Test;

class ExportTest {
  @Test
  void thePageShowsWhatTheCodeDoes() throws IOException {
    ObjectMapper json = new ObjectMapper();
    var file = DataExport.repoRoot().resolve("web/public/data/" + Export.LESSON_ID + "/writing.json");
    JsonNode published = json.readTree(file.toFile()).path("data");
    assertEquals(published, json.readTree(json.writeValueAsString(Export.build())));
  }
}
