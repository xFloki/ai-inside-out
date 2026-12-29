package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import aiinsideout.common.DataExport;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

class ExportTest {

  /** 8-bit kernels differ a little between processors, so scores are compared with a tolerance. */
  @Test
  void thePageShowsWhatTheCodeComputes() throws IOException {
    Path file =
        DataExport.repoRoot().resolve("web/public/data/" + Export.LESSON_ID + "/retrieval.json");
    JsonNode published = new ObjectMapper().readTree(file.toFile()).path("data").path("questions");
    Export.Retrieval computed = Export.build();

    for (int q = 0; q < computed.questions().size(); q++) {
      for (var search : computed.questions().get(q).search().entrySet()) {
        JsonNode ranking = published.get(q).path("search").path(search.getKey()).path("ranking");
        for (Export.Ranked ranked : search.getValue().ranking()) {
          for (JsonNode other : ranking) {
            if (other.path("id").asInt() == ranked.id()) {
              assertEquals(other.path("score").asDouble(), ranked.score(), 0.05);
            }
          }
        }
      }
    }
  }

  @Test
  void moreExcerptsCostMoreTokens() {
    for (Export.QuestionData question : Export.build().questions()) {
      var asked = question.search().get("minilm").asked();
      for (int k = 1; k <= Export.MAX_K; k++) {
        assertTrue(asked.get(k).inputTokens() > asked.get(k - 1).inputTokens());
      }
    }
  }
}
