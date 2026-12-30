"""Four changes to the app, each sent through every gate for real.

    MODEL_URL=http://localhost:8081 \
        uv run python -m lessons.m15_ai_engineering.l06_from_laptop_to_production.changes

Needs Docker and a model server. For each change, it copies the lesson to a new folder, makes
the edit there and runs the same commands as the pipeline until one fails. What they printed
is saved in ``recorded/gates.json``, which is what the page shows.

With a name at the end, it runs the gates on the app as it is and saves them under that name.
This is how "smaller model" was recorded, with the other model at MODEL_URL.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from lessons.common.export import repo_root

LESSON = "lessons/m15_ai_engineering/l06_from_laptop_to_production"
RECORDED = Path(__file__).parent / "recorded"
NEEDED = 28  # what the version in use gets
PORT = 8000


# region: edits
def replace(name: str, old: str, new: str) -> Callable[[Path], None]:
    """An edit: one exact text for another, in one file."""

    def edit(folder: Path) -> None:
        text = (folder / name).read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise ValueError(f"{name}: the text to replace must be there exactly once")
        (folder / name).write_text(text.replace(old, new), encoding="utf-8")

    return edit


def without_examples(folder: Path) -> str:
    """The prompt without the two solved messages at its end."""
    text = (folder / "prompt.txt").read_text(encoding="utf-8")
    return text[: text.index("\nMessage: ")]


def shorter_prompt(folder: Path) -> None:
    text = without_examples(folder)
    (folder / "prompt.txt").write_text(text, encoding="utf-8")


def shorter_prompt_in_a_new_file(folder: Path) -> None:
    """The same edit in a file of its own. The Dockerfile does not know about it."""
    (folder / "prompt_v2.txt").write_text(without_examples(folder), encoding="utf-8")
    replace("app.py", '"prompt.txt"', '"prompt_v2.txt"')(folder)


CHANGES: dict[str, Callable[[Path], None]] = {
    "simpler check": replace("app.py", "if order is not None and str(order)", "if str(order)"),
    "new prompt file": shorter_prompt_in_a_new_file,
    "explain first": replace(
        "prompt.txt",
        "Answer with one line",
        "First explain your choice in one short sentence. Then answer with one line",
    ),
    "shorter prompt": shorter_prompt,
}
# endregion


def run(command: list[str], folder: Path, **env: str) -> tuple[int, str]:
    done = subprocess.run(
        command,
        cwd=folder,
        env={**os.environ, **env},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    return done.returncode, done.stdout


def tests(copy: Path) -> tuple[bool, str]:
    code, out = run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"{LESSON}/test_app.py"],
        copy,
        PYTHONPATH=str(copy),
    )
    return code == 0, out


def container(copy: Path) -> tuple[bool, str]:
    """Build the image, start it, and ask whether it is up."""
    from lessons.m15_ai_engineering.l06_from_laptop_to_production.gate import wait_until_up

    run(["docker", "rm", "-f", "desk"], copy)
    code, out = run(["docker", "build", "-q", "-t", "desk", LESSON], copy)
    if code:
        return False, out
    model = ["-e", "MODEL_URL", "-e", "MODEL_KEY"]  # a name without a value: copy it from here
    run(["docker", "run", "-d", "--name", "desk", "--network", "host", *model, "desk"], copy)
    if wait_until_up(f"http://localhost:{PORT}", 5):
        return True, "the container is up"
    return False, run(["docker", "logs", "desk"], copy)[1]


def answers(copy: Path) -> tuple[bool, str]:
    module = LESSON.replace("/", ".") + ".gate"
    command = [sys.executable, "-m", module, f"http://localhost:{PORT}", str(NEEDED)]
    code, out = run(command, copy, PYTHONPATH=str(copy))
    return code == 0, out


GATES = {"tests": tests, "container": container, "answers": answers}


def copy_of_the_repo(folder: Path) -> None:
    """Only what the gates need: this lesson, the shared helpers and the test setup."""
    for name in (LESSON, "lessons/common", "lessons/__init__.py", "conftest.py", "pyproject.toml"):
        source, target = repo_root() / name, folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["cp", "-r", str(source), str(target)], check=True)
    parent = Path(LESSON).parent / "__init__.py"
    (folder / parent).write_text((repo_root() / parent).read_text(encoding="utf-8"))


def through_the_gates(edit: Callable[[Path], None]) -> dict:
    """Run the gates in order on an edited copy, up to the first one that fails."""
    results = {}
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        copy_of_the_repo(copy)
        edit(copy / LESSON)
        for gate, check in GATES.items():
            start = time.perf_counter()
            passed, output = check(copy)
            results[gate] = {
                "passed": passed,
                "seconds": round(time.perf_counter() - start, 1),
                "output": output.replace(str(copy), ""),
            }
            print(f"  {gate}: {output.strip().splitlines()[-1]}", flush=True)
            if not passed:
                break
    return results


def main(only: str | None = None) -> None:
    path = RECORDED / "gates.json"
    results = json.loads(path.read_text(encoding="utf-8")) if only else {}
    runs = {only: None} if only else {"no change": None, **CHANGES}
    for name, edit in runs.items():
        print(name)
        results[name] = through_the_gates(edit or (lambda folder: None))
    subprocess.run(["docker", "rm", "-f", "desk"], check=False, capture_output=True)
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:])
