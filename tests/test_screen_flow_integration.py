"""게임 루프의 메뉴 입력과 최고 점수 저장을 검증한다.

game.GameSession과 마우스 입력을 바꿔 끼워 시작 → 게임 오버 → 저장 → 재시작 흐름을 확인한다.
"""

import json
from itertools import count

import pygame

from finger_slash_game import game


def test_mouse_hover_starts_and_restarts_game(monkeypatch, tmp_path):
    """1초 체류로 시작하고 종료 시 저장한 뒤 새 상태를 만든다."""
    states = []
    new_game = game.GameSession
    path = tmp_path / "highscore.json"
    times = count(0, 100)

    def create_game(*args):
        """실제 GameSession을 만들고 교체 여부를 관찰할 수 있게 한다."""
        state = new_game(*args)
        states.append(state)
        return state

    def finish_first_game():
        """첫 상태에 베기와 놓침을 적용해 게임 오버를 일으킨다."""
        if len(states) == 1 and not states[0].game_over:
            states[0].apply("fruit", sliced=True, now=0)
            for _ in range(3):
                states[0].apply("fruit", sliced=False, now=1)

    monkeypatch.setattr(game, "GameSession", create_game)
    monkeypatch.setattr(game, "_read_mouse_state", lambda: (True, (640, 385)))
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: next(times))
    monkeypatch.setattr(pygame.display, "flip", finish_first_game)

    assert game.run(max_frames=24, mouse_input=True, score_path=str(path)) == 24
    assert len(states) == 2
    assert states[0].game_over
    assert (states[1].score, states[1].lives) == (0, 3)
    assert json.loads(path.read_text(encoding="utf-8"))["score"] == 1


class NoHand:
    """손이 잡히지 않는 가짜 손 입력."""

    def get_position(self):
        """항상 None을 반환한다."""
        return None


def test_click_starts_game_without_hand(monkeypatch, tmp_path):
    """손 입력에서 손이 안 잡혀도 START를 마우스로 클릭하면 바로 시작하고, 빈 곳 클릭은 무시한다."""
    sessions = []
    real = game.GameSession
    start = pygame.Rect(game.BUTTON).center
    events = iter([[pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)] for pos in [(0, 0), start]])
    monkeypatch.setattr(pygame.event, "get", lambda: next(events, []))
    monkeypatch.setattr(game, "GameSession", lambda *args: sessions.append(args) or real(*args))
    game.run(1, score_path=str(tmp_path / "s.json"), position_input=NoHand(), fixed_dt=1 / game.FPS)
    assert sessions == []
    game.run(1, score_path=str(tmp_path / "s.json"), position_input=NoHand(), fixed_dt=1 / game.FPS)
    assert len(sessions) == 1
