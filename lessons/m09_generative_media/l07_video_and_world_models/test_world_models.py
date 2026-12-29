"""Tests for m09_generative_media/l07_video_and_world_models. Fast and offline."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest
import torch

from lessons.common.export import read_json
from lessons.common.seeds import seed_everything
from lessons.m09_generative_media.l07_video_and_world_models import export
from lessons.m09_generative_media.l07_video_and_world_models.model import (
    PIXELS,
    WorldModel,
    dream,
    record_games,
    still_correct,
    train,
)
from lessons.m09_generative_media.l07_video_and_world_models.world import (
    SIZE,
    State,
    play,
    render,
    step,
)

BALL = State(x=5, y=5, vx=1, vy=1, paddle=6)


@pytest.fixture(autouse=True)
def one_thread():
    """Tiny networks train fastest on one thread, above all when other tests run alongside."""
    before = torch.get_num_threads()
    torch.set_num_threads(1)
    yield
    torch.set_num_threads(before)


def test_the_ball_moves_and_bounces_off_the_walls():
    assert step(BALL, 0) == replace(BALL, x=6, y=6)
    at_wall = step(replace(BALL, x=SIZE - 1), 0)
    assert (at_wall.x, at_wall.vx) == (SIZE - 2, -1)
    at_ceiling = step(replace(BALL, y=0, vy=-1), 0)
    assert (at_ceiling.y, at_ceiling.vy) == (1, 1)


def test_catching_and_missing():
    above_paddle = State(x=6, y=SIZE - 2, vx=1, vy=1, paddle=6)
    caught = step(above_paddle, 0)
    assert (caught.y, caught.vy, caught.vx) == (SIZE - 2, -1, -1)  # left half: goes left
    missed = step(replace(above_paddle, paddle=0), 0)
    assert (missed.x, missed.y) == (SIZE // 2, 0)


def test_the_paddle_stays_on_the_screen():
    assert step(replace(BALL, paddle=0), -1).paddle == 0
    assert step(replace(BALL, paddle=SIZE - 4), 1).paddle == SIZE - 4


def test_one_frame_does_not_show_where_the_ball_is_going():
    up, down = replace(BALL, vy=-1), BALL
    assert np.array_equal(render(up), render(down))
    assert not np.array_equal(render(step(up, 0)), render(step(down, 0)))


def test_every_frame_has_one_ball_and_a_paddle():
    frames, actions = play(300, seed_everything(0))
    assert frames.shape == (301, SIZE, SIZE)
    assert actions.shape == (300,)
    assert (frames.sum(axis=(1, 2)) == 5).all()


def test_a_dream_feeds_on_its_own_frames():
    seed_everything(0)
    model = WorldModel()
    a, b = torch.rand(PIXELS), torch.rand(PIXELS)
    two = dream(model, a, b, torch.tensor([0, 1]))
    second = model(b, two[0], torch.tensor(1)).sigmoid()
    assert torch.allclose(two[1], second)


def test_the_one_frame_model_ignores_the_frame_before():
    seed_everything(0)
    model = WorldModel(n_frames=1)
    now, action = torch.rand(PIXELS), torch.tensor(0)
    assert torch.equal(
        model(torch.rand(PIXELS), now, action), model(torch.rand(PIXELS), now, action)
    )


def test_training_lowers_the_loss():
    rng = seed_everything(0)
    model = WorldModel()
    games = record_games(50, 40, rng)
    losses = train(model, games, steps=150)
    assert losses[-1] < 0.1 * losses[0]
    assert still_correct(model, games).shape == (39,)


def test_numbers_quoted_on_the_page():
    drift = read_json(export.LESSON, "drift")
    right = drift["still_correct"]
    assert drift["parameters"] == 185_536
    assert right["one_frame"][9] < 0.05
    assert right["short"][9] == pytest.approx(0.044, abs=0.005)
    assert right["short"][-1] == pytest.approx(0.01, abs=0.005)
    assert right["long"][-1] == pytest.approx(0.73, abs=0.005)
    assert drift["one_step_opening"]["short"] == pytest.approx(0.45, abs=0.005)
    assert drift["one_step_late"]["short"] == pytest.approx(0.943, abs=0.005)
    assert drift["one_step"]["short"] == pytest.approx(0.884, abs=0.001)
    assert right["long_rounded"][-1] == pytest.approx(0.88, abs=0.005)
    assert drift["midway"]["one_step"] == pytest.approx(0.94, abs=0.005)
    assert drift["midway"]["after_10"] == pytest.approx(0.606, abs=0.005)
    assert drift["one_step"]["long"] == pytest.approx(0.999, abs=0.0005)
