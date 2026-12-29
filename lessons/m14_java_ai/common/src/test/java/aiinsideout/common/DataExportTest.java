package aiinsideout.common;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class DataExportTest {

  @TempDir Path dir;

  @BeforeEach
  void redirect() {
    System.setProperty("aio.data.dir", dir.toString());
  }

  @AfterEach
  void restore() {
    System.clearProperty("aio.data.dir");
  }

  record Point(double x, double y) {}

  @Test
  void writesTheSameFormatAsThePythonLessons() throws Exception {
    Map<String, Object> data = new LinkedHashMap<>();
    data.put("points", List.of(new Point(1.0 / 3.0, 2.0)));
    data.put("label", "café");
    data.put("bad", Double.NaN);

    Path file = DataExport.writeJson("m14_java_ai/l01_calling_models", "example", data, 0, DataExportTest.class);

    assertEquals(dir.resolve("m14_java_ai/l01_calling_models/example.json"), file);
    assertEquals(
        "{\"meta\":{\"format\":\"aio-data/1\",\"lesson\":\"m14_java_ai/l01_calling_models\","
            + "\"generator\":\"aiinsideout.common.DataExportTest\",\"seed\":0},"
            + "\"data\":{\"points\":[{\"x\":0.33333,\"y\":2.0}],\"label\":\"café\",\"bad\":null}}\n",
        Files.readString(file));
  }

  @Test
  void isByteForByteReproducible() throws Exception {
    double[] values = {0.1 + 0.2, Math.PI, 1e-9};
    Path file = DataExport.writeJson("m14_java_ai/l01_calling_models", "run", values, 7, DataExportTest.class);
    byte[] first = Files.readAllBytes(file);
    DataExport.writeJson("m14_java_ai/l01_calling_models", "run", values, 7, DataExportTest.class);
    assertArrayEquals(first, Files.readAllBytes(file));
  }

  @Test
  void refusesIdsAndNamesThatWouldEscapeTheDataFolder() {
    assertThrows(
        IllegalArgumentException.class,
        () -> DataExport.writeJson("../etc", "example", 1, 0, DataExportTest.class));
    assertThrows(
        IllegalArgumentException.class,
        () -> DataExport.writeJson("m14_java_ai/l01_calling_models", "../x", 1, 0, DataExportTest.class));
  }
}
