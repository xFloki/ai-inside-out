package aiinsideout.m14_java_ai.l02_embeddings_and_rag;

/** The three lines of vector math that retrieval needs. */
public final class Vectors {
  private Vectors() {}

  // region: vectors
  static float dot(float[] a, float[] b) {
    if (a.length != b.length) {
      throw new IllegalArgumentException(a.length + " numbers against " + b.length);
    }
    float sum = 0;
    for (int i = 0; i < a.length; i++) {
      sum += a[i] * b[i];
    }
    return sum;
  }

  /** The same direction with length 1. A zero vector stays as it is. */
  static float[] normalize(float[] v) {
    float length = (float) Math.sqrt(dot(v, v));
    float[] unit = new float[v.length];
    for (int i = 0; i < v.length && length > 0; i++) {
      unit[i] = v[i] / length;
    }
    return unit;
  }

  /** Cosine similarity: the dot product once both vectors have length 1. */
  static float cosine(float[] a, float[] b) {
    return dot(normalize(a), normalize(b));
  }
  // endregion
}
