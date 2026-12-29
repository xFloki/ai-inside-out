package aiinsideout.m14_java_ai.l05_local_inference;

import jdk.incubator.vector.FloatVector;
import jdk.incubator.vector.VectorOperators;
import jdk.incubator.vector.VectorSpecies;

/** A matrix that can be multiplied by a vector, in two ways. The numbers lie row after row. */
interface Matrix {
  int rows();

  int columns();

  /** Returns this matrix times {@code x}: one output per row. */
  float[] times(float[] x);

  // region: plain
  record Plain(int rows, int columns, float[] w) implements Matrix {
    @Override
    public float[] times(float[] x) {
      float[] y = new float[rows];
      for (int r = 0; r < rows; r++) {
        float sum = 0;
        for (int c = 0; c < columns; c++) {
          sum += w[r * columns + c] * x[c];
        }
        y[r] = sum;
      }
      return y;
    }
  }

  // endregion

  // region: lanes
  /** The same sums, several columns at a time. The processor decides how many fit: 4, 8 or 16. */
  record Lanes(int rows, int columns, float[] w) implements Matrix {
    private static final VectorSpecies<Float> LANES = FloatVector.SPECIES_PREFERRED;

    @Override
    public float[] times(float[] x) {
      float[] y = new float[rows];
      int whole = LANES.loopBound(columns);
      for (int r = 0; r < rows; r++) {
        int start = r * columns;
        FloatVector sums = FloatVector.zero(LANES);
        for (int c = 0; c < whole; c += LANES.length()) {
          FloatVector weights = FloatVector.fromArray(LANES, w, start + c);
          sums = weights.fma(FloatVector.fromArray(LANES, x, c), sums); // weights * x + sums
        }
        float sum = sums.reduceLanes(VectorOperators.ADD);
        for (int c = whole; c < columns; c++) {
          sum += w[start + c] * x[c];
        }
        y[r] = sum;
      }
      return y;
    }
  }
  // endregion
}
