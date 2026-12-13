"""시작 화면 입력 방식 선택(InputMenu)과 메뉴 버튼 마우스 클릭을 검증한다."""

import os

import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from finger_slash_game import game  # noqa: E402
from finger_slash_game.input_menu import InputMenu  # noqa: E402
from finger_slash_game.settings import Settings  # noqa: E402


class NoHand:
    """손이 잡히지 않는 가짜 손 입력."""

    def get_position(self):
        """항상 None을 반환한다."""
        return None


def test_hand_that_cannot_open_falls_back_to_mouse():
    """손 입력을 열 수 없으면 마우스로 남고, 다시 고르면 다시 열어 본다."""
    opened = []
    menu = InputMenu(Settings("hand", 2), lambda: opened.append(1), lambda settings: None)
    assert (menu.mode, menu.hand, len(opened)) == ("mouse", None, 1)
    menu.select("hand")
    assert len(opened) == 2


def test_hand_opens_once_and_save_keeps_camera():
    """손 입력은 한 번만 열고, 저장할 때 웹캠 번호는 그대로 둔다."""
    opened, saved = [], []
    menu = InputMenu(Settings("mouse", 2), lambda: opened.append(NoHand()) or opened[-1], saved.append)
    menu.select("hand")
    menu.select("mouse")
    menu.select("hand")
    menu.save()
    assert len(opened) == 1 and menu.hand is opened[0]
    assert saved == [Settings("hand", 2)]


def _click(pos):
    """왼쪽 버튼 클릭 이벤트 하나를 담은 목록을 만든다."""
    return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)]


def test_mouse_click_works_in_hand_mode_without_hand(monkeypatch, tmp_path):
    """손 모드에서 손이 안 잡혀도 클릭으로 마우스를 고르고 START를 누르면 시작·저장한다."""
    saved, sessions = [], []
    menu = InputMenu(Settings("hand", 1), NoHand, saved.append)
    start = pygame.Rect(game.BUTTON).center
    events = iter([_click((0, 0)), _click(start)])  # 빈 곳 클릭은 무시
    monkeypatch.setattr(pygame.event, "get", lambda: next(events, []))
    real = game.GameSession
    monkeypatch.setattr(game, "GameSession", lambda *args: sessions.append(args) or real(*args))
    game.run(3, score_path=str(tmp_path / "s.json"), fixed_dt=1 / game.FPS, menu=menu)
    assert menu.mode == "hand" and len(sessions) == 1
    assert saved == [Settings("hand", 1)]


def test_click_switches_to_mouse(monkeypatch, tmp_path):
    """손 모드에서 마우스 버튼을 클릭하면 마우스 입력으로 바뀐다."""
    menu = InputMenu(Settings("hand"), NoHand, lambda settings: None)
    events = iter([_click(pygame.Rect(game.MODE_BUTTONS["mouse"]).center)])
    monkeypatch.setattr(pygame.event, "get", lambda: next(events, []))
    game.run(2, score_path=str(tmp_path / "s.json"), fixed_dt=1 / game.FPS, menu=menu)
    assert menu.mode == "mouse"
