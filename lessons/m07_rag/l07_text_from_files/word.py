"""A Word file for comparison: the same page as .docx, where the structure is still there.

A .docx is a zip archive with XML inside. Every paragraph says that it is one, and what kind.

    uv run python -m lessons.m07_rag.l07_text_from_files.word
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

DOCX = Path(__file__).parent / "power_system.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


# region: read_docx
def read_docx(path: Path = DOCX) -> str:
    """Paragraphs in order, headings marked as in Markdown."""
    with zipfile.ZipFile(path) as archive:
        root = ElementTree.fromstring(archive.read("word/document.xml"))
    blocks = []
    for paragraph in root.iter(f"{W}p"):
        pieces = [piece.text or "" for piece in paragraph.iter(f"{W}t")]
        text = " ".join("".join(pieces).split())
        style = paragraph.find(f"{W}pPr/{W}pStyle")
        name = "" if style is None else style.get(f"{W}val")
        heading = re.fullmatch(r"Heading(\d)", name)
        if text:
            marks = "#" * int(heading.group(1)) + " " if heading else ""
            blocks.append(marks + text)
    return "\n\n".join(blocks)


# endregion


if __name__ == "__main__":
    print(read_docx()[:600])
