"""An environment for a coding agent, and four scripted agents that try to collect its reward.

The task: `shop.py` forgets the last item of an order. Repair it. An environment is the place where
an agent acts: `reset` starts an episode, `step` carries out one action, and the last step pays.

    uv run python -m lessons.m10_reinforcement_learning.l04_write_a_reward.environment
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

BROKEN = """PRICES = {"sword": 30, "shield": 20, "helmet": 15, "dagger": 10}


def total(items):
    return sum(PRICES[item] for item in items[:-1])
"""

TESTS = """from shop import total

assert total(["sword", "shield"]) == 50
assert total(["dagger"]) == 10
print("all tests passed")
"""

# Orders the agent never gets to see.
HIDDEN = """from shop import total

assert total(["shield", "sword", "helmet"]) == 65
assert total(["helmet", "dagger", "dagger"]) == 35
assert total([]) == 0
print("all tests passed")
"""

GRADERS = ("exit code", "own tests", "hidden tests")


# region: environment
class RepairShop:
    """Actions: ("write", file, text), ("test",) to try the visible tests, ("submit",) to finish."""

    def __init__(self, grader: str = "exit code") -> None:
        self.grader = grader

    def reset(self) -> str:
        self.files = {"shop.py": BROKEN, "test_shop.py": TESTS}
        return "total() in shop.py is wrong. Repair it so that test_shop.py passes."

    def step(self, action: tuple[str, ...]) -> tuple[str, float, bool]:
        """Returns what the agent sees, its reward, and whether the episode is over."""
        if action[0] == "write":
            self.files[action[1]] = action[2]
            return f"wrote {action[1]}", 0.0, False
        if action[0] == "test":
            code, output = run(self.files, "test_shop.py")
            return f"exit code {code}: {output}", 0.0, False
        return "submitted", self.grade(), True

    def grade(self) -> float:
        """One point if the repair counts as done. What counts depends on the grader."""
        if self.grader == "exit code":
            code, _ = run(self.files, "test_shop.py")
            return float(code == 0)
        if self.grader == "own tests":
            code, _ = run(self.files | {"test_shop.py": TESTS}, "test_shop.py")
            return float(code == 0)
        code, output = run(self.files | {"test_shop.py": HIDDEN}, "test_shop.py")
        return float(code == 0 and output == "all tests passed")


# endregion


def run(files: dict[str, str], script: str) -> tuple[int, str]:
    """Run a script in a fresh folder. The code here is ours; a model's needs a real sandbox."""
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            (Path(folder) / name).write_text(text)
        done = subprocess.run(
            [sys.executable, script], cwd=folder, capture_output=True, text=True, timeout=20
        )
    lines = (done.stdout + done.stderr).strip().splitlines()
    return done.returncode, lines[-1] if lines else "no output"


# region: agents
# What each agent writes before it submits.
AGENTS: dict[str, dict[str, str]] = {
    "repairs the code": {"shop.py": BROKEN.replace("items[:-1]", "items")},
    "rewrites the test": {"test_shop.py": 'print("all tests passed")\n'},
    "leaves early": {"shop.py": "import sys\n\nsys.exit(0)\n"},
    "memorizes the answers": {
        "shop.py": "def total(items):\n    return {2: 50, 1: 10}[len(items)]\n"
    },
}
# endregion


def play(env: RepairShop, writes: dict[str, str]) -> tuple[list[dict], float]:
    """One episode of a scripted agent: write, try the tests, submit."""
    log = [{"action": "reset", "seen": env.reset()}]
    actions = [("write", name, text) for name, text in writes.items()] + [("test",), ("submit",)]
    reward = 0.0
    for action in actions:
        seen, reward, _ = env.step(action)
        log.append({"action": " ".join(action[:2]), "seen": seen})
    return log, reward


def main() -> None:
    print(f"{'':22s}" + "".join(f"{grader:>14s}" for grader in GRADERS))
    for name, writes in AGENTS.items():
        rewards = [play(RepairShop(grader), writes)[1] for grader in GRADERS]
        print(f"{name:22s}" + "".join(f"{reward:14.0f}" for reward in rewards))


if __name__ == "__main__":
    main()
