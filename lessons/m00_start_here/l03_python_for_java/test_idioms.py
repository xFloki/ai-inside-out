"""Tests for m00_start_here/l03_python_for_java. Fast and offline: see lessons/AGENTS.md."""

from __future__ import annotations

import json
import shutil
import subprocess

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.m00_start_here.l03_python_for_java import export, idioms, module
from lessons.m00_start_here.l03_python_for_java.idioms import ARRAYS, ONE_ARRAY, TWO_ARRAYS


def by_name(name: str) -> idioms.Idiom:
    return next(i for i in ONE_ARRAY + TWO_ARRAYS if i.name == name)


@pytest.mark.parametrize("idiom", ONE_ARRAY + TWO_ARRAYS, ids=lambda i: i.name)
def test_the_code_on_the_page_is_the_code_that_runs(idiom):
    if idiom.name == "add_mismatch":
        with pytest.raises(ValueError, match="could not be broadcast"):
            eval(idiom.code, dict(ARRAYS))
        return
    expected = idiom.run(*(ARRAYS[name] for name in idiom.inputs))
    actual = eval(idiom.code, dict(ARRAYS))
    assert actual.shape == expected.shape
    assert np.array_equal(actual, expected)


@pytest.mark.skipif(shutil.which("java") is None, reason="needs a Java runtime")
def test_the_java_loops_give_the_same_numbers():
    run = subprocess.run(
        ["java", str(export.JAVA_FILE)], capture_output=True, text=True, timeout=50, check=True
    )
    java = dict(line.split(" = ", 1) for line in run.stdout.splitlines())
    for idiom in ONE_ARRAY + TWO_ARRAYS:
        if idiom.name == "add_mismatch":
            assert java[idiom.name] == "ArrayIndexOutOfBoundsException"
            continue
        result = idiom.run(*(ARRAYS[name] for name in idiom.inputs))
        assert json.loads(java[idiom.name]) == result.tolist(), idiom.name
    assert java["lengths"] == str(idioms.lengths)
    assert java["small"] == "[red, fig]"
    assert idioms.small == ["red", "fig"]
    assert java["sizes"] == "{apple=5, fig=3, red=3}"
    assert idioms.sizes == {"red": 3, "apple": 5, "fig": 3}
    assert java["longest"] == idioms.longest == "apple"


def test_sources_of_a_matrix_product_are_a_row_and_a_column():
    # Entry (0, 1) of m @ k reads row 0 of m and column 1 of k.
    assert idioms.sources(by_name("matmul"))[1] == [[0, 1], [1, 3]]
    assert idioms.sources(by_name("times"))[1] == [[1], [1]]


def test_sources_of_a_broadcast_reuse_the_small_array():
    found = idioms.sources(by_name("add_row"))
    assert [entry[1] for entry in found] == [[0], [1], [2], [3]] * 3
    found = idioms.sources(by_name("add_column"))
    assert [entry[1] for entry in found] == [[0]] * 4 + [[1]] * 4 + [[2]] * 4


def test_a_slice_is_a_view_and_a_condition_copies():
    assert idioms.slice_is_a_view() == (99, 0)
    x = ARRAYS["x"].copy()
    x[x > 5] = 0
    assert x.max() == 5
    for name in ["row", "column", "last_two", "corner", "transpose", "reshape"]:
        assert np.shares_memory(x, by_name(name).run(x)), name


def test_a_missing_dimension_gives_a_wrong_loss_without_an_error():
    loss, shape = idioms.silent_broadcast()
    assert shape == (3, 3)
    assert loss == pytest.approx(4 / 3)


def test_arguments_after_the_star_must_be_named():
    assert idioms.text == "Go!!"
    with pytest.raises(TypeError):
        idioms.generate("Go", 0.5)


def test_softmax_needs_the_kept_axis():
    scores = ARRAYS["x"] / 10
    p = idioms.softmax(scores)
    assert p.shape == (3, 4)
    assert np.allclose(p.sum(axis=1), 1)
    e = np.exp(scores)
    with pytest.raises(ValueError, match="could not be broadcast"):
        e / e.sum(axis=-1)


def test_small_differences_from_java():
    assert list(idioms.small_differences().values()) == [3.5, 3, 4, "fig"]


def test_claims_the_page_makes_in_words():
    x = ARRAYS["x"]
    assert x[:, 2:99].shape == (3, 2)  # cut short, no error
    assert "fig"[1:10] == "ig"
    part = idioms.words[1:]
    part[0] = "pear"
    assert idioms.words[1] == "apple"  # a slice of a list is a copy
    assert (x == x).shape == (3, 4)
    assert isinstance(3**2, int)
    assert f"{0.5:.2f}" == "0.50"
    assert list(zip([1, 2, 3], "ab", strict=False)) == [(1, "a"), (2, "b")]
    with torch.no_grad():
        assert not module.Line()(3.0).requires_grad

    class NoSuper(torch.nn.Module):
        def __init__(self):
            self.w = torch.nn.Parameter(torch.tensor(2.0))

    with pytest.raises(AttributeError, match="before Module"):
        NoSuper()


def test_the_readme_shows_the_real_output(capsys):
    readme = export.JAVA_FILE.with_name("README.md").read_text(encoding="utf-8")
    idioms.main()
    module.main()
    for line in capsys.readouterr().out.splitlines():
        assert line.rstrip() in readme


def test_backward_by_hand():
    step = module.one_step()
    assert step["loss"] == pytest.approx(16)
    assert step["w"] == pytest.approx(2.24)
    assert module.two_backwards() == (pytest.approx(-24), pytest.approx(-48))


def test_backward_twice_on_the_same_loss_is_an_error():
    loss = (module.Line()(3.0) - 10.0) ** 2
    loss.backward()
    with pytest.raises(RuntimeError, match="second time"):
        loss.backward()


def test_export_is_reproducible(tmp_data_dir):
    export.main()
    file = tmp_data_dir / export.LESSON / "idioms.json"
    first = file.read_bytes()
    export.main()
    assert file.read_bytes() == first
    data = read_json(export.LESSON, "idioms")
    assert all(len(line) <= 46 for i in data["one"] + data["two"] for line in i["java"].split("\n"))
