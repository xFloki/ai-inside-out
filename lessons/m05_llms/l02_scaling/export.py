"""Export the data that the "Scaling up" page shows.

    uv run python -m lessons.m05_llms.l02_scaling.export

Writes to web/public/data/m05_llms/l02_scaling/. Both files are built from runs cached by the
experiments, which run first when the cache is empty (about 20 and 7 minutes on 4 CPU cores):

* ``scaling.json``: seven model sizes trained at four compute budgets (``scaling.py``);
* ``contamination.json``: one exam, four training runs with and without leaked passages
  (``contamination.py``).

Running it twice gives identical files.
"""

from __future__ import annotations

from lessons.common.export import write_json
from lessons.m05_llms.l02_scaling import contamination, scaling

LESSON = "m05_llms/l02_scaling"
SEED = 0


def build_scaling(result: dict) -> dict:
    """The runs and the fitted laws, without the wall-clock seconds, which vary between machines."""
    runs = [{k: v for k, v in run.items() if k != "seconds"} for run in result["runs"]]
    return {"runs": runs, "summary": result["summary"], "hardware": result["hardware"]}


def main() -> None:
    path = write_json(LESSON, "scaling", build_scaling(scaling.load_or_run()), seed=SEED, digits=4)
    print(f"wrote {path}")
    path = write_json(LESSON, "contamination", contamination.load_or_run(), seed=SEED, digits=4)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
