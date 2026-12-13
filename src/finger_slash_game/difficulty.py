"""경과 시간에 따라 발사 간격, 속도 배율, 폭탄 확률을 정한다."""

from typing import NamedTuple

STAGE_SECONDS = 30  # s, 이 시간마다 단계가 1 오름
BASE_INTERVAL = 1.2  # s
INTERVAL_DECAY = 0.9  # 단계마다 발사 간격에 곱함
MIN_INTERVAL = 0.4  # s
SPEED_STEP = 0.1  # 단계마다 속도 배율 증가량
MAX_SPEED = 1.5
BASE_BOMB_CHANCE = 0.15
BOMB_CHANCE_STEP = 0.05  # 단계마다 폭탄 확률 증가량
MAX_BOMB_CHANCE = 0.4


class Difficulty(NamedTuple):
    """한 시점의 난이도. interval은 초, bomb_chance는 0~1 확률이다.

    speed는 물체가 궤적을 지나가는 시간 배율이다. 최고점 높이는 그대로 두고
    같은 궤적을 speed배 빨리 지나가게 하며, 최고점 x의 좌우 퍼짐에도 곱한다.
    """

    interval: float
    speed: float
    bomb_chance: float


def difficulty(elapsed: float) -> Difficulty:
    """경과 시간이 속한 단계(30초마다 1씩 증가, 1부터 시작)의 난이도를 계산한다.

    Args:
        elapsed: 게임 시작 후 경과 시간(초).
    Returns:
        발사 간격(최소 0.4초), 속도 배율(최대 1.5), 폭탄 확률(최대 0.4).
    Raises:
        없음.
    Examples:
        >>> difficulty(0)
        Difficulty(interval=1.2, speed=1.0, bomb_chance=0.15)
        >>> difficulty(600).interval
        0.4
    """
    level = int(elapsed // STAGE_SECONDS)  # 단계 - 1
    return Difficulty(
        interval=max(BASE_INTERVAL * INTERVAL_DECAY**level, MIN_INTERVAL),
        speed=min(1.0 + SPEED_STEP * level, MAX_SPEED),
        bomb_chance=min(BASE_BOMB_CHANCE + BOMB_CHANCE_STEP * level, MAX_BOMB_CHANCE),
    )
