"""From words with positions back to text a reader, or a retriever, can use.

Five repairs, each of which undoes one thing the printer did:

    plain_letters    one glyph that stands for two letters, such as the "fi" in "first"
    drop_furniture   the header and footer that every page repeats
    by_column        two columns side by side: read all of the left one first
    join_lines       words cut by a hyphen at the end of a line, and lines back into paragraphs
    headings         larger letters become Markdown headings

and ``read_table`` for the page where the empty bands between words are cell borders, not columns.

    uv run python -m lessons.m07_rag.l02_text_from_files.repair
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, replace
from itertools import pairwise

from lessons.m07_rag.l02_text_from_files.pdf import Word, read_pdf


@dataclass(frozen=True)
class Line:
    text: str
    y: float
    size: float


# region: lines
def to_lines(words: Sequence[Word]) -> list[Line]:
    """Words on the same baseline make a line. Lines run from the top of the page to the bottom."""
    rows: dict[float, list[Word]] = {}
    for word in words:
        rows.setdefault(round(word.y, 1), []).append(word)
    lines = []
    for y in sorted(rows):
        row = sorted(rows[y], key=lambda word: word.x)
        text = row[0].text
        for left, right in pairwise(row):
            touching = right.x - left.right < 0.1 * left.size  # "sun" and its hyphen
            text += right.text if touching else " " + right.text
        lines.append(Line(text, y, max(word.size for word in row)))
    return lines


# endregion


# region: plain_letters
def plain_letters(pages: Sequence[Sequence[Word]]) -> list[list[Word]]:
    """Fonts draw "fi" as one joined glyph, which comes back as the single character U+FB01.
    A search for "first" does not match it. Unicode's NFKC form splits it in two again."""
    return [[replace(w, text=unicodedata.normalize("NFKC", w.text)) for w in p] for p in pages]


# endregion


# region: drop_furniture
def drop_furniture(pages: Sequence[Sequence[Word]]) -> list[list[Word]]:
    """Remove text that sits at the same height on most pages, ignoring digits ("Page 4")."""

    def keys(words: Sequence[Word]) -> dict[float, tuple]:
        return {line.y: (line.y, re.sub(r"\d+", "#", line.text)) for line in to_lines(words)}

    seen = Counter(key for words in pages for key in keys(words).values())
    repeated = {key for key, count in seen.items() if count > len(pages) / 2}
    return [
        [word for word in words if keys_of[round(word.y, 1)] not in repeated]
        for words, keys_of in ((words, keys(words)) for words in pages)
    ]


# endregion


def body_size(words: Sequence[Word]) -> float:
    """The most common font size: the size of running text."""
    return Counter(word.size for word in words).most_common(1)[0][0]


# region: by_column
def gaps(words: Sequence[Word], min_width: float = 8.0) -> list[float]:
    """The middle of every vertical band that the running text leaves empty."""
    body = body_size(words)
    text = [word for word in words if word.size == body]
    spans = sorted((word.x, word.right) for word in text)
    found, reach = [], spans[0][1]
    for left, right in spans:
        if left - reach >= min_width:
            found.append((reach + left) / 2)
        reach = max(reach, right)
    return found


def by_column(words: Sequence[Word]) -> list[Line]:
    """The page title first, then every column from top to bottom."""
    title = max(word.size for word in words)
    edges = [0.0, *gaps(words), float("inf")]
    lines = to_lines([word for word in words if word.size == title])
    for left, right in pairwise(edges):
        column = [word for word in words if left <= word.x < right]
        lines += to_lines([word for word in column if word.size != title])
    return lines


# endregion


# region: join_lines
def join_hyphen(left: str, right: str, compounds: set[str]) -> str:
    """Join two lines. A hyphen at the end was put there by the printer, unless the document
    also writes the compound with its hyphen somewhere in the middle of a line."""
    if not left.endswith("-"):
        return f"{left} {right}"
    compound = left.split()[-1] + right.split()[0].strip(".,:;")
    return left + right if compound in compounds or not right[0].islower() else left[:-1] + right


def join_lines(lines: Sequence[Line], compounds: set[str]) -> list[Line]:
    """Merge the lines of a paragraph. A larger step down, or another size, starts a new one."""
    blocks: list[Line] = []
    previous: Line | None = None
    for line in lines:
        same = previous is not None and line.size == previous.size
        step = line.y - previous.y if previous else 0.0
        column_break = step < 0 and previous.text[-1] not in ".!?"  # the sentence goes on
        if same and (0 < step < 1.45 * line.size or column_break):
            text = join_hyphen(blocks[-1].text, line.text, compounds)
            blocks[-1] = Line(text, blocks[-1].y, line.size)
        else:
            blocks.append(line)
        previous = line
    return blocks


# endregion


def find_compounds(pages: Sequence[Sequence[Word]]) -> set[str]:
    """Every word written with a hyphen inside a line, such as "kilowatt-hours"."""
    text = " ".join(line.text for words in pages for line in by_column(words))
    return set(re.findall(r"\w+-\w[\w-]*", text))


# region: headings
def headings(blocks: Sequence[Line]) -> list[str]:
    """Mark blocks in a larger font as Markdown headings: the largest is #, the next ##."""
    body = Counter(b.size for b in blocks for _ in b.text.split()).most_common(1)[0][0]
    larger = sorted({b.size for b in blocks if b.size > body}, reverse=True)
    return [
        f"{'#' * (larger.index(b.size) + 1)} {b.text}" if b.size > body else b.text for b in blocks
    ]


# endregion


# region: read_table
def read_table(words: Sequence[Word]) -> list[str]:
    """The same empty bands, read as cell borders. A new row starts where column 1 has text."""
    title = max(word.size for word in words)
    cells = [word for word in words if word.size != title]
    edges = [0.0, *gaps(cells), float("inf")]
    columns = [to_lines([w for w in cells if a <= w.x < b]) for a, b in pairwise(edges)]
    starts = [line.y for line in columns[0]] + [float("inf")]
    rows = [
        [" ".join(line.text for line in column if a <= line.y < b) for column in columns]
        for a, b in pairwise(starts)
    ]
    lines = [f"| {' | '.join(row)} |" for row in rows]
    rule = "|" + " --- |" * len(columns)
    heading = to_lines([word for word in words if word.size == title])[0].text
    return [f"# {heading}", "\n".join([lines[0], rule, *lines[1:]])]


# endregion


def repair(pages: Sequence[Sequence[Word]]) -> list[str]:
    """All five repairs, for pages of running text. Returns Markdown, one string per page.

    A page without words, such as a scan, gives an empty string.
    """
    pages = drop_furniture(plain_letters(pages))
    compounds = find_compounds([page for page in pages if page])
    return [
        "\n\n".join(headings(join_lines(by_column(page), compounds))) if page else ""
        for page in pages
    ]


def main() -> None:
    pages = read_pdf()
    print("Page 4 read from top to bottom, straight across both columns:\n")
    print("\n".join(line.text for line in to_lines(pages[3])[:12]))
    print("\nThe same page after the five repairs:\n")
    print(repair(pages)[3][:420])
    print("\nThe fault code card, read across and then read as a table:\n")
    card = drop_furniture(pages)[24]
    print("\n".join(line.text for line in to_lines(card)[1:6]))
    print("\n" + "\n\n".join(read_table(card)))


if __name__ == "__main__":
    main()
