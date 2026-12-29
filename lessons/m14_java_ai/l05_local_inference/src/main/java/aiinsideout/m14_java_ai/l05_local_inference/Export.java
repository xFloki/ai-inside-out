package aiinsideout.m14_java_ai.l05_local_inference;

import aiinsideout.common.DataExport;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.stream.IntStream;

/**
 * Lets the model write 48 characters and records the work for each one, with and without a KV cache.
 *
 * <p>Writes web/public/data/m14_java_ai/l05_local_inference/writing.json. Running it twice gives
 * identical files.
 */
public final class Export {
  static final String LESSON_ID = "m14_java_ai/l05_local_inference";
  static final String PROMPT = "ROMEO:\n";
  static final int LENGTH = 48;

  /** One character the model could write next. The probability is rounded to four decimals. */
  record Candidate(String text, double probability) {}

  /** Work is counted in multiplications. */
  record Step(String text, List<Candidate> top, long withCache, long withoutCache) {}

  private Export() {}

  static Map<String, Object> build() throws IOException {
    var models = DataExport.repoRoot().resolve("web/public/data"); // read here, even in a dry run
    var file = new ModelFile(models.resolve(ModelFile.GPT), "step_08000");
    var gpt = new Gpt(file, m -> m);
    var random = new Random(0);
    var text = new StringBuilder(PROMPT);
    List<Step> steps = new ArrayList<>();

    Gpt.Session remembering = gpt.start();
    for (int i = 0; i < LENGTH; i++) {
      long before = remembering.multiplications();
      int[] unread = file.encode(i == 0 ? PROMPT : text.substring(text.length() - 1));
      float[] logits = logits(remembering, unread);
      long withCache = remembering.multiplications() - before;

      Gpt.Session fresh = gpt.start();
      logits(fresh, file.encode(text.toString()));

      int next = Writer.pick(logits, 0.8f, random);
      String character = String.valueOf(file.vocabulary.charAt(next));
      text.append(character);
      steps.add(
          new Step(character, top(file, logits, next), withCache, fresh.multiplications()));
    }

    Map<String, Object> data = new LinkedHashMap<>();
    data.put("prompt", PROMPT);
    data.put("weights", file.parameters());
    data.put("steps", steps);
    return data;
  }

  private static float[] logits(Gpt.Session session, int[] tokens) {
    float[] x = null;
    for (int token : tokens) {
      x = session.read(token);
    }
    return session.logitsAfter(x);
  }

  /** The five likeliest characters at temperature 0.8, and the picked one if it is not among them. */
  private static List<Candidate> top(ModelFile file, float[] logits, int picked) {
    float[] probabilities = Writer.probabilities(logits, 0.8f);
    List<Integer> ranked =
        IntStream.range(0, probabilities.length)
            .boxed()
            .sorted(Comparator.comparingDouble(i -> -probabilities[i]))
            .toList();
    return ranked.stream()
        .filter(i -> i == picked || ranked.indexOf(i) < 5)
        .map(
            i ->
                new Candidate(
                    String.valueOf(file.vocabulary.charAt(i)),
                    Math.round(probabilities[i] * 1e4) / 1e4))
        .toList();
  }

  public static void main(String[] args) throws IOException {
    System.out.println(
        "wrote " + DataExport.writeJson(LESSON_ID, "writing", build(), 0, Export.class));
  }
}
