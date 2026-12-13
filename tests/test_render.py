import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np  # noqa: E402
import pygame  # noqa: E402
import pytest  # noqa: E402

from finger_slash_game.fingertip_trail import FingertipTrail  # noqa: E402
from finger_slash_game.fruit_physics import Projectile  # noqa: E402
from finger_slash_game.play_session import GameSession  # noqa: E402
from finger_slash_game.render import (  # noqa: E402
    BASE_COLOR, draw_background, draw_hud, draw_objects, draw_trail)

SAMPLES = [(0, 0), (1279, 0), (0, 719), (1279, 719), (640, 360)]


@pytest.fixture
def surface():
    return pygame.Surface((1280, 720))


@pytest.mark.parametrize("frame", [np.full((480, 640, 3), (200, 100, 50), np.uint8), None])
def test_background_frame_or_solid_color(surface, frame):
    draw_background(surface, frame)
    for pos in SAMPLES:
        assert (surface.get_at(pos)[:3] == BASE_COLOR) == (frame is None)


def test_background_margin_crops_frame_border(surface):
    frame = np.full((480, 640, 3), (255, 0, 0), np.uint8)  # 가장자리 15%는 빨강
    frame[72:408, 96:544] = (0, 0, 255)  # 가운데는 파랑
    draw_background(surface, np.full((480, 640, 3), (0, 0, 255), np.uint8))
    blue = surface.get_at((640, 360))  # 파랑 프레임을 반투명하게 덮은 색
    draw_background(surface, frame, margin=0.15)
    for pos in SAMPLES:
        assert surface.get_at(pos) == blue


@pytest.mark.parametrize("margin", [0.5, -0.1])
def test_background_invalid_margin(surface, margin):
    with pytest.raises(ValueError):
        draw_background(surface, None, margin)


@pytest.mark.parametrize("kind", ["fruit", "bomb"])
def test_object_drawn_at_its_position(surface, kind):
    draw_background(surface)
    draw_objects(surface, [Projectile(300, 200, 0, 0, kind)])
    assert surface.get_at((297, 205))[:3] != BASE_COLOR


def test_empty_inputs_do_not_raise(surface):
    pygame.font.init()
    font = pygame.font.Font(None, 36)
    draw_objects(surface, [])
    draw_hud(surface, font, GameSession(), best=0)
    draw_trail(surface, FingertipTrail())


def test_trail_draws_line(surface):
    draw_background(surface)
    trail = FingertipTrail(window=1)
    trail.update((100, 400))
    trail.update((500, 400))
    draw_trail(surface, trail)
    assert surface.get_at((300, 400))[:3] != BASE_COLOR
