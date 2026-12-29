package aiinsideout.m14_java_ai.l05_local_inference;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

/** The solution to the page's exercise: keep one byte per weight in memory too. */
class BytesExerciseTest {
  // region: bytes
  record Bytes(int rows, int columns, byte[] w, float scale) implements Matrix {
    static Bytes of(Matrix.Plain m) {
      float largest = 0;
      for (float v : m.w()) largest = Math.max(largest, Math.abs(v));
      float scale = largest / 127;
      byte[] w = new byte[m.w().length];
      for (int i = 0; i < w.length; i++) w[i] = (byte) Math.round(m.w()[i] / scale);
      return new Bytes(m.rows(), m.columns(), w, scale);
    }

    @Override
    public float[] times(float[] x) {
      float[] y = new float[rows];
      for (int r = 0; r < rows; r++) {
        float sum = 0;
        for (int c = 0; c < columns; c++) {
          sum += w[r * columns + c] * x[c]; // Java turns the signed byte into a float
        }
        y[r] = sum * scale;
      }
      return y;
    }
  }

  // endregion

  @Test
  void bytesGiveTheSameLogitsUpToRounding() throws Exception {
    var file =
        new ModelFile(
            aiinsideout.common.DataExport.dataRoot().resolve(ModelFile.GPT), "step_08000");
    Gpt.Session plain = new Gpt(file, m -> m).start();
    Gpt.Session bytes = new Gpt(file, Bytes::of).start();
    float[] a = null;
    float[] b = null;
    for (int token : file.encode("ROMEO:")) {
      a = plain.read(token);
      b = bytes.read(token);
    }
    assertArrayEquals(plain.logitsAfter(a), bytes.logitsAfter(b), 1e-2f);
  }

  @Test
  void aSmallMatrixByHand() {
    Bytes m = Bytes.of(new Matrix.Plain(1, 2, new float[] {1.27f, -0.5f}));
    assertArrayEquals(new byte[] {127, -50}, m.w());
    assertEquals(0.01f, m.scale(), 1e-6f);
    assertEquals(0.77f, m.times(new float[] {1, 1})[0], 1e-5f);
  }
}
