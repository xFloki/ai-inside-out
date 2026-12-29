"""Print the Skerra handbook as a PDF, the way an office would: two columns, header, page number.

This makes ``handbook.pdf``, the file the lesson reads. The PDF is committed, so you only need
this script (and a Chrome or Chromium) to change how the handbook looks:

    uv run python -m lessons.m07_rag.l02_text_from_files.typeset --chrome /path/to/chrome

Chrome prints a creation date into the file, so a new run differs in a few bytes.
"""

from __future__ import annotations

import argparse
import html
import re
import subprocess
import tempfile
from pathlib import Path

from lessons.m07_rag.l02_text_from_files.corpus import load_documents

HERE = Path(__file__).parent
PDF_FILE = HERE / "handbook.pdf"

# The last page is a table. Its facts are the ones of the page "Power system".
FAULT_CARD = [
    ("Code", "What it means", "What to do"),
    (
        "E-204",
        "An inverter is overheating",
        "Open the vents of the inverter room and reduce the load",
    ),
    ("E-311", "The battery cells are out of balance", "Nothing, unless it lasts longer than a day"),
    ("E-417", "The generator failed to start", "Check the fuel valve and the starter battery"),
    (
        "E-520",
        "A ground fault on the Boathouse circuit",
        "Switch off the Boathouse breaker and call the technical officer",
    ),
]

CSS = """
@page { size: A5; margin: 17mm 13mm 15mm;
  @top-left { content: "Skerra Station Handbook"; font: 7.5pt Carlito; }
  @top-right { content: "Printed copies go out of date"; font: 7.5pt Carlito; }
  @bottom-center { content: "Page " counter(page) " of 25"; font: 7.5pt Carlito; } }
body { margin: 0; font: 9pt/1.32 Caladea; }
section { break-after: page; }
.columns { columns: 2; column-gap: 7mm; text-align: justify; hyphens: auto; }
h1 { font: bold 17pt Carlito; margin: 0 0 3mm; }
h2 { font: bold 11pt Carlito; margin: 2.5mm 0 1mm; text-align: left; hyphens: none; }
p { margin: 0 0 1.5mm; }
table { border-collapse: collapse; width: 100%; }
td, th { border-top: 0.5pt solid; padding: 1.6mm 5mm 1.6mm 0; text-align: left; vertical-align: top; }
td:first-child { white-space: nowrap; }
td:nth-child(2) { width: 38mm; }
"""


def page_html(markdown: str) -> str:
    """One handbook page. The corpus uses only headings and paragraphs."""
    blocks = []
    for block in re.split(r"\n\s*\n", markdown.strip()):
        level = len(block) - len(block.lstrip("#"))
        text = html.escape(" ".join(block.lstrip("# ").split()))
        blocks.append((level, f"<h{level}>{text}</h{level}>" if level else f"<p>{text}</p>"))
    title = "".join(b for level, b in blocks if level == 1)
    body = "".join(b for level, b in blocks if level != 1)
    return f'<section>{title}<div class="columns">{body}</div></section>'


def table_html() -> str:
    rows = "".join(
        "<tr>" + "".join(f"<{tag}>{html.escape(c)}</{tag}>" for c in row) + "</tr>"
        for tag, row in zip(["th"] + ["td"] * len(FAULT_CARD), FAULT_CARD)
    )
    return f"<section><h1>Fault code card</h1><table>{rows}</table></section>"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--chrome", default="chromium", help="path to Chrome or Chromium")
    args = parser.parse_args()
    pages = "".join(page_html(doc.text) for doc in load_documents()) + table_html()
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "handbook.html"
        source.write_text(
            f'<!doctype html><html lang="en-GB"><meta charset="utf-8"><title>Handbook</title>'
            f"<style>{CSS}</style><body>{pages}</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                args.chrome,
                "--headless",
                "--no-sandbox",
                "--disable-pdf-tagging",
                "--no-pdf-header-footer",
                f"--print-to-pdf={PDF_FILE}",
                source.as_uri(),
            ],
            check=True,
        )
    print(f"wrote {PDF_FILE} ({PDF_FILE.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
