"""시작 화면에서 고른 입력 방식과 웹캠 번호를 사용자 데이터 폴더의 settings.json에 보관한다."""

import json
from dataclasses import dataclass
from pathlib import Path

from finger_slash_game.high_score import _write_atomic, user_data_dir

SETTINGS_FILE_NAME = "settings.json"
INPUT_MODES = ("hand", "mouse")


@dataclass(frozen=True)
class Settings:
    """저장할 설정. input_mode는 "hand" 또는 "mouse", camera는 0 이상의 웹캠 번호."""

    input_mode: str = "hand"
    camera: int = 0


def default_settings_path() -> str:
    """최고 점수와 같은 사용자 데이터 폴더의 settings.json 경로를 돌려준다(폴더는 만들지 않는다)."""
    return str(user_data_dir() / SETTINGS_FILE_NAME)


def load_settings(path: str | None = None) -> Settings:
    """저장된 설정을 읽는다.

    Args:
        path: 설정 파일 경로. None이면 default_settings_path().
    Returns:
        읽은 Settings. 파일이 없거나 깨졌으면 기본값, 항목 하나만 잘못됐으면 그 항목만 기본값.
        예외는 내지 않는다.
    """
    try:
        data = json.loads(Path(path or default_settings_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    mode, camera = data.get("input"), data.get("camera")
    return Settings(
        mode if mode in INPUT_MODES else Settings.input_mode,
        camera if type(camera) is int and camera >= 0 else Settings.camera,
    )


def save_settings(settings: Settings, path: str | None = None) -> bool:
    """설정을 임시 파일에 쓴 뒤 바꿔 넣어 저장한다.

    Args:
        settings: 저장할 설정.
        path: 설정 파일 경로. None이면 default_settings_path()이고 폴더가 없으면 만든다.
    Returns:
        저장에 성공하면 True, 쓰기 오류가 나면 False. 예외는 내지 않는다.
    """
    target = Path(path or default_settings_path())
    record = {"input": settings.input_mode, "camera": settings.camera}
    try:
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        _write_atomic(target, json.dumps(record))
    except OSError:
        return False
    return True
