"""웹캠 없이 가짜 finger_reader_lib 모듈로 main.py의 입력 선택과 손 입력 종료 처리를 테스트한다."""

import sys
import types
from contextlib import ExitStack

import main
from finger_slash_game.settings import Settings, load_settings, save_settings
from finger_slash_game.input_manager import CameraLostError


class FakeStream:
    """start()·stop()과 with 블록만 흉내 내는 가짜 WebcamStream."""

    def __init__(self, fail=False):
        self.fail = fail
        self.stopped = False

    def start(self):
        if self.fail:
            raise RuntimeError("camera 0 could not be opened")
        return self

    def stop(self):
        self.stopped = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _fake_library(monkeypatch, fail_open=False, cameras=(0,)):
    """sys.modules에 cameras 번호만 열리는 가짜 finger_reader_lib를 넣는다."""
    lib = types.SimpleNamespace(WebcamStream=lambda src=0: FakeStream(fail_open or src not in cameras),
                                HandDetector=lambda mode: FakeStream())
    monkeypatch.setitem(sys.modules, "finger_reader_lib", lib)


def test_camera_that_cannot_open_exits_with_message(monkeypatch, capsys):
    """카메라를 열 수 없으면 --input mouse 안내 후 1을 반환하는지 확인한다."""
    _fake_library(monkeypatch, fail_open=True)
    assert main.main(["--input", "hand"]) == 1
    assert "--input mouse" in capsys.readouterr().err


def test_camera_lost_during_game_exits_with_message(monkeypatch, capsys):
    """게임 도중 CameraLostError가 나면 안내 후 1을 반환하는지 확인한다."""
    _fake_library(monkeypatch)

    def lose_camera(**kwargs):
        raise CameraLostError("웹캠 연결이 끊겼습니다")

    monkeypatch.setattr(main, "run", lose_camera)
    assert main.main([]) == 1
    assert "웹캠 연결을 확인하세요" in capsys.readouterr().err


def _capture_run(monkeypatch):
    """main.run 대신 받은 인자만 기록하는 함수를 넣고 그 기록을 돌려준다."""
    calls = []
    monkeypatch.setattr(main, "run", lambda **kwargs: calls.append(kwargs))
    return calls


def test_input_option_beats_saved_setting(monkeypatch):
    """--input mouse는 저장된 hand 설정보다 우선하고, 웹캠 라이브러리를 불러오지 않는다."""
    save_settings(Settings("hand", 0))
    monkeypatch.setitem(sys.modules, "finger_reader_lib", None)  # 불러오면 ImportError
    calls = _capture_run(monkeypatch)
    assert main.main(["--input", "mouse"]) == 0
    assert calls[0]["mouse_input"] is True and "menu" not in calls[0] and "pause" not in calls[0]
    assert load_settings() == Settings("hand", 0)


def test_saved_mouse_setting_starts_without_camera(monkeypatch):
    """저장된 설정이 mouse면 열리는 웹캠 번호만 찾고 손 입력은 열지 않는다."""
    save_settings(Settings("mouse", 2))
    _fake_library(monkeypatch, cameras=(0, 2))
    calls = _capture_run(monkeypatch)
    assert main.main([]) == 0
    menu = calls[0]["menu"]
    assert (menu.mode, menu.hand, menu.cameras, menu.camera) == ("mouse", None, [0, 2], 2)
    assert (calls[0]["pause"].cameras, calls[0]["pause"].camera) == ([0, 2], 2)  # 끊기면 같은 목록에서 고른다


def test_hand_option_passes_pause_with_saved_camera(monkeypatch):
    """--input hand는 웹캠 번호를 미리 찾지 않고, 저장된 번호로 재연결하는 일시정지를 넘긴다."""
    save_settings(Settings("mouse", 1))
    _fake_library(monkeypatch, cameras=(1,))
    calls = _capture_run(monkeypatch)
    assert main.main(["--input", "hand"]) == 0
    pause = calls[0]["pause"]
    assert (pause.camera, pause.cameras, pause.active) == (1, list(range(5)), False)


def test_camera_that_cannot_open_starts_menu_in_mouse_mode(monkeypatch):
    """--input 없이 웹캠을 열 수 없으면 종료하지 않고 마우스 모드로 시작 화면을 연다."""
    _fake_library(monkeypatch, fail_open=True)
    calls = _capture_run(monkeypatch)
    assert main.main([]) == 0
    assert (calls[0]["menu"].mode, calls[0]["menu"].error) == ("mouse", "웹캠을 열 수 없습니다")


def test_menu_opens_saved_camera_number(monkeypatch):
    """시작 화면의 손 입력은 저장된 번호의 웹캠을 연다."""
    save_settings(Settings("hand", 2))
    _fake_library(monkeypatch, cameras=(2,))
    calls = _capture_run(monkeypatch)
    assert main.main([]) == 0
    assert (calls[0]["menu"].mode, calls[0]["menu"].camera) == ("hand", 2)


def test_hand_opener_reuses_detector_and_close_stops_stream(monkeypatch):
    """웹캠을 두 번 열어도 손 검출기는 하나만 만들고, close()는 그 웹캠 스트림만 멈춘다."""
    _fake_library(monkeypatch, cameras=(0, 1))
    with ExitStack() as stack:
        open_hand = main._hand_opener(stack)
        first, second = open_hand(0), open_hand(1)
        assert first._detector is second._detector
        first.close()
        assert first._stream.stopped and not second._stream.stopped
