"""시작 화면에서 고르는 입력 방식(손/마우스)과 웹캠 번호를 관리한다."""

from collections.abc import Callable, Iterable
from dataclasses import replace

from finger_slash_game.input_manager import PositionInput
from finger_slash_game.settings import Settings

CAMERA_ERROR = "웹캠을 열 수 없습니다"
CAMERA_LOST = "웹캠 연결이 끊겼습니다"
MAX_CAMERAS = 5  # 0번부터 이 개수만큼 웹캠 번호를 확인한다


def probe_cameras(can_open: Callable[[int], bool], limit: int = MAX_CAMERAS) -> list[int]:
    """0번부터 limit개 웹캠 번호 중 열리는 번호만 돌려준다(OpenCV는 장치 이름을 주지 않는다)."""
    return [index for index in range(limit) if can_open(index)]


def next_camera(cameras: list[int], camera: int, step: int) -> int:
    """cameras에서 camera의 step만큼 옆 번호를 돌려준다(끝에서 처음으로 돈다).

    목록이 비면 camera를 그대로, camera가 목록에 없으면 첫 번호를 돌려준다.
    """
    if not cameras:
        return camera
    if camera not in cameras:
        return cameras[0]
    return cameras[(cameras.index(camera) + step) % len(cameras)]


class InputMenu:
    """시작 화면의 입력 방식·웹캠 선택. 손 입력은 처음 고를 때 연다.

    Attributes:
        mode: 현재 입력 방식 "hand" 또는 "mouse".
        hand: 열어 둔 손 입력. 아직 안 열었거나 열지 못했으면 None.
        cameras: ◀▶로 고를 수 있는 웹캠 번호 목록.
        camera: 손 입력에 쓸 웹캠 번호.
        error: 웹캠을 열지 못했을 때 시작 화면에 보여 줄 안내. 없으면 None.
    """

    def __init__(self, settings: Settings, open_hand: Callable[[int], PositionInput | None],
                 save: Callable[[Settings], object], cameras: Iterable[int] = ()) -> None:
        """저장된 설정의 입력 방식을 고른다.

        Args:
            settings: 처음 고를 입력 방식과 웹캠 번호가 든 설정. 저장할 때 나머지 항목은 그대로 둔다.
            open_hand: 웹캠 번호를 받아 손 입력(close() 포함)을 열어 돌려주는 함수. 열 수 없으면 None.
            save: 게임을 시작할 때 고른 설정을 받아 저장하는 함수.
            cameras: 고를 수 있는 웹캠 번호. 저장된 번호가 없으면 첫 번호를 고른다.
        """
        self._settings = settings
        self._open_hand = open_hand
        self._save = save
        self.cameras = list(cameras)
        self.camera = settings.camera
        if self.cameras and self.camera not in self.cameras:
            self.camera = self.cameras[0]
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

    def cycle(self, step: int) -> None:
        """웹캠 목록에서 step만큼 옆 번호로 바꾸고(끝에서 처음으로 돈다) 열어 둔 웹캠은 닫는다.

        번호가 그대로면(웹캠이 하나뿐이면) 열어 둔 웹캠을 그대로 둔다.
        """
        if not self.cameras:
            return
        camera = next_camera(self.cameras, self.camera, step)
        if camera == self.camera:
            return
        self.camera = camera
        if self.hand is not None:
            self.hand.close()
            self.hand = None
        if self.mode == "hand":
            self.select("hand")

    def lose(self, hand) -> None:
        """끊긴 손 입력을 close()로 닫고 마우스로 바꾼 뒤 안내를 남긴다(다시 손을 고르면 새로 연다)."""
        hand.close()
        self.hand, self.mode, self.error = None, "mouse", CAMERA_LOST

    def save(self) -> None:
        """지금 고른 입력 방식과 웹캠 번호를 설정에 넣어 저장한다."""
        self._save(replace(self._settings, input_mode=self.mode, camera=self.camera))
