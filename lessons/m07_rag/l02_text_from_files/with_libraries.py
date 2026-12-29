"""The same handbook through two real tools, each in its two modes.

pypdf is not a dependency of this repository, and pdftotext is a program (package
``poppler-utils`` on Linux, ``poppler`` in Homebrew), so ask for them when you run this:

    uv run --with pypdf python -m lessons.m07_rag.l02_text_from_files.with_libraries
"""

from __future__ import annotations

import shutil
import subprocess

from lessons.m07_rag.l02_text_from_files.corpus import load_documents, load_questions
from lessons.m07_rag.l02_text_from_files.embedder import embed
from lessons.m07_rag.l02_text_from_files.evaluate import count, score
from lessons.m07_rag.l02_text_from_files.pdf import HANDBOOK


# region: pypdf
def with_pypdf(mode: str = "plain") -> list[str]:
    from pypdf import PdfReader

    pages = PdfReader(HANDBOOK).pages
    return [page.extract_text(extraction_mode=mode) for page in pages]


# endregion


def with_pdftotext(*options: str) -> list[str]:
    command = ["pdftotext", *options, str(HANDBOOK), "-"]
    output = subprocess.run(command, capture_output=True, text=True, check=True).stdout
    return output.split("\f")  # a form feed ends every page


def main() -> None:
    runs = {"pypdf": with_pypdf(), "pypdf, layout mode": with_pypdf("layout")}
    if shutil.which("pdftotext"):
        runs["pdftotext"] = with_pdftotext()
        runs["pdftotext -layout"] = with_pdftotext("-layout")
    ids = [doc.id for doc in load_documents()]
    print(f"{'tool':<22}{'intact':>8}{'top 3':>8}{'page':>8}   of 46 questions")
    for name, pages in runs.items():
        result = score(pages[:24], load_questions(), ids, embed)
        print(f"{name:<22}" + "".join(f"{count(result, k):>8}" for k in ("intact", "top3", "page")))


if __name__ == "__main__":
    main()
