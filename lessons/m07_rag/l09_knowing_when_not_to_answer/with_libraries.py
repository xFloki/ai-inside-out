"""The same curve with scikit-learn: the error rate is one minus the precision.

uv run python -m lessons.m07_rag.l09_knowing_when_not_to_answer.with_libraries
"""

from __future__ import annotations

import numpy as np


# region: library
def errors_and_coverage(
    score: np.ndarray,
    is_right: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Error rate and coverage at every threshold, loose to strict."""
    from sklearn.metrics import precision_recall_curve

    answered = np.isfinite(score)
    precision, _, thresholds = precision_recall_curve(
        is_right[answered],
        score[answered],
    )
    shown = [(score >= t).mean() for t in thresholds]
    return 1 - precision[:-1], np.array(shown)


# endregion


def main() -> None:
    from lessons.m07_rag.l09_knowing_when_not_to_answer.evaluate import arrays, load_items

    errors, coverage = errors_and_coverage(*arrays(load_items(), "check"))
    for i in range(0, len(errors), 15):
        print(f"coverage {coverage[i]:.0%}, error rate {errors[i]:.1%}")


if __name__ == "__main__":
    main()
