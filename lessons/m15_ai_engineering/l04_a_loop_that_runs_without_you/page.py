"""A web page as a tree, and the small part of CSS selectors that the loop may use.

A rule is a selector, such as ``.product .price``. It can end in ``@name`` to read an attribute
in place of the text: ``meta.price@content``. The model writes rules and nothing else, so the
worst it can do is point at the wrong place on a page.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

VOID = {"br", "hr", "img", "input", "link", "meta"}


@dataclass(eq=False)
class Node:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    parent: Node | None = None
    children: list[Node | str] = field(default_factory=list)

    @property
    def text(self) -> str:
        """All the text inside, with single spaces."""
        parts = [child if isinstance(child, str) else child.text for child in self.children]
        return " ".join(" ".join(parts).split())

    def walk(self):
        """Every element inside, in the order of the page."""
        for child in self.children:
            if isinstance(child, Node):
                yield child
                yield from child.walk()


class _Builder(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.root = self.here = Node("page")

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {name: value or "" for name, value in attrs}, self.here)
        self.here.children.append(node)
        if tag not in VOID:
            self.here = node

    def handle_endtag(self, tag):
        node = self.here
        while node.parent and node.tag != tag:
            node = node.parent
        if node.parent:
            self.here = node.parent

    def handle_data(self, data):
        self.here.children.append(data)


def parse(html: str) -> Node:
    builder = _Builder()
    builder.feed(html)
    return builder.root


class BadRule(ValueError):
    """The rule uses something this small engine does not know."""


SIMPLE = re.compile(
    r"""(?P<tag>^[a-zA-Z][\w-]*|^\*)
      | \.(?P<cls>[\w-]+)
      | \#(?P<id>[\w-]+)
      | \[(?P<attr>[\w-]+)(?:(?P<op>[*^$]?=)["']?(?P<value>[^"'\]]*)["']?)?\]
      | :(?P<first>first|last)-(?P<kind1>child|of-type)
      | :nth-(?P<kind2>child|of-type)\((?P<n>\d+)\)""",
    re.X,
)
COMPARE = {
    "=": str.__eq__,
    "*=": str.__contains__,
    "^=": str.startswith,
    "$=": str.endswith,
}


def _matches(node: Node, step: str) -> bool:
    """Does one element fit one step of a selector, such as ``span.price``?"""
    end = 0
    fits = True
    while end < len(step):
        m = SIMPLE.match(step[end:]) if end == 0 else SIMPLE.match(" " + step[end:], 1)
        if not m:
            raise BadRule(f"cannot read the selector at '{step[end:]}'")
        end += m.end() - m.start()
        if m["tag"]:
            fits &= m["tag"] in ("*", node.tag)
        elif m["cls"]:
            fits &= m["cls"] in node.attrs.get("class", "").split()
        elif m["id"]:
            fits &= node.attrs.get("id") == m["id"]
        elif m["attr"]:
            value = node.attrs.get(m["attr"])
            fits &= value is not None and (not m["op"] or COMPARE[m["op"]](value, m["value"]))
        else:
            same = [c for c in node.parent.children if isinstance(c, Node)]
            if (m["kind1"] or m["kind2"]) == "of-type":
                same = [c for c in same if c.tag == node.tag]
            place = same.index(node) + 1
            fits &= place == (int(m["n"]) if m["n"] else 1 if m["first"] == "first" else len(same))
    return fits


def select(page: Node, selector: str) -> Node | None:
    """The first element that fits, as ``querySelector`` does in a browser."""
    steps = re.sub(r"\s*>\s*", " > ", selector.strip()).split()
    if not steps or steps[0] == ">" or steps[-1] == ">":
        raise BadRule("the selector is empty or starts or ends with '>'")
    found = None
    for node in page.walk():  # every node is checked, so a bad rule always raises
        if found is None and _fits(node, steps):
            found = node
    return found


def _fits(node: Node, steps: list[str]) -> bool:
    if not _matches(node, steps[-1]):
        return False
    if len(steps) == 1:
        return True
    parent = node.parent
    if steps[-2] == ">":
        return parent is not None and parent.parent is not None and _fits(parent, steps[:-2])
    while parent is not None and parent.parent is not None:
        if _fits(parent, steps[:-1]):
            return True
        parent = parent.parent
    return False


def read(page: Node, rule: str) -> str | None:
    """The text a rule points at, or None if it points at nothing."""
    selector, _, attribute = rule.partition("@")
    node = select(page, selector)
    if node is None:
        return None
    text = node.attrs.get(attribute, "") if attribute else node.text
    return text.strip() or None


def money(text: str | None) -> float | None:
    """The first number in a text: '24,99 €' is 24.99."""
    m = re.search(r"\d+(?:[.,]\d{1,2})?(?!\d)", text or "")
    return float(m[0].replace(",", ".")) if m else None
