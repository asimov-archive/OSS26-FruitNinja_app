"""시작 화면 입력 방식 선택(InputMenu)과 메뉴 버튼 마우스 클릭을 검증한다."""

import os

import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from finger_slash_game import game  # noqa: E402
from finger_slash_game.input_menu import CAMERA_ERROR, InputMenu, probe_cameras  # noqa: E402
from finger_slash_game.settings import Settings  # noqa: E402


class NoHand:
    """손이 잡히지 않는 가짜 손 입력. 연 웹캠 번호와 닫혔는지를 기록한다."""

    def __init__(self, camera=0):
        """연 웹캠 번호를 기록한다."""
        self.camera, self.closed = camera, False

    def close(self):
        """닫혔다고 기록한다."""
        self.closed = True

    def get_position(self):
        """항상 None을 반환한다."""
        return None


def test_hand_that_cannot_open_falls_back_to_mouse():
    """저장된 번호의 웹캠을 열 수 없으면 안내를 남기고 마우스로 남으며, 다시 고르면 다시 열어 본다."""
    opened = []
    menu = InputMenu(Settings("hand", 2), opened.append, lambda settings: None)
    assert (menu.mode, menu.hand, menu.error, opened) == ("mouse", None, CAMERA_ERROR, [2])
    menu.select("hand")
    assert opened == [2, 2]


def test_hand_opens_once_and_save_keeps_camera():
    """손 입력은 한 번만 열고, 저장할 때 웹캠 번호는 그대로 둔다."""
    opened, saved = [], []
    menu = InputMenu(Settings("mouse", 2), lambda camera: opened.append(NoHand(camera)) or opened[-1], saved.append)
    menu.select("hand")
    menu.select("mouse")
    menu.select("hand")
    menu.save()
    assert len(opened) == 1 and menu.hand is opened[0] and opened[0].camera == 2
    assert menu.error is None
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


def test_start_screen_with_camera_error_still_runs(tmp_path):
    """웹캠을 열 수 없다는 안내가 있는 시작 화면도 그리기 오류 없이 돈다."""
    menu = InputMenu(Settings("hand"), lambda camera: None, lambda settings: None)
    assert game.run(2, score_path=str(tmp_path / "s.json"), fixed_dt=1 / game.FPS, menu=menu) == 2


def test_probe_lists_only_cameras_that_open():
    """열리는 번호만 목록에 넣는다."""
    assert probe_cameras(lambda index: index in (0, 2)) == [0, 2]


def test_arrows_cycle_and_wrap_in_mouse_mode():
    """◀▶는 목록 안에서 돌고 끝에서 처음으로 넘어가며, 마우스 모드에서는 웹캠을 열지 않는다."""
    opened, saved = [], []
    menu = InputMenu(Settings("mouse", 5), opened.append, saved.append, [0, 2])
    assert menu.camera == 0  # 저장된 5번이 목록에 없으면 첫 번호
    menu.cycle(1)
    assert menu.camera == 2
    menu.cycle(1)
    assert menu.camera == 0
    menu.cycle(-1)
    menu.save()
    assert (menu.camera, opened, saved) == (2, [], [Settings("mouse", 2)])

def test_arrow_in_hand_mode_reopens_and_reports_failure(monkeypatch, tmp_path):
    """손 모드에서 ▶를 클릭하면 이전 웹캠을 닫고 새로 열며, 못 열면 안내와 함께 마우스로 바뀐다."""
    hands = {0: NoHand(0)}
    menu = InputMenu(Settings("hand", 0), hands.get, lambda settings: None, [0, 2])
    events = iter([_click(pygame.Rect(game.CAMERA_BUTTONS[1]).center)])
    monkeypatch.setattr(pygame.event, "get", lambda: next(events, []))
    game.run(1, score_path=str(tmp_path / "s.json"), fixed_dt=1 / game.FPS, menu=menu)
    assert hands[0].closed and (menu.mode, menu.camera, menu.error) == ("mouse", 2, CAMERA_ERROR)
    menu.cycle(1)
    menu.select("hand")
    assert (menu.mode, menu.camera, menu.error) == ("hand", 0, None)

def test_arrow_with_one_camera_keeps_open_stream():
    """웹캠이 하나뿐이면 ◀▶를 눌러도 열어 둔 손 입력을 닫거나 다시 열지 않는다."""
    opened = []
    menu = InputMenu(Settings("hand", 0), lambda camera: opened.append(NoHand(camera)) or opened[-1],
                     lambda settings: None, [0])
    menu.cycle(1)
    menu.cycle(-1)
    assert len(opened) == 1 and not opened[0].closed
    assert (menu.mode, menu.hand) == ("hand", opened[0])
    
