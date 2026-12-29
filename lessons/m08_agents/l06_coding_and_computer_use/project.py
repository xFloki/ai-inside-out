"""The small buggy project the coding agent is asked to fix.

The files live here as strings and are written to a temporary folder by
``Workspace``, so that this repository's own test run never collects the
project's failing tests.

``page_count`` uses floor division, so 7 items at 3 per page count as 2 pages
instead of 3. Two of the five tests fail because of it.
"""

from __future__ import annotations

PAGING = '''"""Split a list of results into pages."""


def page_count(n_items, per_page):
    """How many pages it takes to show `n_items`, `per_page` at a time."""
    return n_items // per_page


def page(items, number, per_page):
    """The items on page `number`. Pages are numbered from 1."""
    start = (number - 1) * per_page
    return items[start : start + per_page]


def last_page(items, per_page):
    """The items on the final page."""
    return page(items, page_count(len(items), per_page), per_page)
'''

TEST_PAGING = """from paging import last_page, page, page_count

LETTERS = ["a", "b", "c", "d", "e", "f", "g"]


def test_page_returns_one_slice():
    assert page(LETTERS, 2, 3) == ["d", "e", "f"]


def test_page_past_the_end_is_empty():
    assert page(LETTERS, 4, 3) == []


def test_page_count_when_items_fill_the_pages():
    assert page_count(6, 3) == 2


def test_page_count_rounds_up():
    assert page_count(7, 3) == 3


def test_last_page_holds_the_leftovers():
    assert last_page(LETTERS, 3) == ["g"]
"""

#: File name -> contents, as the agent first finds them.
FILES: dict[str, str] = {"paging.py": PAGING, "test_paging.py": TEST_PAGING}

BUGGY_LINE = "    return n_items // per_page"
#: The fix most people reach for first. It repairs both failing tests and breaks a passing one.
WRONG_FIX = "    return n_items // per_page + 1"
#: Round up: add one page only when there are leftovers.
RIGHT_FIX = "    return (n_items + per_page - 1) // per_page"
