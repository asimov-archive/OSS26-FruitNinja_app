"""창이나 실제 마우스 없이 마우스 입력을 테스트한다."""

import numpy as np
import pytest

from finger_slash_game.input_manager import FIRST_FRAME_TIMEOUT, STALL_TIMEOUT, CameraLostError, HandInput, MouseInput


def test_pressed_button_returns_screen_position():
    """버튼을 누르는 동안 주입한 픽셀 좌표를 반환하는지 확인한다."""
    mouse = MouseInput(lambda: (True, (100, 200)))
    assert mouse.get_position() == (100, 200)


def test_releasing_button_clears_position():
    """호출할 때마다 상태를 새로 읽고 버튼을 떼면 입력을 지우는지 확인한다."""
    states = iter([(True, (100, 200)), (False, (101, 201))])
    mouse = MouseInput(states.__next__)

    assert mouse.get_position() == (100, 200)
    assert mouse.get_position() is None


class FakeStream:
    """frame_id와 read()만 가진 가짜 웹캠 스트림."""

    def __init__(self):
        self.frame_id = 0
        self.frame = None

    def push(self, frame):
        self.frame = frame
        self.frame_id += 1

    def read(self):
        return self.frame


class FakeDetector:
    """정해 둔 랜드마크를 돌려주고 호출 횟수를 센다."""

    def __init__(self, landmarks):
        self.landmarks = landmarks
        self.calls = 0

    def detect(self, frame):
        self.calls += 1
        return self.landmarks


def test_hand_input_maps_index_tip_to_screen():
    """검지 끝(8번)을 화면 픽셀 좌표로 바꾸고, 손이 사라지면 None인지 확인한다."""
    stream, det = FakeStream(), FakeDetector([(0.0, 0.0)] * 8 + [(0.5, 0.25)] + [(0.0, 0.0)] * 12)
    hand = HandInput(stream, det, 1280, 720)
    assert hand.get_position() is None  # 첫 프레임 전
    stream.push(np.zeros((4, 4, 3), np.uint8))
    assert hand.get_position() == (640, 102)  # FRAME_MARGIN 0.15: y = (0.25 - 0.15) / 0.7 * 720
    assert hand.frame is stream.frame
    det.landmarks = None  # 손이 사라짐
    stream.push(np.zeros((4, 4, 3), np.uint8))
    assert hand.get_position() is None


def test_hand_input_detects_once_per_frame_and_clamps():
    """같은 프레임은 다시 검출하지 않고, 화면 밖 좌표는 화면 끝으로 제한하는지 확인한다."""
    stream, det = FakeStream(), FakeDetector([(1.5, -0.2)] * 21)
    hand = HandInput(stream, det, 100, 50)
    stream.push(np.zeros((4, 4, 3), np.uint8))
    first = hand.get_position()
    assert hand.get_position() == first
    assert det.calls == 1
    assert first == (99, 0)


def _hand_with_clock():
    """기본 STALL_TIMEOUT과 직접 움직이는 시계로 HandInput을 만든다."""
    now = [0.0]
    stream = FakeStream()
    return HandInput(stream, FakeDetector(None), 100, 100, clock=lambda: now[0]), stream, now


def test_first_frame_timeout():
    """첫 프레임은 연 뒤 FIRST_FRAME_TIMEOUT(3초)까지 기다리고(워밍업), 넘으면 CameraLostError다."""
    assert FIRST_FRAME_TIMEOUT == 3.0
    hand, stream, now = _hand_with_clock()
    for t in (0.0, 1.0, 2.9):
        now[0] = t
        assert hand.get_position() is None
    now[0] = 3.1
    with pytest.raises(CameraLostError):
        hand.get_position()


def test_stall_after_first_frame_raises():
    """첫 프레임을 받은 뒤 STALL_TIMEOUT(0.3초)이 넘도록 새 프레임이 없으면 CameraLostError다."""
    assert STALL_TIMEOUT == 0.3
    hand, stream, now = _hand_with_clock()
    now[0] = 1.0
    stream.push(np.zeros((4, 4, 3), np.uint8))
    hand.get_position()
    now[0] = 1.25
    assert hand.get_position() is None
    now[0] = 1.31
    with pytest.raises(CameraLostError):
        hand.get_position()


@pytest.mark.parametrize("gap, lost", [(0.2, False), (0.35, True)])
def test_frame_gap_threshold(gap, lost):
    """프레임 사이 0.2초 공백은 그대로 두고, 0.35초 공백은 끊긴 것으로 본다."""
    hand, stream, now = _hand_with_clock()
    stream.push(np.zeros((4, 4, 3), np.uint8))
    hand.get_position()
    now[0] = gap
    if lost:
        with pytest.raises(CameraLostError):
            hand.get_position()
    else:
        hand.get_position()
        stream.push(np.zeros((4, 4, 3), np.uint8))  # 다음 프레임이 오면 다시 0초부터 잰다
        hand.get_position()
        now[0] = gap * 2
        hand.get_position()


def test_hand_input_wraps_capture_failure():
    """스트림이 RuntimeError를 내면 CameraLostError로 바꿔 알리는지 확인한다."""
    class BrokenStream:
        @property
        def frame_id(self):
            raise RuntimeError("capture thread failed")

    hand = HandInput(BrokenStream(), FakeDetector(None), 100, 100)
    with pytest.raises(CameraLostError):
        hand.get_position()
