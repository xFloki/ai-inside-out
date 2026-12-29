package aiinsideout.m14_java_ai.l05_local_inference;

import java.util.Random;

/** Turns logits into text: read the prompt, pick a character, read it, pick the next. */
final class Writer {
  private final Gpt gpt;
  private final ModelFile.Vocabulary vocabulary; // not the whole file, which holds all the floats

  Writer(Gpt gpt, ModelFile file) {
    this.gpt = gpt;
    vocabulary = file.vocabulary;
  }

  // region: write
  String write(String prompt, int length, float temperature, Random random) {
    Gpt.Session session = gpt.start();
    float[] x = null;
    for (int token : vocabulary.encode(prompt)) {
      x = session.read(token);
    }
    var text = new StringBuilder(prompt);
    for (int i = 0; i < length; i++) {
      int next = pick(session.logitsAfter(x), temperature, random);
      text.append(vocabulary.charAt(next));
      x = session.read(next);
    }
    return text.toString();
  }

  // endregion

  // region: pick
  /** Logits become probabilities. A lower temperature makes the likely characters likelier. */
  static float[] probabilities(float[] logits, float temperature) {
    float[] probabilities = logits.clone();
    for (int i = 0; i < probabilities.length; i++) probabilities[i] /= temperature;
    Gpt.softmax(probabilities);
    return probabilities;
  }

  static int pick(float[] logits, float temperature, Random random) {
    float[] probabilities = probabilities(logits, temperature);
    double left = random.nextDouble();
    for (int i = 0; i < probabilities.length; i++) {
      left -= probabilities[i];
      if (left < 0) {
        return i;
      }
    }
    return probabilities.length - 1;
  }
  // endregion
}
