"""웹캠 없이 가짜 fruit_ninja 모듈로 main.py의 입력 선택과 손 입력 종료 처리를 테스트한다."""

import sys
import types

import main
from finger_slash_game.settings import Settings, load_settings, save_settings
from finger_slash_game.input_manager import CameraLostError


class FakeStream:
    """start()와 with 블록만 흉내 내는 가짜 WebcamStream."""

    def __init__(self, fail=False):
        self.fail = fail

    def start(self):
        if self.fail:
            raise RuntimeError("camera 0 could not be opened")
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _fake_library(monkeypatch, fail_open=False):
    """sys.modules에 가짜 fruit_ninja를 넣는다."""
    lib = types.SimpleNamespace(WebcamStream=lambda src=0: FakeStream(fail_open), HandDetector=lambda mode: FakeStream())
    monkeypatch.setitem(sys.modules, "fruit_ninja", lib)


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
    monkeypatch.setitem(sys.modules, "fruit_ninja", None)  # 불러오면 ImportError
    calls = _capture_run(monkeypatch)
    assert main.main(["--input", "mouse"]) == 0
    assert calls[0]["mouse_input"] is True and "menu" not in calls[0]
    assert load_settings() == Settings("hand", 0)


def test_saved_mouse_setting_starts_without_camera(monkeypatch):
    """저장된 설정이 mouse면 시작 화면이 마우스로 열리고 웹캠은 열지 않는다."""
    save_settings(Settings("mouse", 0))
    monkeypatch.setitem(sys.modules, "fruit_ninja", None)
    calls = _capture_run(monkeypatch)
    assert main.main([]) == 0
    assert calls[0]["menu"].mode == "mouse" and calls[0]["menu"].hand is None


def test_camera_that_cannot_open_starts_menu_in_mouse_mode(monkeypatch):
    """--input 없이 웹캠을 열 수 없으면 종료하지 않고 마우스 모드로 시작 화면을 연다."""
    _fake_library(monkeypatch, fail_open=True)
    calls = _capture_run(monkeypatch)
    assert main.main([]) == 0
    assert calls[0]["menu"].mode == "mouse"
