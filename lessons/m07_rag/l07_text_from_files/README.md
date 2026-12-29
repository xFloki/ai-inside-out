# Text from files

> Module 7, Retrieval-augmented generation · lesson 7 · [open the interactive page](https://xfloki.github.io/ai-inside-out/rag/text-from-files/)

Open a real PDF with the standard library, see that it holds drawing commands and not sentences,
rebuild the text, and measure what each repair is worth to retrieval. Read it before Chunking.

## What is here

| File                                 | What it does                                                                                     |
| ------------------------------------ | ------------------------------------------------------------------------------------------------ |
| `handbook.pdf`                       | The course's handbook printed by Chrome: 24 two-column pages and one page with a table           |
| `power_system.docx`                  | One of those pages as a Word file, for comparison                                                |
| `pdf.py`                             | A small PDF reader: objects, font tables, drawing commands. Returns words with positions         |
| `repair.py`                          | From positions to Markdown: joined letters, header and footer, columns, lines, headings, a table |
| `word.py`                            | The same page from the `.docx`, where every paragraph and heading is marked                      |
| `evaluate.py`                        | Indexes the handbook in six states of repair and asks it 46 questions                            |
| `record.py`, `recorded_answers.json` | What Qwen3-1.7B answers from the scrambled and from the repaired text                            |
| `with_libraries.py`                  | The same count for pypdf and pdftotext, each in two modes                                        |
| `typeset.py`                         | Prints `handbook.pdf` again. Needs Chrome; you only need it to change the layout                 |
| `export.py`                          | Writes the data the page shows to `web/public/data/m07_rag/l07_text_from_files/`                 |
| `test_text_from_files.py`            | Tests: 23 of 24 pages come back letter for letter, and what each repair does                     |

## Run it

```bash
uv run python -m lessons.m07_rag.l07_text_from_files.pdf          # what the file really says
uv run python -m lessons.m07_rag.l07_text_from_files.repair       # before and after
uv run python -m lessons.m07_rag.l07_text_from_files.evaluate     # the table below (downloads MiniLM, 90 MB)
uv run python -m lessons.m07_rag.l07_text_from_files.export       # regenerate the page's data
uv run --with pypdf python -m lessons.m07_rag.l07_text_from_files.with_libraries
uv run pytest lessons/m07_rag/l07_text_from_files                 # tests, offline
```

Expected output of `evaluate`:

```text
reading       chunks  intact   top 3    page   of 46 questions
across           106       4       3      40
columns          106      38      30      42
furniture         99      40      34      43
hyphens           99      46      40      43
headings         100      46      39      43
original         100      46      39      43
```

`intact`: the sentence that answers the question is in the text, word for word. `top 3`: one of the
3 best chunks holds all of it. `page`: one of the 3 best chunks comes from the right page.

## How it works

**Reading.** A PDF is a list of numbered objects. The content of a page is a compressed list of
commands: choose a font (`Tf`), place the pen (`Tm`), move it (`Td`), draw glyphs (`Tj`). A glyph
number means nothing without the font's `ToUnicode` table. `page_words` follows the pen and returns
words with a left edge, a right edge, a baseline and a font size.

**Repairing.** `drop_furniture` removes text found at the same height on more than half of the
pages. `gaps` looks for vertical bands that no word of running text crosses; `by_column` reads
between them. `join_lines` merges lines at the normal line distance and removes the hyphens the
printer added. The rule keeps a hyphen when the document writes the same compound elsewhere, so it
gets "sign-off" wrong: the only one is cut at its own hyphen. `read_table` uses the same bands as
cell borders. Which of the two a page needs is decided by hand here.

**Limits.** The reader handles PDFs printed by Chrome: no encryption, no compressed object tables,
no simple 8-bit fonts. The handbook was printed without the accessibility tags Chrome adds by
default, which would give the reading order when present. The thresholds were chosen for this
handbook.

**The models** are `all-MiniLM-L6-v2` and `Qwen/Qwen3-1.7B`, both Apache-2.0.

**The recorded answers** are judged by a fixed list of facts per question (`FACTS` in `record.py`).
The judge is simple: it does not notice a wrong detail next to the right fact.

## Go deeper

- The pypdf authors, [_Extract Text from a PDF_](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).
- Christoph Auer et al., _Docling Technical Report_ (2024), [arXiv:2408.09869](https://arxiv.org/abs/2408.09869).
- Linke Ouyang et al., _OmniDocBench_ (CVPR 2025), [arXiv:2412.07626](https://arxiv.org/abs/2412.07626).
