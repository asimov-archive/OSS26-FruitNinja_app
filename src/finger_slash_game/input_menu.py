"""시작 화면에서 고르는 입력 방식(손/마우스)을 관리한다."""

from collections.abc import Callable
from dataclasses import replace

from finger_slash_game.input_manager import PositionInput
from finger_slash_game.settings import Settings

CAMERA_ERROR = "웹캠을 열 수 없습니다"


class InputMenu:
    """시작 화면의 입력 방식 선택. 손 입력은 처음 고를 때 연다.

    Attributes:
        mode: 현재 입력 방식 "hand" 또는 "mouse".
        hand: 열어 둔 손 입력. 아직 안 열었거나 열지 못했으면 None.
        camera: 손 입력에 쓸 웹캠 번호.
        error: 웹캠을 열지 못했을 때 시작 화면에 보여 줄 안내. 없으면 None.
    """

    def __init__(self, settings: Settings, open_hand: Callable[[int], PositionInput | None],
                 save: Callable[[Settings], object]) -> None:
        """저장된 설정의 입력 방식을 고른다.

        Args:
            settings: 처음 고를 입력 방식과 웹캠 번호가 든 설정. 저장할 때 나머지 항목은 그대로 둔다.
            open_hand: 웹캠 번호를 받아 손 입력을 열어 돌려주는 함수. 웹캠을 열 수 없으면 None.
            save: 게임을 시작할 때 고른 설정을 받아 저장하는 함수.
        """
        self._settings = settings
        self._open_hand = open_hand
        self._save = save
        self.camera = settings.camera
        self.hand: PositionInput | None = None
        self.error: str | None = None
        self.mode = "mouse"
        self.select(settings.input_mode)

    def select(self, mode: str) -> None:
        """입력 방식을 바꾼다. 손 입력을 열 수 없으면 안내를 남기고 마우스로 남는다(다음에 고르면 다시 연다)."""
        if mode == "hand" and self.hand is None:
            self.hand = self._open_hand(self.camera)
            self.error = None if self.hand is not None else CAMERA_ERROR
        self.mode = "hand" if mode == "hand" and self.hand is not None else "mouse"

    def save(self) -> None:
        """지금 고른 입력 방식을 설정에 넣어 저장한다."""
        self._save(replace(self._settings, input_mode=self.mode))
