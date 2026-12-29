"""Tests for m07_rag/l02_text_from_files. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import pytest

from lessons.common.export import read_json
from lessons.m07_rag.l02_text_from_files import export
from lessons.m07_rag.l02_text_from_files.corpus import load_documents, load_questions
from lessons.m07_rag.l02_text_from_files.embedder import toy_embed
from lessons.m07_rag.l02_text_from_files.evaluate import count, evaluate, windows
from lessons.m07_rag.l02_text_from_files.pdf import Font, Word, characters, page_words, read_pdf
from lessons.m07_rag.l02_text_from_files.record import FACTS, is_right
from lessons.m07_rag.l02_text_from_files.repair import (
    by_column,
    drop_furniture,
    gaps,
    join_hyphen,
    plain_letters,
    read_table,
    repair,
    to_lines,
)
from lessons.m07_rag.l02_text_from_files.typeset import FAULT_CARD
from lessons.m07_rag.l02_text_from_files.word import read_docx


@pytest.fixture(scope="module")
def pages() -> list[list[Word]]:
    return read_pdf()


def original(number: int) -> str:
    blocks = load_documents()[number].text.strip().split("\n\n")
    return "\n\n".join(" ".join(block.split()) for block in blocks)


def test_to_unicode_reads_single_glyphs_ranges_and_ligatures():
    table = """1 beginbfchar <08A2> <00740074> endbfchar
               1 beginbfrange <0044> <0046> <0061> endbfrange"""
    assert characters(table) == {0x08A2: "tt", 0x44: "a", 0x45: "b", 0x46: "c"}


def test_drawing_commands_become_words_with_positions():
    font = Font(chars={1: "H", 2: "i", 3: " "}, widths={1: 600, 2: 400}, default_width=500)
    content = "BT\n/F1 10 Tf\n1 0 0 1 50 700 Tm\n<00010002> Tj\n10 0 Td <00030001> Tj\nET"
    hi, h = page_words(content, {"F1": font}, height=800)
    assert (hi.text, hi.x, hi.y, hi.right) == ("Hi", 50, 100, 60)
    assert (h.text, h.x) == ("H", 65)  # moved 10, then a space of 500/1000 × 10


def test_a_scanned_page_has_no_words():
    assert page_words("q\n420 0 0 595 0 0 cm\n/Im0 Do\nQ", {}, height=595) == []


def test_reading_straight_across_mixes_the_two_columns(pages):
    lines = [line.text for line in to_lines(pages[3])]
    assert (
        "The island has no cable to the mainland. All above 60 percent. The dashboard is the"
        in (lines)
    )


def test_the_header_and_the_page_number_go_and_nothing_else(pages):
    clean = drop_furniture(pages)
    removed = [w.text for page, kept in zip(pages, clean) for w in page if w not in kept]
    assert len(removed) == 25 * 13  # "Skerra Station Handbook", the note, "Page 4 of 25"


def test_columns_have_one_gap_and_the_table_two(pages):
    clean = drop_furniture(pages)
    assert len(gaps(clean[3])) == 1
    assert len(gaps(clean[24])) == 2
    assert by_column(clean[3])[0].text == "Power system"


def test_a_hyphen_stays_when_the_document_writes_the_compound():
    compounds = {"kilowatt-hours"}
    assert join_hyphen("from sun-", "light, and", compounds) == "from sunlight, and"
    assert join_hyphen("120 kilowatt-", "hours, enough", compounds) == "120 kilowatt-hours, enough"
    assert join_hyphen("code E-", "204", compounds) == "code E-204"
    assert join_hyphen("no", "hyphen", compounds) == "no hyphen"


def test_23_of_24_pages_come_back_exactly(pages):
    repaired = repair(pages)
    different = [n for n in range(24) if repaired[n] != original(n)]
    assert different == [9]  # "Boats": both hyphens there belonged to the word
    assert "signoff" in repaired[9]
    assert "sign-off" in original(9)


def test_joined_letters_are_split_again(pages):
    assert any("ﬁ" in word.text for page in pages for word in page)
    assert not any("ﬁ" in word.text for page in plain_letters(pages) for word in page)


def test_the_table_comes_back_cell_by_cell(pages):
    _, table = read_table(drop_furniture(pages)[24])
    rows = [tuple(cell.strip() for cell in row.strip("|").split("|")) for row in table.split("\n")]
    assert [rows[0], *rows[2:]] == FAULT_CARD


def test_a_word_file_needs_no_repair():
    assert read_docx() == original(3)


def test_windows_overlap():
    chunks = windows(" ".join(str(i) for i in range(150)))
    assert [chunk.split()[0] for chunk in chunks] == ["0", "60", "120"]


def test_answers_survive_only_after_the_repairs():
    results = evaluate(toy_embed)
    assert [count(result, "intact") for result in results.values()] == [4, 38, 40, 46, 46, 46]


def test_the_judge_needs_every_fact():
    assert set(FACTS) == {q.id for q in load_questions()}
    assert is_right("q13", "It takes 2 hours and 15 minutes.")
    assert not is_right("q13", "It takes 2 hours.")
    assert not is_right("q05", "It can go to 1600 metres.")


def test_pages_export_is_reproducible(tmp_data_dir):
    first = export.write_json(export.LESSON, "pages", export.build_pages(), seed=0).read_bytes()
    again = export.write_json(export.LESSON, "pages", export.build_pages(), seed=0).read_bytes()
    assert first == again
    assert len(read_json(export.LESSON, "pages")["pages"]) == 2


def test_a_scanned_page_gives_an_empty_text(pages):
    repaired = repair([*pages[:4], []])
    assert repaired[4] == ""
    assert "Power system" in repaired[3]


def test_this_file_happens_to_draw_its_columns_in_order(pages):
    """The page says that 40 of 46 answers survive in the order of the file."""
    texts = [" ".join(word.text for word in page) for page in plain_letters(pages)]
    ids = [doc.id for doc in load_documents()]
    assert sum(q.evidence in texts[ids.index(q.doc)] for q in load_questions()) == 40
