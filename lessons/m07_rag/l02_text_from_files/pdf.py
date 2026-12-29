"""Open a PDF with nothing but the standard library, and see what it says about its text.

A PDF holds no sentences. It holds drawing commands: choose a font, move the pen, draw glyph
0x001E, move the pen, draw glyph 0x002D. This file follows those commands and writes down where
every piece of text lands:

    read_objects    split the file into its numbered objects
    font_table      glyph number -> characters, and glyph number -> width
    page_words      run the drawing commands of a page and return its words with positions

It reads the PDFs that Chrome prints. Real files also come encrypted, with other
fonts and compressed object tables: use a library for those (see ``with_libraries.py``).

    uv run python -m lessons.m07_rag.l02_text_from_files.pdf
"""

from __future__ import annotations

import re
import zlib
from dataclasses import dataclass
from pathlib import Path

HANDBOOK = Path(__file__).parent / "handbook.pdf"
# What comes before a drawing command, and the command.
COMMAND = re.compile(r"(.*?)\b(cm|q|Q|Tf|Tm|Td|Tj|ET)\b")


@dataclass(frozen=True)
class Word:
    """Some characters on the page. ``x`` runs from the left and ``y`` from the top, in points."""

    text: str
    x: float  # left edge
    y: float  # baseline
    right: float  # right edge
    size: float  # font size


@dataclass(frozen=True)
class Font:
    chars: dict[int, str]  # glyph number -> the characters it stands for (the ToUnicode table)
    widths: dict[int, float]  # glyph number -> width, in thousandths of the font size
    default_width: float  # /DW, the width of every glyph the list leaves out


# region: objects
def read_objects(data: bytes) -> dict[int, bytes]:
    """A PDF is a list of numbered objects: ``12 0 obj … endobj``. Returns number -> content."""
    pattern = re.compile(rb"(\d+) 0 obj(.*?)endobj", re.DOTALL)
    return {int(number): body for number, body in pattern.findall(data)}


def stream(body: bytes) -> bytes:
    """The payload of an object, unpacked. Page contents and font tables are zlib-compressed."""
    start = re.search(rb"stream\r?\n", body).end()
    return zlib.decompress(body[start : body.rindex(b"endstream")])


# endregion


def reference(body: bytes, key: bytes) -> int:
    """The object number that ``/Key 12 0 R`` or ``/Key [12 0 R]`` points to."""
    return int(re.search(rb"/" + key + rb"\s*\[?\s*(\d+) 0 R", body).group(1))


# region: to_unicode
def characters(table: str) -> dict[int, str]:
    """Read a ToUnicode table. Without it, a glyph number means nothing."""
    chars: dict[int, str] = {}
    decode = lambda code: bytes.fromhex(code).decode("utf-16-be")  # noqa: E731
    for block in re.findall(r"beginbfchar(.*?)endbfchar", table, re.DOTALL):
        for glyph, code in re.findall(r"<(\w+)>\s*<(\w+)>", block):
            chars[int(glyph, 16)] = decode(code)  # one glyph can stand for two letters: "tt"
    for block in re.findall(r"beginbfrange(.*?)endbfrange", table, re.DOTALL):
        for first, last, code in re.findall(r"<(\w+)>\s*<(\w+)>\s*<(\w+)>", block):
            for i, glyph in enumerate(range(int(first, 16), int(last, 16) + 1)):
                chars[glyph] = chr(int(code, 16) + i)
    return chars


# endregion


def glyph_widths(body: str) -> dict[int, float]:
    """Read ``/W [0 [506 0 226] 399 1142 506]``: runs of widths, or one width for a range."""
    array = re.search(r"/W\s*\[(.*)\]", body, re.DOTALL)
    widths: dict[int, float] = {}
    for first, run, last, width in re.findall(
        r"(\d+)\s*(?:\[([^\]]*)\]|(\d+)\s+([\d.]+))", array.group(1) if array else ""
    ):
        if run:
            widths.update({int(first) + i: float(w) for i, w in enumerate(run.split())})
        else:
            widths.update(dict.fromkeys(range(int(first), int(last) + 1), float(width)))
    return widths


def font_table(objects: dict[int, bytes], number: int) -> Font:
    body = objects[number]
    descendant = objects[reference(body, b"DescendantFonts")]
    default = re.search(rb"/DW ([\d.]+)", descendant)
    return Font(
        chars=characters(stream(objects[reference(body, b"ToUnicode")]).decode("latin-1")),
        widths=glyph_widths(descendant.decode("latin-1")),
        default_width=float(default.group(1)) if default else 1000.0,
    )


def multiply(m: list[float], n: list[float]) -> list[float]:
    """Combine two PDF transforms ``[a b c d e f]``: first ``m``, then ``n``."""
    a, b, c, d, e, f = m
    p, q, r, s, t, u = n
    return [a*p + b*r, a*q + b*s, c*p + d*r, c*q + d*s, e*p + f*r + t, e*q + f*s + u]  # fmt: skip


def page_words(content: str, fonts: dict[str, Font], height: float) -> list[Word]:
    """Follow the drawing commands of one page. Returns its words in the order they are drawn."""
    words: list[Word] = []
    glyphs: list[tuple[str, float, float]] = []  # characters, left edge, right edge of one word
    page, saved, text = [1, 0, 0, 1, 0, 0], [], [1, 0, 0, 1, 0, 0]
    font, size, y = None, 0.0, 0.0

    def end_word() -> None:
        if glyphs:
            letters = "".join(char for char, _, _ in glyphs)
            words.append(Word(letters, glyphs[0][1], y, glyphs[-1][2], size * abs(page[0])))
            glyphs.clear()

    # region: commands
    for line in content.splitlines():
        # "4.8 0 Td <002D> Tj" is two commands: the numbers come first.
        for args, command in COMMAND.findall(line):
            if command == "q":
                saved.append(page)
            elif command == "Q":
                page = saved.pop()
            elif command == "cm":  # move or scale the whole page
                page = multiply([float(n) for n in args.split()], page)
            elif command == "Tf":  # choose a font: "/F4 10 Tf"
                name, points = args.split()
                font, size = fonts[name[1:]], float(points)
            elif command == "Tm":  # put the pen somewhere
                text = [float(n) for n in args.split()]
            elif command == "Td":  # move the pen
                dx, dy = (float(n) for n in args.split())
                text = multiply([1, 0, 0, 1, dx, dy], text)
            elif command == "Tj":  # draw glyphs: "<001E0075> Tj"
                scale, _, _, _, left, baseline = multiply(text, page)
                y = height - baseline
                codes = re.search(r"<(\w+)>", args).group(1)
                for i in range(0, len(codes), 4):
                    glyph = int(codes[i : i + 4], 16)
                    units = font.widths.get(glyph, font.default_width)
                    right = left + units / 1000 * size * scale
                    char = font.chars.get(glyph, "\ufffd")
                    if char.isspace():
                        end_word()
                    else:
                        glyphs.append((char, left, right))
                    left = right
            else:  # ET: the end of a piece of text
                end_word()
    # endregion
    return words


def page_numbers(objects: dict[int, bytes]) -> list[int]:
    """Object numbers of the pages, in reading order (the page tree gives the order)."""

    def walk(number: int) -> list[int]:
        kids = re.search(rb"/Kids\s*\[(.*?)\]", objects[number], re.DOTALL)
        if not kids:
            return [number]
        return [p for kid in re.findall(rb"(\d+) 0 R", kids.group(1)) for p in walk(int(kid))]

    root = next(body for body in objects.values() if re.search(rb"/Type\s*/Catalog", body))
    return walk(reference(root, b"Pages"))


def page_content(objects: dict[int, bytes], number: int) -> str:
    return stream(objects[reference(objects[number], b"Contents")]).decode("latin-1")


def read_pdf(path: Path = HANDBOOK) -> list[list[Word]]:
    """The words of every page, in the order the file draws them."""
    objects = read_objects(path.read_bytes())
    pages, cache = [], {}
    for number in page_numbers(objects):
        body = objects[number].decode("latin-1")
        fonts = {}
        for name, font in re.findall(r"/(F\d+) (\d+) 0 R", body):
            cache.setdefault(font, None)
            cache[font] = cache[font] or font_table(objects, int(font))
            fonts[name] = cache[font]
        height = float(re.search(r"/MediaBox\s*\[\S+ \S+ \S+ ([\d.]+)\]", body).group(1))
        pages.append(page_words(page_content(objects, number), fonts, height))
    return pages


def main() -> None:
    objects = read_objects(HANDBOOK.read_bytes())
    number = page_numbers(objects)[3]
    content = page_content(objects, number)
    at = content.index("/F5")
    print("Page 4 of the handbook, as the file stores its title:\n")
    print("\n".join(content[at:].splitlines()[:8]))
    words = read_pdf()[3]
    print(f"\nThe same page as {len(words)} words with positions, in file order:\n")
    for word in words[:16]:
        print(f"  x {word.x:6.1f}  y {word.y:6.1f}  size {word.size:4.1f}  {word.text}")


if __name__ == "__main__":
    main()
