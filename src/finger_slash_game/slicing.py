"""손끝 좌표를 화면 좌표로 바꾸고 과일을 베었는지 판정하는 함수."""

import numpy as np

# 웹캠 프레임의 각 변에서 잘라 내는 비율. 남은 가운데 영역이 게임 화면 전체에 대응해
# 손이 웹캠 화면 안에 있어도 네 모서리까지 닿는다. 실제 웹캠으로 플레이해 보며 정한 값
FRAME_MARGIN = 0.15


def check_margin(margin: float) -> None:
    """margin이 0 이상 0.5 미만이 아니면 ValueError를 일으킨다."""
    if not 0.0 <= margin < 0.5:
        raise ValueError("margin must be in [0, 0.5)")


def track_fingertip(x: float, y: float, width: int, height: int, margin: float = 0.0) -> tuple[int, int]:
    """Convert normalized fingertip coordinates to screen coordinates.

    The inner rectangle that leaves ``margin`` on every side of the webcam
    frame is stretched to the whole screen. Coordinates outside it are
    clamped to the nearest screen edge pixel, so the result is always
    inside the screen.

    Args:
        x (float): Normalized horizontal coordinate (0 to 1).
        y (float): Normalized vertical coordinate (0 to 1).
        width (int): Game screen width in pixels.
        height (int): Game screen height in pixels.
        margin (float): Fraction cut from each side of the frame
            (0 to less than 0.5). Defaults to 0.0 (whole frame).

    Returns:
        tuple[int, int]: Fingertip position in screen pixels.

    Raises:
        ValueError: If x or y is NaN or infinite, if width or height
            is not positive, or if margin is not in [0, 0.5).

    Examples:
        >>> track_fingertip(0.5, 0.5, 1280, 720)
        (640, 360)
        >>> track_fingertip(1.2, -0.1, 1280, 720)
        (1279, 0)
        >>> track_fingertip(0.15, 0.85, 1280, 720, margin=0.15)
        (0, 719)
    """
    if not (np.isfinite(x) and np.isfinite(y)):
        raise ValueError("x and y must be finite numbers")
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    check_margin(margin)

    # 가운데 영역(margin ~ 1 - margin)을 0~1로 늘린다. 영역 밖은 아래에서 가장자리로 제한
    x = (x - margin) / (1.0 - 2.0 * margin)
    y = (y - margin) / (1.0 - 2.0 * margin)

    # 곱하기 전에 0~1로 제한해 큰 유한 값(예: 1e308)이 inf가 되지 않게 하고,
    # 버림 후 마지막 픽셀(width - 1)로 제한해 x=1.0이 화면 밖으로 나가지 않게 함
    x = min(max(x, 0.0), 1.0)
    y = min(max(y, 0.0), 1.0)
    px = min(int(x * width), width - 1)
    py = min(int(y * height), height - 1)
    return (px, py)


def detect_slice(
    previous: tuple[float, float],
    current: tuple[float, float],
    center: tuple[float, float],
    radius: float,
    min_speed: float,
) -> bool:
    """Determine whether a fingertip movement slices an object.

    Args:
        previous (tuple[float, float]): Previous fingertip position.
        current (tuple[float, float]): Current fingertip position.
        center (tuple[float, float]): Center of the fruit or bomb.
        radius (float): Object collision radius.
        min_speed (float): Minimum fingertip movement per frame.

    Returns:
        bool: True if the movement intersects the object fast enough.

    Raises:
        ValueError: If radius or minimum speed is invalid.

    Examples:
        >>> detect_slice((0, 50), (100, 50), (50, 50), 20, 10)
        True
    """
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("radius must be a positive finite number")
    if not np.isfinite(min_speed) or min_speed < 0:
        raise ValueError("min_speed must be a non-negative finite number")

    start = np.asarray(previous, dtype=float)
    end = np.asarray(current, dtype=float)
    point = np.asarray(center, dtype=float)

    segment = end - start
    length_sq = float(np.dot(segment, segment))
    if np.sqrt(length_sq) < min_speed:
        return False

    # 손이 멈춘 경우(길이 0)는 0으로 나누지 않고 시작점과의 거리로 판정
    if length_sq == 0.0:
        t = 0.0
    else:
        t = float(np.clip(np.dot(point - start, segment) / length_sq, 0.0, 1.0))
    closest = start + t * segment
    return bool(np.linalg.norm(point - closest) < radius)
