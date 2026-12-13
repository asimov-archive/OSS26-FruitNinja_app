"""입력 방식·웹캠 설정의 저장과 불러오기, 깨진 파일 처리를 검증한다."""

import pytest

from finger_slash_game.settings import Settings, default_settings_path, load_settings, save_settings


def test_save_then_load_round_trip(data_dir):
    """기본 경로(사용자 데이터 폴더)에 저장한 설정을 그대로 다시 읽는다."""
    assert save_settings(Settings("mouse", 2)) is True
    assert default_settings_path() == str(data_dir / "settings.json")
    assert load_settings() == Settings("mouse", 2)


def test_missing_file_gives_defaults(tmp_path):
    """파일이 없으면 손 입력, 0번 웹캠을 돌려준다."""
    assert load_settings(str(tmp_path / "none.json")) == Settings("hand", 0)


@pytest.mark.parametrize("text", ["{broken", "[1, 2]", "\xff\xfe", '"hand"', "null"])
def test_corrupt_file_gives_defaults(tmp_path, text):
    """JSON이 깨졌거나 객체가 아니면 기본값을 돌려준다."""
    path = tmp_path / "settings.json"
    path.write_text(text, encoding="latin-1")
    assert load_settings(str(path)) == Settings()


def test_invalid_fields_fall_back_one_by_one(tmp_path):
    """잘못된 항목만 기본값으로 바꾸고 올바른 항목은 유지한다."""
    path = tmp_path / "settings.json"
    path.write_text('{"input": "joystick", "camera": 3}', encoding="utf-8")
    assert load_settings(str(path)) == Settings("hand", 3)
    path.write_text('{"input": "mouse", "camera": -1}', encoding="utf-8")
    assert load_settings(str(path)) == Settings("mouse", 0)
    path.write_text('{"input": "mouse", "camera": true}', encoding="utf-8")
    assert load_settings(str(path)) == Settings("mouse", 0)


def test_unwritable_location_returns_false(tmp_path):
    """폴더 자리에 파일이 있어 저장할 수 없으면 예외 없이 False를 돌려준다."""
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert save_settings(Settings(), str(blocker / "settings.json")) is False
