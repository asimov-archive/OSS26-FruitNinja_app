"""게임 실행 진입점: python main.py [--input hand|mouse] [--max-frames N]

--input이 없으면 시작 화면에서 입력 방식과 웹캠을 고른다.
"""

import argparse
import sys
from contextlib import ExitStack

from finger_slash_game.camera_pause import CameraPause
from finger_slash_game.game import HEIGHT, WIDTH, run
from finger_slash_game.input_manager import CameraLostError, HandInput
from finger_slash_game.input_menu import MAX_CAMERAS, InputMenu, probe_cameras
from finger_slash_game.settings import load_settings, save_settings


def _can_open(camera):
    """웹캠을 잠깐 열어 보고 닫는다. 열리면 True. 없는 번호에 대한 OpenCV 경고는 출력하지 않는다."""
    import cv2  # 웹캠 경로에서만 불러와 --input mouse는 OpenCV를 불러오지 않는다
    from finger_reader_lib import WebcamStream

    cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
    try:
        WebcamStream(camera).start().stop()
    except RuntimeError:
        return False
    return True


def _hand_opener(stack):
    """웹캠 번호를 받아 HandInput을 여는 함수를 돌려준다. 그 함수는 웹캠을 열 수 없으면 None을 돌려준다.

    스트림과 손 검출기는 stack에 맡겨 끝날 때 닫고, 검출기는 처음 한 번만 만든다.
    """
    detectors = []

    def open_hand(camera):
        # 손 입력일 때만 불러와 마우스 실행·테스트는 MediaPipe 로딩을 기다리지 않는다
        from finger_reader_lib import HandDetector, WebcamStream

        stream = WebcamStream(camera)
        try:
            stream.start()
        except RuntimeError:
            return None
        stack.enter_context(stream)
        if not detectors:
            detectors.append(stack.enter_context(HandDetector(mode="video")))
        return HandInput(stream, detectors[0], WIDTH, HEIGHT)

    return open_hand


def main(argv=None):
    """명령행 옵션을 읽고 게임 루프를 실행한다."""
    parser = argparse.ArgumentParser(description="FingerSlash 실행")
    parser.add_argument(
        "--max-frames", type=int, default=None,
        help="N 프레임 뒤 자동 종료 (CI·테스트용)",
    )
    parser.add_argument(
        "--input", choices=("hand", "mouse"), default=None,
        help="hand: 웹캠 검지 끝, mouse: 왼쪽 마우스 버튼. 주면 시작 화면 선택과 저장된 설정 대신 쓴다",
    )
    args = parser.parse_args(argv)
    if args.input == "mouse":
        run(max_frames=args.max_frames, mouse_input=True)
        return 0
    settings = load_settings()
    with ExitStack() as stack:
        open_hand = _hand_opener(stack)
        if args.input == "hand":  # 시작 화면 선택 없이 손 입력만 쓴다
            hand = open_hand(settings.camera)
            if hand is None:
                print("웹캠을 열 수 없습니다.\n마우스로 하려면 --input mouse로 실행하세요.", file=sys.stderr)
                return 1
            # 미리 번호를 찾지 않아 시작이 느려지지 않는다. 없는 번호는 재연결할 때 안내한다
            options = {"position_input": hand, "pause": CameraPause(open_hand, settings.camera, range(MAX_CAMERAS))}
        else:  # 시작 화면에서 고르고, 고른 값은 다음 실행의 기본값이 된다
            menu = InputMenu(settings, open_hand, save_settings, probe_cameras(_can_open))
            options = {"menu": menu, "pause": CameraPause(open_hand, menu.camera, menu.cameras)}
        try:
            run(max_frames=args.max_frames, **options)
        except CameraLostError as error:  # pause 없이 끊겼을 때만 온다. run이 창을 닫은 뒤 안내하고 끝낸다
            print(f"{error}. 웹캠 연결을 확인하세요.", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
