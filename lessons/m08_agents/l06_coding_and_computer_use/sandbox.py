"""A workspace for a coding agent: a folder it cannot leave and a test runner with a timeout.

What this is: a temporary directory, a path check that refuses anything outside
it, and a subprocess with a time limit and an almost empty environment.

What this is not: a security boundary. The tests still run as your user, with
your file system and your network within reach of any code they execute. Real
coding agents run inside a container or a virtual machine with the network
restricted, and treat a check like ``resolve`` below as a convenience for the
model, not as the wall.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


class SandboxError(Exception):
    """A path that points outside the workspace."""


@dataclass(frozen=True)
class SuiteResult:
    """One run of the project's tests."""

    exit_code: int  # 0 when every test passed
    output: str  # what the agent reads
    passed: int
    failed: int


class Workspace:
    """A temporary copy of a project. Use it as a context manager so the folder is removed."""

    def __init__(self, files: dict[str, str]) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="aio_workspace_")
        self.root = Path(self._tmp.name).resolve()
        for name, text in files.items():
            target = self.resolve(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")

    def __enter__(self) -> Workspace:
        return self

    def __exit__(self, *exc: object) -> None:
        self._tmp.cleanup()

    # region: resolve
    def resolve(self, path: str) -> Path:
        """Turn a path the model wrote into a real path, or refuse it.

        ``resolve()`` follows ``..`` and symlinks first, so ``../../etc/passwd``,
        ``/etc/passwd`` and a symlink that points out of the folder are all caught
        by the same check.
        """
        target = (self.root / path).resolve()
        if not target.is_relative_to(self.root):
            raise SandboxError(f"{path!r} is outside the workspace. Use a relative path.")
        return target

    # endregion

    def list_files(self) -> list[str]:
        """Relative paths of every file, sorted."""
        return sorted(
            file.relative_to(self.root).as_posix()
            for file in self.root.rglob("*")
            if file.is_file() and "__pycache__" not in file.parts
        )

    def read_files(self) -> dict[str, str]:
        """Path -> contents of every file, for snapshots."""
        return {name: (self.root / name).read_text(encoding="utf-8") for name in self.list_files()}

    # region: run_tests
    def run_tests(self, timeout: float = 30.0) -> SuiteResult:
        """Run the project's tests in a separate process and return what it printed."""
        command = [sys.executable, "-m", "pytest", "-q", "--tb=short", "--color=no"]
        command += ["-p", "no:cacheprovider"]  # leave no .pytest_cache folder behind
        env = {
            "PATH": os.environ.get("PATH", ""),  # nothing else is inherited: no API keys, no HOME
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "COLUMNS": "80",
        }
        if "SYSTEMROOT" in os.environ:  # Windows needs it to start Python at all
            env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        try:
            done = subprocess.run(
                command, cwd=self.root, env=env, capture_output=True, text=True, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            return SuiteResult(-1, f"The tests did not finish within {timeout:g} s.", 0, 0)
        output = normalize(done.stdout + done.stderr, self.root)
        passed, failed = count_results(output)
        return SuiteResult(done.returncode, output, passed, failed)

    # endregion


MAX_OUTPUT_LINES = 60


def normalize(output: str, root: Path) -> str:
    """Make test output the same on every machine and short enough for a context window.

    Removes the run time and the temporary folder's name, and keeps the last
    ``MAX_OUTPUT_LINES`` lines: the summary at the end is the part that matters.
    """
    output = output.replace(str(root), ".")
    output = re.sub(r" in \d+(\.\d+)?s\b", "", output)
    lines = [line.rstrip() for line in output.strip().splitlines()]
    if len(lines) > MAX_OUTPUT_LINES:
        omitted = len(lines) - MAX_OUTPUT_LINES
        lines = [f"... ({omitted} earlier lines omitted)", *lines[-MAX_OUTPUT_LINES:]]
    return "\n".join(lines)


def count_results(output: str) -> tuple[int, int]:
    """(passed, failed) read from pytest's last line, such as ``2 failed, 3 passed``."""
    summary = output.splitlines()[-1] if output else ""
    passed = re.search(r"(\d+) passed", summary)
    failed = re.search(r"(\d+) failed", summary)
    return (int(passed.group(1)) if passed else 0, int(failed.group(1)) if failed else 0)


def failed_tests(output: str) -> list[str]:
    """Names of the failing tests, read from pytest's ``FAILED file::name`` lines."""
    return re.findall(r"^FAILED \S+::(\w+)", output, flags=re.MULTILINE)
