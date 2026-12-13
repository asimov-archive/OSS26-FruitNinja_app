"""게임 도중 웹캠이 끊겼을 때 일시정지 화면의 재연결·카메라 변경·마우스 전환 상태를 관리한다."""

from collections.abc import Callable, Iterable

from finger_slash_game.input_manager import PositionInput
from finger_slash_game.input_menu import CAMERA_ERROR, next_camera

CAMERA_LOST = "웹캠 연결이 끊겼습니다"


class CameraPause:
    """웹캠이 끊겨 멈춘 게임의 상태. 웹캠 대신 열기 함수를 받아 가짜로 테스트할 수 있다.

    설정은 저장하지 않는다(저장은 시작 화면에서만 한다).

    Attributes:
        active: 일시정지 중이면 True.
        camera: 재연결할 웹캠 번호.
        cameras: ◀▶로 고를 수 있는 웹캠 번호 목록.
        message: 일시정지 화면에 보여 줄 안내. 일시정지가 아니면 None.
    """

    def __init__(self, open_hand: Callable[[int], PositionInput | None], camera: int,
                 cameras: Iterable[int] = ()) -> None:
        """웹캠 번호를 받아 손 입력을 여는 함수(열 수 없으면 None), 처음 번호, 고를 수 있는 번호를 받는다."""
        self._open_hand = open_hand
        self.camera = camera
        self.cameras = list(cameras)
        self.active = False
        self.message: str | None = None

    def lose(self, hand, camera: int | None = None) -> None:
        """끊긴 손 입력을 close()로 닫고 일시정지한다. camera를 주면 그 번호로 재연결한다."""
        hand.close()
        if camera is not None:
            self.camera = camera
        self.active, self.message = True, CAMERA_LOST

    def cycle(self, step: int) -> None:
        """재연결할 웹캠 번호를 step만큼 옆 번호로 바꾼다. 웹캠은 reconnect() 때 연다."""
        self.camera = next_camera(self.cameras, self.camera, step)

    def reconnect(self) -> PositionInput | None:
        """지금 번호로 새 손 입력을 연다.

        Returns:
            연 손 입력. 이때 일시정지를 푼다. 열 수 없으면 None을 돌려주고 일시정지와 안내를 유지한다.
        """
        hand = self._open_hand(self.camera)
        if hand is None:
            self.message = CAMERA_ERROR
        else:
            self.active, self.message = False, None
        return hand

    def use_mouse(self) -> None:
        """마우스로 이어서 하도록 일시정지를 푼다."""
        self.active, self.message = False, None
