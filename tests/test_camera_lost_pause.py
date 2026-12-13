"""손 입력 도중 웹캠이 멈추면 게임을 일시정지하는지, 프레임이 멈추는 가짜 스트림과 고정 dt로 검증한다."""

import itertools
import os
from types import SimpleNamespace

import numpy as np
import pygame

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from finger_slash_game import game  # noqa: E402
from finger_slash_game.camera_pause import CameraPause  # noqa: E402
from finger_slash_game.input_menu import CAMERA_ERROR, CAMERA_LOST, InputMenu  # noqa: E402
from finger_slash_game.settings import Settings  # noqa: E402
from finger_slash_game.input_manager import FIRST_FRAME_TIMEOUT, STALL_TIMEOUT, CameraLostError, HandInput  # noqa: E402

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


class GapStream(FreezingStream):
    """start개 프레임을 보낸 뒤 gap 게임 프레임 동안 멈췄다가 다시 보내는 가짜 WebcamStream."""

    def __init__(self, start, gap):
        """멈추기 전 프레임 수와 멈추는 게임 프레임 수를 받는다."""
        super().__init__(None)
        self.start, self.gap, self.id = start, gap, 0

    @property
    def frame_id(self):
        """멈춘 동안에는 늘지 않는다."""
        self.count += 1
        if not self.start < self.count <= self.start + self.gap:
            self.id += 1
        return self.id


def _play(monkeypatch, tmp_path, frames, clicks=(), pause=None, stream=None, stall_timeout=1.0):
    """START를 누르고 LOST 프레임에 웹캠이 끊기는 손 입력으로 run을 돌린다. clicks는 [(프레임, 일시정지 버튼)].

    매 프레임 (일시정지 여부, 점수, 목숨, 경과 시간, 물체 위치)와 GameSession.update 인자를 기록한다.
    """
    now, log, sessions, updates = [0.0], [], [], []
    stream = stream or FreezingStream(30)
    detector = SimpleNamespace(detect=lambda frame: [(0.5, 0.5)] * 21)  # 검지 끝이 늘 화면 가운데
    hand = HandInput(stream, detector, game.WIDTH, game.HEIGHT, stall_timeout=stall_timeout, clock=lambda: now[0])
    pause = pause or CameraPause(lambda camera: None, 0)
    rects = {**game.PAUSE_BUTTONS, **game.CAMERA_BUTTONS}
    pos = {0: pygame.Rect(game.BUTTON).center, **{f: pygame.Rect(rects[n]).center for f, n in clicks}}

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


def test_short_frame_gap_keeps_playing(monkeypatch, tmp_path):
    """웹캠 프레임이 0.2초(12프레임) 끊겼다 이어지면 일시정지하지 않고 게임이 계속된다."""
    log, *_ = _play(monkeypatch, tmp_path, 70, stream=GapStream(30, 12), stall_timeout=STALL_TIMEOUT)
    assert not any(entry[0] for entry in log) and log[-1][3] > log[45][3]


def test_frame_gap_over_timeout_pauses(monkeypatch, tmp_path):
    """웹캠 프레임이 0.35초(21프레임) 끊기면 0.3초쯤에 일시정지하고, 프레임이 다시 와도 멈춰 있다."""
    log, stream, *_ = _play(monkeypatch, tmp_path, 70, stream=GapStream(30, 21), stall_timeout=STALL_TIMEOUT)
    first = next(i for i, entry in enumerate(log) if entry[0])
    assert 29 + 17 <= first <= 29 + 19  # 마지막 새 프레임(29번) 뒤 약 18프레임 = 0.3초
    assert stream.stopped and all(entry == log[first] for entry in log[first:])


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


def test_reconnect_returns_to_hand(monkeypatch, tmp_path):
    """▶로 번호를 바꾼 뒤 재연결하면 그 번호의 새 손 입력으로 같은 게임을 잇는다."""
    opened = []

    def open_hand(camera):  # 연 번호를 기록하고 늘 (200, 200)을 돌려주는 가짜 손 입력
        opened.append(SimpleNamespace(camera=camera, get_position=lambda: (200, 200)))
        return opened[-1]

    clicks = [(LOST + 10, 1), (LOST + 20, "reconnect")]  # ▶ 다음 재연결
    log, _, sessions, updates = _play(monkeypatch, tmp_path, LOST + 40, clicks, CameraPause(open_hand, 0, [0, 1]))
    assert [hand.camera for hand in opened] == [1] and len(sessions) == 1
    assert log[LOST + 19][0] and not log[LOST + 20][0]
    assert updates[-1][2] == (200, 200)


def test_reconnect_to_silent_camera_pauses_again(monkeypatch, tmp_path):
    """재연결한 웹캠이 FIRST_FRAME_TIMEOUT 안에 첫 프레임을 보내지 않으면 다시 일시정지한다."""
    ticks = itertools.count()  # 새 손 입력은 매 프레임 시계를 한 번 읽는다

    def open_hand(camera):  # 열리지만 프레임을 하나도 보내지 않는 웹캠
        return HandInput(FreezingStream(0), None, game.WIDTH, game.HEIGHT, clock=lambda: next(ticks) * DT)

    pause, wait = CameraPause(open_hand, 0), round(FIRST_FRAME_TIMEOUT / DT)
    log, *_ = _play(monkeypatch, tmp_path, LOST + 30 + wait, [(LOST + 20, "reconnect")], pause)
    assert not log[LOST + 20][0] and not log[LOST + 15 + wait][0]  # 첫 프레임을 기다리는 동안은 게임이 돈다
    assert log[-1][0] and pause.message == CAMERA_LOST


def test_reconnect_failure_stays_paused(monkeypatch, tmp_path):
    """재연결에 실패하면 안내를 바꾸고 일시정지를 유지하며 게임은 그대로 멈춰 있다."""
    pause = CameraPause(lambda camera: None, 0)
    log, *_ = _play(monkeypatch, tmp_path, LOST + 40, [(LOST + 20, "reconnect")], pause)
    assert pause.active and pause.message == CAMERA_ERROR
    assert all(entry == log[LOST] for entry in log[LOST:])


def test_quit_ends_loop(monkeypatch, tmp_path):
    """"종료"를 누르면 그 프레임까지 그리고 루프를 끝낸다(main은 정상 종료 0)."""
    log, *_ = _play(monkeypatch, tmp_path, LOST + 60, [(LOST + 10, "quit")])
    assert len(log) == LOST + 11


def test_lost_on_start_screen_switches_menu_to_mouse(tmp_path):
    """시작 화면에서 끊기면 일시정지하지 않고 마우스로 바꾸고 안내한다. 설정은 저장하지 않는다."""
    def lost():  # 읽으면 늘 웹캠이 끊겼다고 알린다
        raise CameraLostError("웹캠 연결이 끊겼습니다")

    saved, closed = [], []
    hand = SimpleNamespace(get_position=lost, close=lambda: closed.append(True))
    menu, pause = InputMenu(Settings("hand", 0), lambda camera: hand, saved.append), CameraPause(print, 0)
    game.run(2, score_path=str(tmp_path / "s.json"), fixed_dt=DT, menu=menu, pause=pause)
    assert (menu.mode, menu.hand, menu.error) == ("mouse", None, CAMERA_LOST)
    assert closed and not pause.active and saved == []


def test_pause_reconnects_camera_chosen_on_start(monkeypatch, tmp_path):
    """시작 화면에서 고른 번호를 시작할 때 일시정지 재연결 번호로 넘긴다."""
    menu, pause = InputMenu(Settings("mouse", 2), print, lambda settings: None, [0, 2]), CameraPause(print, 0)
    monkeypatch.setattr(pygame.event, "get", lambda: [pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=pygame.Rect(game.BUTTON).center)])
    game.run(1, score_path=str(tmp_path / "s.json"), fixed_dt=DT, menu=menu, pause=pause)
    assert pause.camera == 2
