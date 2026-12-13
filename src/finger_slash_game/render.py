"""게임 화면(배경, 물체, HUD, 손끝 궤적)을 대상 Surface에 그린다. 창은 만들지 않는다."""

from functools import lru_cache

import pygame

from finger_slash_game.placeholder_art import FRUIT_DRAWERS, make_bomb, make_fruit
from finger_slash_game.slicing import check_margin

BASE_COLOR = (20, 20, 30)
FRAME_ALPHA = 180  # 0~255, 카메라 화면을 바탕색 위에 반투명하게 덮는 정도
TRAIL_COLOR = (255, 255, 255)
TRAIL_WIDTH = 6  # px
FRUIT_KINDS = sorted(FRUIT_DRAWERS)


def draw_background(surface: pygame.Surface, frame=None, margin: float = 0.0) -> None:
    """카메라 화면을 Surface 전체 크기로 늘려 바탕색 위에 반투명하게 그린다.

    track_fingertip과 같은 margin으로 가장자리를 잘라, 화면 속 손끝이 커서 아래에 오게 한다.

    Args:
        surface: 그릴 대상.
        frame: (높이, 너비, 3) uint8 RGB 배열. None이면 바탕색만 칠한다.
        margin: 프레임 각 변에서 잘라 낼 비율(0 이상 0.5 미만). 기본값 0.0은 자르지 않는다.
    Returns:
        None.
    Raises:
        ValueError: margin이 0 이상 0.5 미만이 아닐 때, 또는
            frame 모양이 (높이, 너비, 3)이 아닐 때 (pygame.surfarray에서 발생).
    Examples:
        >>> s = pygame.Surface((4, 4)); draw_background(s)
        >>> s.get_at((0, 0))[:3] == BASE_COLOR
        True
    """
    check_margin(margin)
    surface.fill(BASE_COLOR)
    if frame is None:
        return
    h, w = frame.shape[:2]
    top, left = round(margin * h), round(margin * w)
    frame = frame[top:h - top, left:w - left]
    # numpy는 (행=y, 열=x), pygame.surfarray는 (x, y) 순서라 두 축을 바꾼다
    image = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
    image = pygame.transform.scale(image, surface.get_size())
    image.set_alpha(FRAME_ALPHA)
    surface.blit(image, (0, 0))


@lru_cache(maxsize=None)
def _sprite(kind: str, radius: int) -> pygame.Surface:
    """(종류, 반지름)마다 그림을 한 번만 만들고 이후에는 같은 Surface를 돌려준다."""
    return make_bomb(radius) if kind == "bomb" else make_fruit(kind, radius)


def draw_objects(surface: pygame.Surface, objects) -> None:
    """물체마다 placeholder_art 그림을 중심 (x, y)에 맞춰 그린다.

    과일 종류는 obj.fruit를 쓴다. fruit가 없는 물체는 발사 후 바뀌지 않는
    int(abs(vx)) % 3으로 고른다.

    Args:
        surface: 그릴 대상.
        objects: x, y, vx, kind("fruit"/"bomb"), radius 속성(선택: fruit)을 가진 물체 목록.
    Returns:
        None.
    Raises:
        ValueError: 반올림한 radius가 양의 정수가 아닐 때.
    """
    for obj in objects:
        fruit = getattr(obj, "fruit", None) or FRUIT_KINDS[int(abs(obj.vx)) % len(FRUIT_KINDS)]
        kind = "bomb" if obj.kind == "bomb" else fruit
        sprite = _sprite(kind, round(obj.radius))
        surface.blit(sprite, sprite.get_rect(center=(round(obj.x), round(obj.y))))


def draw_hud(surface: pygame.Surface, font: pygame.font.Font, session, best: int) -> None:
    """왼쪽 위에 점수, 최고 점수, 목숨, 경과 초를 한 줄로 그린다.

    Args:
        surface: 그릴 대상.
        font: 글자를 그릴 폰트. 호출하는 쪽에서 한 번 만들어 넘긴다.
        session: score, lives, elapsed 속성을 가진 GameSession.
        best: 최고 점수.
    Returns:
        None.
    Raises:
        없음.
    """
    text = f"Score {session.score}   Best {best}   Lives {session.lives}   Time {int(session.elapsed)}s"
    surface.blit(font.render(text, True, "white"), (20, 16))


def draw_trail(surface: pygame.Surface, trail) -> None:
    """FingertipTrail의 부드럽게 한 위치들을 꺾은선으로 잇는다. 점이 2개 미만이면 그리지 않는다.

    Args:
        surface: 그릴 대상.
        trail: smoothed_positions()로 (x, y) 목록을 주는 FingertipTrail.
    Returns:
        None.
    Raises:
        없음.
    """
    points = trail.smoothed_positions()
    if len(points) >= 2:
        pygame.draw.lines(surface, TRAIL_COLOR, False, points, TRAIL_WIDTH)
