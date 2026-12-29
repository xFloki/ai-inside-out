"""Chunking: four ways to cut a document into pieces a retriever can find.

A retriever returns chunks, not documents, so where you cut decides what can be found.
Every chunker here takes a text and returns a list of ``Chunk``. A chunk remembers where it
came from: ``text[chunk.start:chunk.end] == chunk.text``, always. That is what lets the
lesson check, for any chunking, whether the sentence that answers a question survived.

    fixed_size    windows of N words, optionally overlapping. Ignores the text.
    by_sentence   whole sentences packed together until N words would be exceeded.
    recursive     split on headings; if a piece is still too big, on paragraphs; then on
                  sentences; then on words. What most library "recursive splitters" do.
    by_structure  one group of chunks per Markdown section, and every chunk carries the
                  path of headings above it ("Power system > Fault codes") as context.

Sizes are in words. Models count tokens instead: in this corpus one word is about 1.2
tokens of the embedding model (measured in ``with_libraries.py``), so 60 words is about 73 tokens.

Run the demo from the repository root:

    uv run python -m lessons.m07_rag.l02_chunking.chunkers
"""

from __future__ import annotations

import re
from dataclasses import dataclass

Span = tuple[int, int]  # (start, end) character offsets into the document

# What separates two units. Each pattern matches the gap, not the unit.
WORDS = r"\s+"
SENTENCES = r"(?<=[.!?])\s+|\n\s*\n"  # after end punctuation, or at a blank line
PARAGRAPHS = r"\n\s*\n"
HEADINGS = r"\n+(?=#{1,6} )"  # just before a Markdown heading


# region: chunk
@dataclass(frozen=True)
class Chunk:
    start: int  # character offset of the first character in the document
    end: int  # one past the last character
    text: str  # always document[start:end]
    context: str = ""  # heading path, set only by by_structure

    @property
    def embed_text(self) -> str:
        """What the embedding model reads: the context line, if any, then the text."""
        return f"{self.context}\n{self.text}" if self.context else self.text


# endregion


def make_chunk(text: str, start: int, end: int, context: str = "") -> Chunk:
    return Chunk(start, end, text[start:end], context)


def n_words(text: str) -> int:
    return len(text.split())


def spans(text: str, gap: str, start: int = 0, end: int | None = None) -> list[Span]:
    """Cut ``text[start:end]`` at every match of the regex ``gap``.

    Returns the offsets of the pieces between the gaps, trimmed of surrounding whitespace.
    """
    end = len(text) if end is None else end
    cuts = [start]
    for match in re.compile(gap).finditer(text, start, end):
        cuts += [match.start(), match.end()]
    cuts.append(end)
    pieces = []
    for a, b in zip(cuts[0::2], cuts[1::2]):
        piece = text[a:b]
        a += len(piece) - len(piece.lstrip())
        b -= len(piece) - len(piece.rstrip())
        if a < b:
            pieces.append((a, b))
    return pieces


# region: fixed_size
def fixed_size(text: str, size: int = 60, overlap: int = 0) -> list[Chunk]:
    """Windows of ``size`` words. Each window starts ``size - overlap`` words after the last."""
    if not 0 <= overlap < size:
        raise ValueError("overlap must be at least 0 and smaller than size")
    words = spans(text, WORDS)
    chunks = []
    for first in range(0, len(words), size - overlap):
        window = words[first : first + size]
        chunks.append(make_chunk(text, window[0][0], window[-1][1]))
        if first + size >= len(words):  # this window reached the end of the text
            break
    return chunks


# endregion


# region: pack
def pack(
    text: str, units: list[Span], size: int, overlap: int = 0, context: str = ""
) -> list[Chunk]:
    """Glue consecutive units (sentences, paragraphs …) into chunks of at most ``size`` words.

    A new chunk starts by repeating the last units of the previous chunk, as many whole
    units as fit in ``overlap`` words. No unit may be longer than ``size`` words.
    """
    chunks: list[Chunk] = []
    current: list[Span] = []  # the units of the chunk being built
    for unit in units:
        if current and n_words(text[current[0][0] : unit[1]]) > size:
            chunks.append(make_chunk(text, current[0][0], current[-1][1], context))
            tail: list[Span] = []  # the units to repeat
            for previous in reversed(current):
                repeated = n_words(text[previous[0] : current[-1][1]])
                if repeated > overlap or n_words(text[previous[0] : unit[1]]) > size:
                    break
                tail.insert(0, previous)
            current = tail
        current.append(unit)
    if current:
        chunks.append(make_chunk(text, current[0][0], current[-1][1], context))
    return chunks


# endregion


def split_long(text: str, units: list[Span], size: int) -> list[Span]:
    """Break any unit longer than ``size`` words into runs of at most ``size`` words."""
    out: list[Span] = []
    for start, end in units:
        if n_words(text[start:end]) <= size:
            out.append((start, end))
            continue
        words = spans(text, WORDS, start, end)
        for first in range(0, len(words), size):
            run = words[first : first + size]
            out.append((run[0][0], run[-1][1]))
    return out


# region: by_sentence
def by_sentence(text: str, size: int = 60, overlap: int = 0) -> list[Chunk]:
    """Pack whole sentences. A chunk ends where a sentence ends, never in the middle of one."""
    sentences = split_long(text, spans(text, SENTENCES), size)
    return pack(text, sentences, size, overlap)


# endregion


# region: recursive
SEPARATORS = (HEADINGS, PARAGRAPHS, SENTENCES, WORDS)  # from coarse to fine


def recursive(
    text: str, size: int = 60, overlap: int = 0, separators: tuple[str, ...] = SEPARATORS
) -> list[Chunk]:
    """Split on the coarsest separator; split only the pieces that are still too big on the next."""

    def split(start: int, end: int, level: int) -> list[Chunk]:
        chunks: list[Chunk] = []
        small: list[Span] = []  # neighbouring pieces that fit, waiting to be packed together
        for piece in spans(text, separators[level], start, end):
            if n_words(text[piece[0] : piece[1]]) <= size:
                small.append(piece)
            else:  # too big for this level: go one level finer, inside this piece only
                chunks += pack(text, small, size, overlap)
                chunks += split(piece[0], piece[1], level + 1)
                small = []
        return chunks + pack(text, small, size, overlap)

    return split(0, len(text), 0)


# endregion


# region: by_structure
def by_structure(text: str, size: int = 60, overlap: int = 0) -> list[Chunk]:
    """Chunk each Markdown section on its own, and give every chunk its heading path."""
    chunks: list[Chunk] = []
    path: list[str] = []  # the headings above the current section, outermost first
    for start, end in spans(text, HEADINGS):
        body_start = start
        if text.startswith("#", start):
            heading = text[start:end].split("\n", 1)[0]  # for example "## Fault codes"
            level = len(heading) - len(heading.lstrip("#"))
            path = [*path[: level - 1], heading.lstrip("#").strip()]
            body_start = start + len(heading)
        sentences = split_long(text, spans(text, SENTENCES, body_start, end), size)
        chunks += pack(text, sentences, size, overlap, context=" > ".join(path))
    return chunks


# endregion

CHUNKERS = {
    "fixed": fixed_size,
    "sentence": by_sentence,
    "recursive": recursive,
    "structure": by_structure,
}

SAMPLE = """# Power system

All electricity is made on site, mostly from sunlight.

## Fault codes

The dashboard shows a code when something goes wrong. E-204 means an inverter is \
overheating: open the vents of the inverter room and reduce the load. E-417 means the \
generator failed to start: check the fuel valve and the starter battery.
"""


def main() -> None:
    size, overlap = 20, 5
    for name, chunker in CHUNKERS.items():
        chunks = chunker(SAMPLE, size, overlap)
        print(f"{name} (size={size} words, overlap={overlap}): {len(chunks)} chunks")
        for chunk in chunks:
            shown = " ".join(chunk.text.split())
            context = f"  [{chunk.context}]" if chunk.context else ""
            print(f"  {chunk.start:>3}-{chunk.end:<3} {n_words(chunk.text):>2}w  {shown}{context}")
        print()


if __name__ == "__main__":
    main()
