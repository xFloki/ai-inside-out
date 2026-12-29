import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * The array expressions of idioms.py, written as plain Java loops.
 *
 * <p>Run it from the repository root, with Java 17 or newer:
 *
 * <pre>java lessons/m00_start_here/l03_python_for_java/Idioms.java</pre>
 *
 * It prints one line per expression. A test compares every line with what NumPy returns.
 * The page shows the regions, so their lines stay under 46 characters.
 */
public class Idioms {

  // --- One array ------------------------------------------------------------

  static int[] row(int[][] x) {
    // region: row
    int[] out = x[1];
    // endregion
    return out;
  }

  static int[] column(int[][] x) {
    // region: column
    int[] out = new int[x.length];
    for (int i = 0; i < x.length; i++) {
      out[i] = x[i][1];
    }
    // endregion
    return out;
  }

  static int[][] last_two(int[][] x) {
    // region: last_two
    int n = x[0].length;
    int[][] out = new int[x.length][2];
    for (int i = 0; i < x.length; i++) {
      for (int j = n - 2; j < n; j++) {
        out[i][j - (n - 2)] = x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[][] corner(int[][] x) {
    // region: corner
    int[][] out = new int[x.length - 1][2];
    for (int i = 1; i < x.length; i++) {
      for (int j = 0; j < 2; j++) {
        out[i - 1][j] = x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[] condition(int[][] x) {
    // region: condition
    int[] out = Arrays.stream(x)
        .flatMapToInt(Arrays::stream)
        .filter(v -> v > 5)
        .toArray();
    // endregion
    return out;
  }

  static int[] sum_axis0(int[][] x) {
    // region: sum_axis0
    int[] out = new int[x[0].length];
    for (int i = 0; i < x.length; i++) {
      for (int j = 0; j < x[0].length; j++) {
        out[j] += x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[] sum_axis1(int[][] x) {
    // region: sum_axis1
    int[] out = new int[x.length];
    for (int i = 0; i < x.length; i++) {
      for (int j = 0; j < x[0].length; j++) {
        out[i] += x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[][] sum_keepdims(int[][] x) {
    // region: sum_keepdims
    int[][] out = new int[x.length][1];
    for (int i = 0; i < x.length; i++) {
      for (int j = 0; j < x[0].length; j++) {
        out[i][0] += x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[][] cumsum(int[][] x) {
    // region: cumsum
    int[][] out = new int[x.length][x[0].length];
    for (int i = 0; i < x.length; i++) {
      int total = 0;
      for (int j = 0; j < x[0].length; j++) {
        total += x[i][j];
        out[i][j] = total;
      }
    }
    // endregion
    return out;
  }

  static int[][] transpose(int[][] x) {
    // region: transpose
    int[][] out = new int[x[0].length][x.length];
    for (int i = 0; i < x.length; i++) {
      for (int j = 0; j < x[0].length; j++) {
        out[j][i] = x[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[][] reshape(int[][] x) {
    // region: reshape
    int[][] out = new int[4][3];
    for (int k = 0; k < 12; k++) {
      out[k / 3][k % 3] = x[k / 4][k % 4];
    }
    // endregion
    return out;
  }

  // --- Two arrays -----------------------------------------------------------

  static int[][] add_row(int[][] x, int[] b) {
    // region: add_row
    int[][] out = new int[3][4];
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 4; j++) {
        out[i][j] = x[i][j] + b[j];
      }
    }
    // endregion
    return out;
  }

  static int[][] add_mismatch(int[][] x, int[] c) {
    // region: add_mismatch
    int[][] out = new int[3][4];
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 4; j++) {
        // c has 3 entries: j = 3 throws
        out[i][j] = x[i][j] + c[j];
      }
    }
    // endregion
    return out;
  }

  static int[][] add_column(int[][] x, int[] c) {
    // region: add_column
    int[][] out = new int[3][4];
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 4; j++) {
        out[i][j] = x[i][j] + c[i];
      }
    }
    // endregion
    return out;
  }

  static int[][] add_table(int[] c, int[] b) {
    // region: add_table
    int[][] out = new int[3][4];
    for (int i = 0; i < 3; i++) {
      for (int j = 0; j < 4; j++) {
        out[i][j] = c[i] + b[j];
      }
    }
    // endregion
    return out;
  }

  static int[][] times(int[][] m, int[][] k) {
    // region: times
    int[][] out = new int[2][2];
    for (int i = 0; i < 2; i++) {
      for (int j = 0; j < 2; j++) {
        out[i][j] = m[i][j] * k[i][j];
      }
    }
    // endregion
    return out;
  }

  static int[][] matmul(int[][] m, int[][] k) {
    // region: matmul
    int[][] out = new int[2][2];
    for (int i = 0; i < 2; i++) {
      for (int j = 0; j < 2; j++) {
        for (int s = 0; s < 2; s++) {
          out[i][j] += m[i][s] * k[s][j];
        }
      }
    }
    // endregion
    return out;
  }

  // --- Everyday Python ------------------------------------------------------

  static Object[] everyday() {
    // region: everyday
    var words = List.of("red", "apple", "fig");

    var lengths = words.stream()
        .map(w -> w.length()).toList();

    var small = words.stream()
        .filter(w -> w.length() < 4).toList();

    var sizes = words.stream().collect(
        Collectors.toMap(w -> w, w -> w.length()));

    var longest = Collections.max(words,
        Comparator.comparingInt(w -> w.length()));
    // endregion
    return new Object[] {lengths, small, sizes, longest};
  }

  static void show(String name, Object value) {
    String text = Arrays.deepToString(new Object[] {value});
    System.out.println(name + " = " + text.substring(1, text.length() - 1));
  }

  public static void main(String[] args) {
    int[][] x = {{0, 1, 2, 3}, {4, 5, 6, 7}, {8, 9, 10, 11}};
    int[] b = {10, 20, 30, 40};
    int[] c = {100, 200, 300};
    int[][] m = {{1, 2}, {3, 4}};
    int[][] k = {{10, 20}, {30, 40}};

    show("row", row(x));
    show("column", column(x));
    show("last_two", last_two(x));
    show("corner", corner(x));
    show("condition", condition(x));
    show("sum_axis0", sum_axis0(x));
    show("sum_axis1", sum_axis1(x));
    show("sum_keepdims", sum_keepdims(x));
    show("cumsum", cumsum(x));
    show("transpose", transpose(x));
    show("reshape", reshape(x));
    show("add_row", add_row(x, b));
    try {
      show("add_mismatch", add_mismatch(x, c));
    } catch (ArrayIndexOutOfBoundsException e) {
      show("add_mismatch", "ArrayIndexOutOfBoundsException");
    }
    show("add_column", add_column(x, c));
    show("add_table", add_table(c, b));
    show("times", times(m, k));
    show("matmul", matmul(m, k));

    Object[] e = everyday();
    show("lengths", e[0]);
    show("small", e[1]);
    show("sizes", new java.util.TreeMap<>((Map<?, ?>) e[2]));
    show("longest", e[3]);
  }
}
