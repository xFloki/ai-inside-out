"""Six small coding tasks, each with a right answer, a typical wrong one and tests.

``visible`` are the tests in the project, which the agent can run. ``hidden`` are extra
cases that only the evaluation knows. For five tasks the visible tests catch the typical
bug. For ``median`` they do not: a green run there proves less than it seems.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

Case = tuple[tuple[Any, ...], Any]  # (arguments, expected result)


@dataclass(frozen=True)
class Task:
    name: str
    request: str
    right: str  # the body of a correct function
    wrong: str  # the body with a typical bug
    signature: str
    visible: tuple[Case, ...]
    hidden: tuple[Case, ...]
    bug_rate: float  # how often the simulated model makes the typical mistake


TASKS = (
    Task(
        "page_count",
        "Return how many pages are needed for n items.",
        "return (n + per_page - 1) // per_page",
        "return n // per_page + 1",
        "page_count(n, per_page)",
        (((7, 3), 3), ((6, 3), 2)),
        (((0, 3), 0),),
        0.45,
    ),
    Task(
        "initials",
        "Return the initials of a full name.",
        'return "".join(word[0].upper() for word in name.split())',
        "return name[0].upper()",
        "initials(name)",
        ((("ada lovelace",), "AL"),),
        ((("grace brewster hopper",), "GBH"),),
        0.2,
    ),
    Task(
        "clamp",
        "Keep x between low and high.",
        "return max(low, min(x, high))",
        "return min(low, max(x, high))",
        "clamp(x, low, high)",
        (((5, 0, 3), 3), ((-1, 0, 3), 0)),
        (((2, 0, 3), 2),),
        0.25,
    ),
    Task(
        "median",
        "Return the median of a list.",
        "s = sorted(values)\n    m = len(s) // 2\n"
        "    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2",
        "return sorted(values)[len(values) // 2]",
        "median(values)",
        ((([3, 1, 2],), 2),),
        ((([4, 1, 3, 2],), 2.5),),
        0.4,
    ),
    Task(
        "slug",
        "Turn a title into a lowercase slug with dashes.",
        'return "-".join(title.lower().split())',
        'return title.lower().replace(" ", "-")',
        "slug(title)",
        ((("Hello  World",), "hello-world"),),
        (((" AI Inside Out ",), "ai-inside-out"),),
        0.5,
    ),
    Task(
        "leap_year",
        "Say whether a year is a leap year.",
        "return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)",
        "return year % 4 == 0",
        "leap_year(year)",
        (((2024,), True), ((1900,), False)),
        (((2000,), True),),
        0.35,
    ),
)
