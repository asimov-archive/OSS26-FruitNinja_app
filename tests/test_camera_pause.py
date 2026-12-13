"""웹캠이 끊겼을 때의 일시정지 상태(CameraPause)와 웹캠 번호 순환(next_camera)을 검증한다."""

from finger_slash_game.camera_pause import CAMERA_LOST, CameraPause
from finger_slash_game.input_menu import CAMERA_ERROR, next_camera


class FakeHand:
    """연 웹캠 번호와 닫혔는지를 기록하는 가짜 손 입력."""

    def __init__(self, camera=0):
        """연 웹캠 번호를 기록한다."""
        self.camera, self.closed = camera, False

    def close(self):
        """닫혔다고 기록한다."""
        self.closed = True


def test_next_camera_wraps_and_handles_missing():
    """끝에서 처음으로 돌고, 목록에 없는 번호는 첫 번호로, 빈 목록이면 그대로 둔다."""
    assert next_camera([0, 2, 3], 3, 1) == 0
    assert next_camera([0, 2, 3], 0, -1) == 3
    assert next_camera([0, 2], 5, 1) == 0
    assert next_camera([], 4, 1) == 4


def test_lose_closes_hand_and_pauses():
    """끊긴 손 입력을 닫고, 준 번호로 재연결하도록 일시정지한다."""
    pause, hand = CameraPause(FakeHand, 0, [0, 1]), FakeHand()
    pause.lose(hand, camera=1)
    assert hand.closed
    assert (pause.active, pause.message, pause.camera) == (True, CAMERA_LOST, 1)


def test_reconnect_failure_keeps_pause():
    """새 웹캠을 열 수 없으면 None을 돌려주고 일시정지와 안내를 유지한다."""
    opened = []
    pause = CameraPause(lambda camera: opened.append(camera), 2)
    pause.lose(FakeHand())
    assert pause.reconnect() is None
    assert (pause.active, pause.message, opened) == (True, CAMERA_ERROR, [2])


def test_cycle_then_reconnect_opens_new_camera():
    """◀▶로 바꾼 번호로 새 손 입력을 열고 일시정지를 푼다. 바꾸는 동안에는 열지 않는다."""
    opened = []
    pause = CameraPause(lambda camera: opened.append(FakeHand(camera)) or opened[-1], 0, [0, 1, 2])
    pause.lose(FakeHand())
    pause.cycle(-1)
    assert opened == []
    hand = pause.reconnect()
    assert hand.camera == 2 and (pause.active, pause.message) == (False, None)


def test_use_mouse_unpauses_without_opening():
    """마우스로 계속하면 웹캠을 열지 않고 일시정지를 푼다."""
    opened = []
    pause = CameraPause(opened.append, 0)
    pause.lose(FakeHand())
    pause.use_mouse()
    assert (pause.active, pause.message, opened) == (False, None, [])
