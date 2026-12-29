package aiinsideout.m14_java_ai.l05_local_inference;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import aiinsideout.common.DataExport;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Path;
import java.util.Random;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

class GptTest {
  private static final Path GPT = DataExport.dataRoot().resolve(ModelFile.GPT);
  private static ModelFile file;

  @BeforeAll
  static void load() throws IOException {
    file = new ModelFile(GPT, "step_08000");
  }

  private static float[] logits(Gpt gpt, int[] tokens) {
    Gpt.Session session = gpt.start();
    float[] x = null;
    for (int token : tokens) {
      x = session.read(token);
    }
    return session.logitsAfter(x);
  }

  @Test
  void theLogitsAreTheOnesPythonComputes() throws IOException {
    JsonNode reference =
        new ObjectMapper().readTree(GPT.resolve("reference.json").toFile()).path("data");
    for (JsonNode checkpoint : reference.path("checkpoints")) {
      var model = new ModelFile(GPT, checkpoint.path("name").asText());
      int[] tokens = model.encode(reference.path("prompt").asText());
      float[] logits = logits(new Gpt(model, m -> m), tokens);
      for (int i = 0; i < logits.length; i++) {
        assertEquals(checkpoint.path("logits_last").get(i).asDouble(), logits[i], 1e-3);
      }
    }
  }

  @Test
  void lanesGiveTheSameNumbersUpToRounding() {
    int[] tokens = file.encode("But soft, what light");
    assertArrayEquals(
        logits(new Gpt(file, m -> m), tokens), logits(new Gpt(file, Benchmark::lanes), tokens), 1e-3f);
  }

  @Test
  void aSmallMatrixByHand() {
    var plain = new Matrix.Plain(2, 3, new float[] {1, 2, 3, 4, 5, 6});
    float[] x = {1, 0, 2};
    assertArrayEquals(new float[] {7, 16}, plain.times(x));
    assertArrayEquals(new float[] {7, 16}, Benchmark.lanes(plain).times(x));
  }

  @Test
  void lanesHandleColumnsThatDoNotFillTheLastVector() {
    var random = new Random(0);
    var w = new float[5 * 37];
    var x = new float[37];
    for (int i = 0; i < w.length; i++) w[i] = random.nextFloat();
    for (int i = 0; i < x.length; i++) x[i] = random.nextFloat();
    var plain = new Matrix.Plain(5, 37, w);
    assertArrayEquals(plain.times(x), Benchmark.lanes(plain).times(x), 1e-4f);
  }

  @Test
  void theFirstTokenCostsAboutOneMultiplicationPerWeight() {
    assertEquals(826_368, file.parameters());
    Gpt.Session session = new Gpt(file, m -> m).start();
    float[] x = session.read(0);
    // 4 blocks: four 128 x 128 matrices, two of 128 x 512, and attention to one position.
    assertEquals(4 * (4 * 128 * 128 + 2 * 128 * 512 + 2 * 128), session.multiplications());
    session.logitsAfter(x);
    assertEquals(787_456 + 65 * 128, session.multiplications());
  }

  @Test
  void theTextIsTheSameWithAndWithoutTheCache() {
    var gpt = new Gpt(file, Benchmark::lanes);
    String remembered = new Writer(gpt, file).write("ROMEO:\n", 120, 0.8f, new Random(0));
    assertEquals(remembered, Benchmark.forgetful(gpt, file));
  }

  @Test
  void theModelSaysWhatItCannotRead() {
    assertThrows(IllegalArgumentException.class, () -> file.encode("héllo"));
    var writer = new Writer(new Gpt(file, m -> m), file);
    assertThrows(
        IllegalStateException.class, () -> writer.write("A", 128, 0.8f, new Random(0)));
  }

  /** The page says that a sum over floats may not be reordered. This is why. */
  @Test
  void floatSumsDependOnTheOrder() {
    assertEquals(1f, (1e8f + -1e8f) + 1f);
    assertEquals(0f, 1e8f + (-1e8f + 1f));
  }
}
