package aiinsideout.common;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.math.BigDecimal;
import java.math.MathContext;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;

/**
 * Writes the data a lesson page shows, in the same format as the Python lessons.
 *
 * <p>The file goes to {@code web/public/data/<lessonId>/<name>.json} and looks like
 * {@code {"meta":{"format":"aio-data/1","lesson":…,"generator":…,"seed":…},"data":…}}. It is the
 * Java twin of {@code lessons/common/export.py}: floats are rounded to five significant digits and
 * the bytes are the same on every run, so a page can say "real data" and a test can prove it.
 */
public final class DataExport {

  public static final String FORMAT = "aio-data/1";
  private static final int DIGITS = 5;
  private static final Pattern LESSON_ID = Pattern.compile("m\\d{2}_[a-z0-9_]+/[lc]\\d{2}_[a-z0-9_]+");
  private static final Pattern NAME = Pattern.compile("[a-z0-9][a-z0-9_-]*");
  private static final ObjectMapper MAPPER = new ObjectMapper();

  private DataExport() {}

  /**
   * Writes {@code data} (maps, lists, arrays, records, numbers, strings) and returns the file.
   *
   * @param generator the class that exports, for example {@code Export.class}
   */
  public static Path writeJson(String lessonId, String name, Object data, long seed, Class<?> generator) {
    if (!LESSON_ID.matcher(lessonId).matches()) {
      throw new IllegalArgumentException("Not a lesson id: " + lessonId);
    }
    if (!NAME.matcher(name).matches()) {
      throw new IllegalArgumentException("Data file names are lower-case words, got: " + name);
    }
    ObjectNode meta = JsonNodeFactory.instance.objectNode();
    meta.put("format", FORMAT);
    meta.put("lesson", lessonId);
    meta.put("generator", generator.getName());
    meta.put("seed", seed);
    ObjectNode document = JsonNodeFactory.instance.objectNode();
    document.set("meta", meta);
    document.set("data", rounded(MAPPER.valueToTree(data)));

    Path file = dataRoot().resolve(lessonId).resolve(name + ".json");
    try {
      Files.createDirectories(file.getParent());
      Files.write(file, (MAPPER.writeValueAsString(document) + "\n").getBytes(StandardCharsets.UTF_8));
    } catch (IOException e) {
      throw new UncheckedIOException(e);
    }
    return file;
  }

  /** Where data files go: {@code AIO_DATA_DIR} when set (tests), else web/public/data in the repo. */
  public static Path dataRoot() {
    String override = System.getProperty("aio.data.dir", System.getenv("AIO_DATA_DIR"));
    if (override != null && !override.isBlank()) {
      return Path.of(override);
    }
    return repoRoot().resolve("web").resolve("public").resolve("data");
  }

  /** The repository root: the closest parent folder that holds curriculum.json. */
  public static Path repoRoot() {
    for (Path dir = Path.of("").toAbsolutePath(); dir != null; dir = dir.getParent()) {
      if (Files.exists(dir.resolve("curriculum.json"))) {
        return dir;
      }
    }
    throw new IllegalStateException("Run this from inside the ai-inside-out repository.");
  }

  /** Rounds every float to five significant digits; NaN and infinities become null. */
  static JsonNode rounded(JsonNode node) {
    JsonNodeFactory factory = JsonNodeFactory.instance;
    if (node.isObject()) {
      ObjectNode out = factory.objectNode();
      node.properties().forEach(entry -> out.set(entry.getKey(), rounded(entry.getValue())));
      return out;
    }
    if (node.isArray()) {
      ArrayNode out = factory.arrayNode();
      node.forEach(item -> out.add(rounded(item)));
      return out;
    }
    if (node.isFloatingPointNumber()) {
      double value = node.doubleValue();
      if (!Double.isFinite(value)) {
        return factory.nullNode();
      }
      BigDecimal exact = new BigDecimal(value).round(new MathContext(DIGITS)).stripTrailingZeros();
      return factory.numberNode(exact.doubleValue());
    }
    return node;
  }
}
