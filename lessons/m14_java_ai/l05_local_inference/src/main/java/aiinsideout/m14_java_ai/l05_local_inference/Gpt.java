package aiinsideout.m14_java_ai.l05_local_inference;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;

/** The forward pass of a GPT, in plain Java. It reads one token at a time. */
final class Gpt {
  /** A matrix and the numbers added after it. */
  private record Linear(Matrix weight, float[] bias) {
    float[] apply(float[] x) {
      return add(weight.times(x), bias);
    }
  }

  private record Norm(float[] weight, float[] bias) {
    // region: norm
    /** Shifts and scales a vector to mean 0 and variance 1, then applies the learned scale. */
    float[] apply(float[] x) {
      double mean = 0;
      for (float v : x) mean += v;
      mean /= x.length;
      double variance = 0;
      for (float v : x) variance += (v - mean) * (v - mean);
      double scale = 1 / Math.sqrt(variance / x.length + 1e-5);
      float[] y = new float[x.length];
      for (int i = 0; i < x.length; i++) {
        y[i] = (float) ((x[i] - mean) * scale) * weight[i] + bias[i];
      }
      return y;
    }
    // endregion
  }

  private record Block(
      Norm norm1, Linear query, Linear key, Linear value, Linear project,
      Norm norm2, Linear widen, Linear narrow) {}

  private final Matrix.Plain tokens;
  private final Matrix.Plain positions;
  private final List<Block> blocks = new ArrayList<>();
  private final Norm lastNorm;
  private final Matrix logits;
  private final int heads;

  Gpt(ModelFile file, Function<Matrix.Plain, Matrix> layout) {
    heads = file.heads;
    tokens = file.matrix("wte.weight");
    positions = file.matrix("wpe.weight");
    for (int i = 0; i < file.layers; i++) {
      String b = "blocks." + i;
      blocks.add(
          new Block(
              norm(file, b + ".ln1"),
              linear(file, layout, b + ".attn.query"),
              linear(file, layout, b + ".attn.key"),
              linear(file, layout, b + ".attn.value"),
              linear(file, layout, b + ".attn.proj"),
              norm(file, b + ".ln2"),
              linear(file, layout, b + ".mlp.fc"),
              linear(file, layout, b + ".mlp.proj")));
    }
    lastNorm = norm(file, "ln_f");
    logits = layout.apply(file.matrix("lm_head.weight"));
  }

  Session start() {
    return new Session();
  }

  /** One text being read. It remembers the keys and values of every token: the KV cache. */
  final class Session {
    private final List<List<float[]>> keys = new ArrayList<>();
    private final List<List<float[]>> values = new ArrayList<>();
    private int position = 0;
    private long multiplications = 0;

    private Session() {
      for (int i = 0; i < blocks.size(); i++) {
        keys.add(new ArrayList<>());
        values.add(new ArrayList<>());
      }
    }

    // region: read
    /** Reads the next token. Returns the vector that comes out of the last block. */
    float[] read(int token) {
      if (position == positions.rows()) {
        throw new IllegalStateException("The model reads at most " + position + " tokens");
      }
      float[] x = add(row(tokens, token), row(positions, position)); // what it is, where it is
      for (int i = 0; i < blocks.size(); i++) {
        Block block = blocks.get(i);
        x = add(x, attention(i, block.norm1().apply(x)));
        float[] wide = apply(block.widen(), block.norm2().apply(x));
        for (int j = 0; j < wide.length; j++) wide[j] = gelu(wide[j]);
        x = add(x, apply(block.narrow(), wide));
      }
      position++;
      return x;
    }

    /** One logit for every token that could come next. */
    float[] logitsAfter(float[] x) {
      multiplications += (long) logits.rows() * logits.columns();
      return logits.times(lastNorm.apply(x));
    }

    // endregion

    // region: attention
    private float[] attention(int layer, float[] x) {
      Block block = blocks.get(layer);
      float[] query = apply(block.query(), x);
      keys.get(layer).add(apply(block.key(), x)); // only the new token's: the rest is here
      values.get(layer).add(apply(block.value(), x));

      int size = x.length / heads;
      float[] mixed = new float[x.length];
      for (int head = 0; head < heads; head++) {
        int from = head * size;
        float[] weights = new float[position + 1];
        for (int t = 0; t <= position; t++) {
          float[] key = keys.get(layer).get(t);
          float match = 0;
          for (int i = from; i < from + size; i++) match += query[i] * key[i];
          weights[t] = match / (float) Math.sqrt(size);
        }
        softmax(weights);
        for (int t = 0; t <= position; t++) {
          float[] value = values.get(layer).get(t);
          for (int i = from; i < from + size; i++) mixed[i] += weights[t] * value[i];
        }
      }
      multiplications += 2L * x.length * (position + 1);
      return apply(block.project(), mixed);
    }

    // endregion

    private float[] apply(Linear linear, float[] x) {
      multiplications += (long) linear.weight().rows() * linear.weight().columns();
      return linear.apply(x);
    }

    /** Multiplications in matrices and attention so far. Norms and the like are left out. */
    long multiplications() {
      return multiplications;
    }
  }

  static void softmax(float[] x) {
    float max = Float.NEGATIVE_INFINITY;
    for (float v : x) max = Math.max(max, v);
    double sum = 0;
    for (int i = 0; i < x.length; i++) {
      x[i] = (float) Math.exp(x[i] - max);
      sum += x[i];
    }
    for (int i = 0; i < x.length; i++) x[i] /= (float) sum;
  }

  private static float gelu(float x) {
    return (float) (0.5 * x * (1 + Math.tanh(Math.sqrt(2 / Math.PI) * (x + 0.044715 * x * x * x))));
  }

  private static float[] add(float[] a, float[] b) {
    float[] sum = new float[a.length];
    for (int i = 0; i < a.length; i++) sum[i] = a[i] + b[i];
    return sum;
  }

  private static float[] row(Matrix.Plain m, int row) {
    return java.util.Arrays.copyOfRange(m.w(), row * m.columns(), (row + 1) * m.columns());
  }

  private static Norm norm(ModelFile file, String name) {
    return new Norm(file.vector(name + ".weight"), file.vector(name + ".bias"));
  }

  private static Linear linear(
      ModelFile file, Function<Matrix.Plain, Matrix> layout, String name) {
    return new Linear(
        layout.apply(file.matrix(name + ".weight")), file.vector(name + ".bias"));
  }
}
