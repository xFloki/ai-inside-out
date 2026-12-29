package aiinsideout.m14_java_ai.l05_local_inference;

import aiinsideout.common.DataExport;
import java.io.IOException;
import java.util.Random;

/** Loads the course's GPT and lets it write. */
public final class Demo {
  private Demo() {}

  public static void main(String[] args) throws IOException {
    var file = new ModelFile(DataExport.dataRoot().resolve(ModelFile.GPT), "step_08000");
    System.out.printf("%,d weights, %d blocks%n%n", file.parameters(), file.layers);
    var writer = new Writer(new Gpt(file, m -> m), file);
    System.out.println(writer.write("ROMEO:\n", 120, 0.8f, new Random(0)));
  }
}
