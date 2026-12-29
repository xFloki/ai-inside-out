package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** The document of this lesson: the runbook of Larkspur, a service that does not exist. */
public final class Runbook {
  private Runbook() {}

  static List<Chunk> chunks() {
    try (InputStream in = Runbook.class.getResourceAsStream("runbook.md")) {
      return split(new String(in.readAllBytes(), StandardCharsets.UTF_8));
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
  }

  // region: split
  /** One chunk per section: the document's author already decided what belongs together. */
  static List<Chunk> split(String markdown) {
    List<Chunk> chunks = new ArrayList<>();
    String[] sections = markdown.split("(?m)^## ");
    for (int i = 1; i < sections.length; i++) { // sections[0] is the text before the first heading
      String[] titleAndText = sections[i].split("\n", 2);
      chunks.add(new Chunk(i - 1, titleAndText[0].strip(), titleAndText[1].strip()));
    }
    return chunks;
  }
  // endregion
}
