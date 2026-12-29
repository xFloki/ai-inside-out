package aiinsideout.m14_java_ai.l05_local_inference;

import aiinsideout.common.DataExport;
import java.io.IOException;
import java.util.Arrays;
import java.util.Random;
import java.util.function.Supplier;

/** Times the same text written in different ways. The numbers depend on your computer. */
public final class Benchmark {
  private static final int LENGTH = 120;

  private Benchmark() {}

  public static void main(String[] args) throws IOException {
    var file = new ModelFile(DataExport.dataRoot().resolve(ModelFile.GPT), "step_08000");
    System.out.printf(
        "Java %s, %d processors, %d characters each%n",
        Runtime.version().feature(), Runtime.getRuntime().availableProcessors(), LENGTH);
    Matrix.Plain matrix = file.matrix("blocks.0.mlp.fc.weight");
    timeMatrix("one matrix, plain", matrix);
    timeMatrix("one matrix, lanes", lanes(matrix));
    var plain = new Gpt(file, m -> m);
    var lanes = new Gpt(file, Benchmark::lanes);
    time("plain, nothing kept", () -> forgetful(plain, file));
    time("plain, KV cache", () -> remembering(plain, file));
    time("lanes, KV cache", () -> remembering(lanes, file));
  }

  static Matrix lanes(Matrix.Plain m) {
    return new Matrix.Lanes(m.rows(), m.columns(), m.w());
  }

  private static void timeMatrix(String name, Matrix matrix) {
    int repeats = 20_000;
    var x = new float[matrix.columns()];
    Arrays.fill(x, 0.5f);
    double seconds =
        median(
            () -> {
              float sum = 0;
              for (int i = 0; i < repeats; i++) sum += matrix.times(x)[0];
              return Float.toString(sum);
            });
    double each = seconds / repeats * 1e6;
    System.out.printf(
        "%-26s %6.1f microseconds for %d x %d%n", name, each, matrix.rows(), matrix.columns());
  }

  private static String remembering(Gpt gpt, ModelFile file) {
    return new Writer(gpt, file).write("ROMEO:\n", LENGTH, 0.8f, new Random(0));
  }

  /** Reads the whole text again for every character, as a program without a cache would. */
  static String forgetful(Gpt gpt, ModelFile file) {
    var random = new Random(0);
    var text = new StringBuilder("ROMEO:\n");
    for (int i = 0; i < LENGTH; i++) {
      Gpt.Session session = gpt.start();
      float[] x = null;
      for (int token : file.encode(text.toString())) {
        x = session.read(token);
      }
      int next = Writer.pick(session.logitsAfter(x), 0.8f, random);
      text.append(file.vocabulary.charAt(next));
    }
    return text.toString();
  }

  private static void time(String name, Supplier<String> work) {
    System.out.printf("%-26s %6.0f characters per second%n", name, LENGTH / median(work));
  }

  /** The first runs let the JIT compiler do its work. The middle one of five more counts. */
  private static double median(Supplier<String> work) {
    for (int i = 0; i < 5; i++) work.get();
    double[] seconds = new double[5];
    for (int i = 0; i < seconds.length; i++) {
      long start = System.nanoTime();
      work.get();
      seconds[i] = (System.nanoTime() - start) / 1e9;
    }
    Arrays.sort(seconds);
    return seconds[2];
  }
}
