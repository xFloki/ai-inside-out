"""Offline tests: the search and the loss on exported vectors. No model is loaded."""

from __future__ import annotations

import numpy as np
import pytest

from lessons.common.export import read_json, read_tensors
from lessons.common.seeds import make_rng
from lessons.m13_capstones.c04_semantic_image_search import make_photos, search
from lessons.m13_capstones.c04_semantic_image_search.contrastive import clip_loss
from lessons.m13_capstones.c04_semantic_image_search.encoder import normalize, open_photo
from lessons.m13_capstones.c04_semantic_image_search.evaluate import SEARCHES, score
from lessons.m13_capstones.c04_semantic_image_search.search import LESSON, Index, search_names


@pytest.fixture(scope="module")
def exported() -> tuple[dict, Index, np.ndarray]:
    info, vectors = read_json(LESSON, "index"), read_tensors(LESSON, "vectors")
    index = Index(info["photos"], vectors["photos"], np.array(info["usual"]))
    return info, index, vectors["texts"]


class FakeEncoder:
    """Two "photos" and any sentence, as fixed vectors."""

    calls = 0

    def photos(self, paths):
        FakeEncoder.calls += 1
        return normalize(np.eye(3)[: len(paths)] + 0.1)

    def texts(self, sentences):
        return normalize(np.ones((len(sentences), 3)))


def test_search_orders_by_cosine_and_the_correction_removes_the_usual_score():
    vectors = normalize(np.array([[1.0, 0.2], [0.8, 0.8]]))
    index = Index(["a", "b"], vectors, usual=np.array([0.0, 0.5]))
    query = normalize(np.array([0.7, 0.6]))
    assert [n for n, _ in index.search(query, corrected=False)] == ["b", "a"]
    assert [n for n, _ in index.search(query)] == ["a", "b"]


def test_file_name_search_only_matches_words():
    names = ["red_barn.jpg", "barn_owl.jpg", "beach.jpg"]
    assert search_names(names, "a red barn") == [0, 1]
    assert search_names(names, "seaside") == []


def test_the_index_is_built_once_and_rebuilt_when_the_folder_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(search, "cache_dir", lambda: tmp_path / "cache")
    folder = tmp_path / "photos"
    folder.mkdir()
    (folder / "one.jpg").write_bytes(b"1")
    (folder / "notes.txt").write_text("not a photo")
    FakeEncoder.calls = 0
    first = search.load_or_build(folder, FakeEncoder())
    again = search.load_or_build(folder, FakeEncoder())
    assert first.names == again.names == ["one.jpg"]
    assert FakeEncoder.calls == 1
    (folder / "two.jpg").write_bytes(b"2")
    assert search.load_or_build(folder, FakeEncoder()).names == ["one.jpg", "two.jpg"]


def test_a_photo_stored_rotated_is_opened_upright(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    exif = Image.Exif()
    exif[0x0112] = 6  # "turn me 90 degrees clockwise"
    Image.new("RGB", (40, 30)).save(tmp_path / "phone.jpg", exif=exif)
    assert open_photo(tmp_path / "phone.jpg").size == (30, 40)


def test_loss_is_a_blind_guess_without_information_and_zero_when_every_pair_matches():
    photos = normalize(make_rng(0).normal(size=(8, 32)))
    same = np.repeat(photos[:1], 8, axis=0)
    assert clip_loss(photos, same) > 0
    assert clip_loss(same, same) == pytest.approx(np.log(8))
    assert clip_loss(photos, photos) == pytest.approx(0, abs=1e-6)


def test_loss_matches_pytorch():
    torch = pytest.importorskip("torch")
    rng = make_rng(1)
    a, b = normalize(rng.normal(size=(5, 16))), normalize(rng.normal(size=(5, 16)))
    table = torch.tensor(10 * a @ b.T)
    target = torch.arange(5)
    ce = torch.nn.functional.cross_entropy
    assert clip_loss(a, b, 10) == pytest.approx(
        ((ce(table, target) + ce(table.T, target)) / 2).item()
    )


def test_a_camera_view_looks_where_it_is_told():
    panorama = np.zeros((180, 360, 3), dtype=np.uint8)
    panorama[:, 268:273] = 255  # a white stripe 90 degrees to the right of the middle
    ahead, right = make_photos.view(panorama, 0), make_photos.view(panorama, 90)
    middle = make_photos.SIZE[0] // 2
    assert ahead.max() == 0
    assert right[100, middle].min() == 255


def test_exported_results_are_what_the_vectors_give(exported):
    info, index, texts = exported
    for mode, corrected in (("clip", False), ("corrected", True)):
        ours = [[n for n, _ in index.search(q, 3, corrected=corrected)] for q in texts]
        agree = np.mean([a == b for a, b in zip(ours, info["reference"][mode], strict=True)])
        assert agree > 0.98


def test_what_the_page_says_about_the_scores(exported):
    _info, index, texts = exported
    rows = {row["method"]: row for row in read_json(LESSON, "evaluation")["rows"]}
    ours = [[n for n, _ in index.search(q, 60, corrected=False)] for q in texts[: len(SEARCHES)]]
    assert score(ours)["top_1"] == pytest.approx(rows["CLIP"]["top_1"])
    assert rows["words in the file name"]["top_1"] < 0.2 < 0.75 < rows["CLIP"]["top_1"]
    assert rows["CLIP, minus each photo's usual score"]["top_1"] > rows["CLIP"]["top_1"]


def test_negation_is_ignored(exported):
    info, index, texts = exported
    query = texts[info["sentences"].index("a forest without snow")]
    snowy = {"snowy_forest_path_01", "birchwood"}
    assert snowy <= {n for n, _ in index.search(query, 3, corrected=False)}
