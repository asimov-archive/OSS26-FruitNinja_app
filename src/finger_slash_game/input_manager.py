"""게임의 위치 입력 인터페이스로 마우스 입력과 손(웹캠) 입력을 제공한다."""

import time
from collections.abc import Callable
from typing import Protocol

from finger_slash_game.slicing import FRAME_MARGIN, track_fingertip

Position = tuple[int, int]
MouseState = tuple[bool, Position]


class PositionInput(Protocol):
    """마우스나 손 입력 소스의 현재 위치를 제공한다."""

    def get_position(self) -> Position | None:
        """화면 픽셀 좌표를 반환하며, 입력이 없으면 None을 반환한다."""
        ...


class MouseInput:
    """왼쪽 버튼을 누르는 동안에만 마우스 위치를 반환한다."""

    def __init__(self, read_state: Callable[[], MouseState]) -> None:
        """왼쪽 버튼 상태와 위치를 반환하는 함수를 받는다."""
        self._read_state = read_state

    def get_position(self) -> Position | None:
        """최신 마우스 상태를 읽고 입력이 있으면 위치를 반환한다."""
        pressed, position = self._read_state()
        return position if pressed else None


INDEX_TIP = 8  # MediaPipe Hand Landmarker의 검지 끝 번호
STALL_TIMEOUT = 3.0  # 이 시간(초) 동안 새 프레임이 없으면 웹캠이 끊긴 것으로 본다


class CameraLostError(Exception):
    """게임 도중 웹캠이 끊기거나 새 프레임을 보내지 않을 때 발생한다."""


class HandInput:
    """웹캠 프레임에서 검지 끝을 찾아 화면 픽셀 좌표로 반환한다.

    FingerReader 라이브러리(fruit_ninja)의 WebcamStream·HandDetector처럼
    ``frame_id``·``read()``를 가진 스트림과 ``detect(frame)``을 가진 검출기를 받는다.
    새 프레임이 들어왔을 때만 검출하고, 그 사이에는 직전 결과를 그대로 반환한다.

    Attributes:
        frame: 마지막으로 검출한 RGB 프레임. 아직 없으면 None. 배경 그리기에 쓴다.
    """

    def __init__(self, stream, detector, width: int, height: int, *,
                 stall_timeout: float = STALL_TIMEOUT, clock: Callable[[], float] = time.monotonic) -> None:
        """스트림, 검출기, 화면 크기(픽셀), 끊김 판정 시간(초)과 시계 함수를 받는다."""
        self._stream = stream
        self._detector = detector
        self._size = (width, height)
        self._last_id = 0
        self._position: Position | None = None
        self.frame = None
        self._stall_timeout = stall_timeout
        self._clock = clock
        self._last_time = clock()  # 첫 프레임도 이 시간 안에 들어와야 한다

    def get_position(self) -> Position | None:
        """새 프레임이면 검지 끝을 검출해 화면 좌표로 바꾸고, 손이 없으면 None을 반환한다.

        웹캠 프레임 가장자리 FRAME_MARGIN만큼을 뺀 가운데 영역이 화면 전체에 대응한다.

        Raises:
            CameraLostError: 웹캠 스레드가 실패했거나 stall_timeout 동안 새 프레임이 없을 때.
        """
        try:
            frame_id = self._stream.frame_id  # read()보다 먼저 읽어야 프레임을 건너뛰지 않는다
            if frame_id == self._last_id:
                if self._clock() - self._last_time > self._stall_timeout:
                    raise CameraLostError("웹캠에서 새 프레임이 들어오지 않습니다")
                return self._position
            self.frame = self._stream.read()
        except RuntimeError as error:  # 라이브러리가 캡처 스레드 실패를 알린다
            raise CameraLostError("웹캠 연결이 끊겼습니다") from error
        self._last_id = frame_id
        self._last_time = self._clock()
        landmarks = None if self.frame is None else self._detector.detect(self.frame)
        if landmarks is None:
            self._position = None
        else:
            x, y = landmarks[INDEX_TIP]
            self._position = track_fingertip(x, y, *self._size, margin=FRAME_MARGIN)
        return self._position

    def close(self) -> None:
        """읽던 웹캠 스트림을 멈춘다(시작 화면에서 다른 웹캠으로 바꿀 때)."""
        self._stream.stop()
