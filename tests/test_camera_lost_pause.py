"""손 입력 도중 웹캠이 멈추면 게임을 일시정지하는지, 프레임이 멈추는 가짜 스트림과 고정 dt로 검증한다."""

import os
from types import SimpleNamespace

import numpy as np
import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from finger_slash_game import game  # noqa: E402
from finger_slash_game.camera_pause import CameraPause  # noqa: E402
from finger_slash_game.input_manager import HandInput  # noqa: E402

DT = 1 / game.FPS
LOST = 90  # 30번째 프레임 뒤로 멈추고 1초(60프레임) 뒤에 끊긴 것으로 본다


class FreezingStream:
    """frames개 프레임을 보낸 뒤로는 새 프레임을 보내지 않는 가짜 WebcamStream."""

    def __init__(self, frames):
        """보낼 프레임 수를 받는다."""
        self.frames, self.count, self.stopped = frames, 0, False

    @property
    def frame_id(self):
        """읽을 때마다 늘다가 frames에서 멈춘다."""
        self.count += 1
        return min(self.count, self.frames)

    def read(self):
        """작은 검은 프레임을 돌려준다."""
        return np.zeros((2, 2, 3), np.uint8)

    def stop(self):
        """멈췄다고 기록한다."""
        self.stopped = True


def _play(monkeypatch, tmp_path, frames, clicks=()):
    """START를 누르고 LOST 프레임에 웹캠이 끊기는 손 입력으로 run을 돌린다. clicks는 {프레임: 일시정지 버튼}.

    매 프레임 (일시정지 여부, 점수, 목숨, 경과 시간, 물체 위치)와 GameSession.update 인자를 기록한다.
    """
    now, log, sessions, updates = [0.0], [], [], []
    stream = FreezingStream(30)
    detector = SimpleNamespace(detect=lambda frame: [(0.5, 0.5)] * 21)  # 검지 끝이 늘 화면 가운데
    hand = HandInput(stream, detector, game.WIDTH, game.HEIGHT, stall_timeout=1.0, clock=lambda: now[0])
    pause = CameraPause(lambda camera: None, 0)
    pos = {0: pygame.Rect(game.BUTTON).center, **{f: pygame.Rect(game.PAUSE_BUTTONS[n]).center for f, n in clicks}}

    def record():
        now[0] += DT
        s = sessions[-1]
        log.append((pause.active, s.score, s.lives, s.elapsed, [(o.x, o.y) for o in s.active]))

    real, update = game.GameSession, game.GameSession.update
    monkeypatch.setattr(game, "GameSession", lambda *args: sessions.append(real(*args)) or sessions[-1])
    monkeypatch.setattr(real, "update", lambda self, dt, prev, cur: updates.append((len(log), prev, cur))
                        or update(self, dt, prev, cur))
    monkeypatch.setattr(game, "_read_mouse_state", lambda: (True, (100, 100)))  # 마우스로 바꾸면 누른 채 (100, 100)
    monkeypatch.setattr(pygame.display, "flip", record)
    monkeypatch.setattr(pygame.event, "get", lambda: [pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=pos[len(log)])] if len(log) in pos else [])
    game.run(frames, score_path=str(tmp_path / "s.json"), seed=1, position_input=hand, fixed_dt=DT, pause=pause)
    return log, stream, sessions, updates


def test_stalled_camera_pauses_and_freezes_game(monkeypatch, tmp_path):
    """웹캠이 멈추면 웹캠을 닫고 일시정지하며, 여러 프레임이 지나도 점수·목숨·시간·과일 위치가 그대로다."""
    log, stream, _, _ = _play(monkeypatch, tmp_path, LOST + 60)
    assert not log[LOST - 1][0] and log[LOST][0]
    assert stream.stopped and log[LOST][4]  # 과일이 떠 있는 채로 멈춘다
    assert all(entry == log[LOST] for entry in log[LOST:])


def test_mouse_continues_same_game(monkeypatch, tmp_path):
    """"마우스로 계속"을 누르면 같은 게임이 마우스 입력으로 이어진다."""
    log, _, sessions, updates = _play(monkeypatch, tmp_path, LOST + 40, [(LOST + 20, "mouse")])
    assert not log[LOST + 20][0] and len(sessions) == 1
    assert log[-1][3] > log[LOST][3] and log[LOST + 20][1:3] == log[LOST][1:3]
    assert updates[-1][2] == (100, 100)


def test_resume_does_not_slice_from_lost_position(monkeypatch, tmp_path):
    """다시 시작한 첫 프레임은 이전 위치가 없어 끊기기 전 손 위치와 이어서 베지 않는다."""
    _, _, _, updates = _play(monkeypatch, tmp_path, LOST + 30, [(LOST + 20, "mouse")])
    assert updates[LOST - 2][2] == (game.WIDTH // 2, game.HEIGHT // 2)
    assert updates[LOST - 1] == (LOST + 20, None, (100, 100))
