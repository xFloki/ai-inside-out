package aiinsideout.m14_java_ai.l05_local_inference;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;

/**
 * The files of the course's GPT (module 4, lesson 5): a vocabulary, a list of named arrays and
 * 826,368 bytes. PyTorch trained the model, and Python wrote the files.
 */
final class ModelFile {
  static final String GPT = "m04_transformer/l05_build_a_gpt";

  final int layers;
  final int heads;
  final int width;
  final int maxPositions;
  final Vocabulary vocabulary;
  private final Map<String, Matrix.Plain> arrays = new HashMap<>();

  // region: load
  ModelFile(Path folder, String name) throws IOException {
    var json = new ObjectMapper();
    JsonNode model = json.readTree(folder.resolve("model.json").toFile()).path("data");
    layers = model.path("config").path("n_layer").asInt();
    heads = model.path("config").path("n_head").asInt();
    width = model.path("config").path("d_model").asInt();
    maxPositions = model.path("config").path("block_size").asInt();
    var characters = new StringBuilder();
    model.path("vocab").forEach(character -> characters.append(character.asText()));
    vocabulary = new Vocabulary(characters.toString());

    byte[] bytes = Files.readAllBytes(folder.resolve(name + ".bin"));
    JsonNode index = json.readTree(folder.resolve(name + ".tensors.json").toFile());
    for (var entry : index.path("tensors").properties()) {
      JsonNode shape = entry.getValue().path("shape");
      int columns = shape.path(shape.size() - 1).asInt();
      int offset = entry.getValue().path("offset").asInt();
      float scale = (float) index.path("meta").path("scales").path(entry.getKey()).asDouble();
      float[] weights = new float[entry.getValue().path("byteLength").asInt()];
      for (int i = 0; i < weights.length; i++) {
        weights[i] = bytes[offset + i] * scale; // one signed byte per weight
      }
      arrays.put(entry.getKey(), new Matrix.Plain(weights.length / columns, columns, weights));
    }
  }

  // endregion

  Matrix.Plain matrix(String name) {
    Matrix.Plain matrix = arrays.get(name);
    if (matrix == null) {
      throw new IllegalArgumentException("The model file has no array called " + name);
    }
    return matrix;
  }

  float[] vector(String name) {
    return matrix(name).w();
  }

  int parameters() {
    return arrays.values().stream().mapToInt(array -> array.w().length).sum();
  }

  int[] encode(String text) {
    return vocabulary.encode(text);
  }

  /** The characters the model knows. A token is a position in this list. */
  record Vocabulary(String characters) {
    char charAt(int token) {
      return characters.charAt(token);
    }

    int[] encode(String text) {
      int[] tokens = text.chars().map(characters::indexOf).toArray();
      for (int i = 0; i < tokens.length; i++) {
        if (tokens[i] < 0) {
          throw new IllegalArgumentException("The model does not know '" + text.charAt(i) + "'");
        }
      }
      return tokens;
    }
  }
}
