"""화면 아래가 +y인 픽셀 좌표계에서 과일과 폭탄을 이동시킨다."""

from dataclasses import dataclass
from math import sqrt
from random import Random

GRAVITY = 1000  # px/s²
RADIUS = 40  # px, 폭탄과 종류를 정하지 않은 물체의 반지름
FRUIT_RADII = {"apple": 40, "orange": 50, "watermelon": 60}  # px, 과일 종류별 반지름

@dataclass(eq=False)
class Projectile:
    """활성 목록에서 개별 물체를 식별한다.

    vx, vy는 time_scale이 1일 때의 속도(px/s)이다. time_scale이 크면 같은 궤적을
    그만큼 빨리 지나간다(실제 경과 시간 dt를 dt × time_scale로 계산).
    """

    x: float
    y: float
    vx: float
    vy: float
    kind: str
    radius: float = RADIUS
    sliced: bool = False
    fruit: str | None = None  # 과일 종류(FRUIT_RADII의 키). 폭탄이면 None
    time_scale: float = 1.0  # 궤적을 지나가는 시간 배율. 난이도 speed에서 정함

    def update(self, dt: float) -> None:
        """초기 속도와 중력 1000 px/s²로 dt × time_scale초만큼 위치와 속도를 갱신한다.

        Args:
            dt: 실제 경과 시간(초).
        Returns:
            None.
        Raises:
            없음.
        Examples:
            >>> obj = Projectile(100, 700, 50, -600, "fruit")
            >>> obj.update(0.5)
            >>> obj.y
            525.0
        """
        dt *= self.time_scale
        self.x += self.vx * dt
        self.y += self.vy * dt + 0.5 * GRAVITY * dt**2
        self.vy += GRAVITY * dt

    def has_fallen(self, height: float) -> bool:
        """베이지 않은 물체가 하강하며 화면을 완전히 벗어났는지 판정한다.

        Args:
            height: 화면 높이(px).
        Returns:
            물체 윗부분까지 화면 아래이면 하강 중에만 True.
        Raises:
            없음.
        Examples:
            >>> Projectile(10, 761, 0, 1, "fruit").has_fallen(720)
            True
        """
        return not self.sliced and self.vy > 0 and self.y - self.radius > height

    def slice(self, active: list["Projectile"]) -> bool:
        """처음 베인 물체를 활성 목록에서 제거한다.

        Args:
            active: 각 활성 물체를 한 번씩 담은 목록.
        Returns:
            이번 호출에서 베었으면 True.
        Raises:
            ValueError: 처음 베려는 물체가 목록에 없는 경우.
        Examples:
            >>> obj = Projectile(10, 20, 0, 1, "bomb")
            >>> obj.slice([obj])
            True
        """
        if self.sliced:
            return False
        active.remove(self)
        self.sliced = True
        return True


def launch(
    rng: Random, width: int, height: int, speed: float = 1.0, bomb_chance: float = 0.5
) -> Projectile:
    """화면 바로 아래에서 물체 하나를 화면 가운데 위쪽을 향해 발사한다.

    최고점 높이를 먼저 정한 뒤 그 높이에 닿는 vy를 계산하고, 최고점의 x가
    화면 가운데 근처(가운데 ± 너비 10% × speed, 화면 10~90% 안)가 되도록 vx를 정한다.
    최고점의 x와 시작 높이로 돌아왔을 때의 x(약 2 × 최고점 x - 시작 x)는 모두 화면 안이다.
    time_scale을 speed로 두어, speed가 크면 같은 궤적을 더 빨리 날아간다.
    난수는 bomb_chance 판정, (과일이면) 종류, 시작 x, 최고점 y, 좌우 퍼짐 순서로 뽑는다.

    Args:
        rng: 위치, 속도, 종류를 뽑을 난수 생성기.
        width: 화면 너비(px).
        height: 화면 높이(px).
        speed: 비행 속도 배율(time_scale)이자 좌우 퍼짐에 곱할 배율.
            최고점 높이(화면 위에서 15~40%)는 바꾸지 않고 최고점까지 걸리는 시간을 1/speed로 줄인다.
        bomb_chance: 폭탄이 나올 확률(0~1).
    Returns:
        과일 또는 폭탄 Projectile. 시작 x는 화면 너비의 10~90% 안이다.
    Raises:
        ValueError: speed가 0 이하이거나 bomb_chance가 0~1 밖인 경우.
    Examples:
        >>> obj = launch(Random(7), 1280, 720, bomb_chance=0)
        >>> obj.kind, obj.y - obj.vy**2 / (2 * GRAVITY) < 720 * 0.4 + 1e-6
        ('fruit', True)
    """
    if not (speed > 0 and 0 <= bomb_chance <= 1):
        raise ValueError(f"need speed > 0 and 0 <= bomb_chance <= 1, got {speed=}, {bomb_chance=}")
    kind, fruit = "bomb", None
    if rng.random() >= bomb_chance:
        kind, fruit = "fruit", rng.choice(sorted(FRUIT_RADII))
    radius = FRUIT_RADII[fruit] if fruit else RADIUS
    start_y = height + radius
    x = rng.uniform(0.1 * width, 0.9 * width)
    apex_y = rng.uniform(0.15 * height, 0.4 * height)
    vy = -sqrt(2 * GRAVITY * (start_y - apex_y))
    # 최고점까지 걸리는 시간 동안 목표 x에 닿도록 vx를 정한다: 가운데에서 멀수록 세게 쏜다.
    drift = rng.uniform(-0.1, 0.1) * width * speed
    target_x = min(max(width / 2 + drift, 0.1 * width), 0.9 * width)
    # 내려올 때도 vx가 같아 시작 높이에서 x는 2 * target_x - x이므로, 그 값도 0~width 안에 둔다.
    target_x = min(max(target_x, x / 2), (x + width) / 2)
    vx = (target_x - x) / (-vy / GRAVITY)
    return Projectile(x, start_y, vx, vy, kind, radius, fruit=fruit, time_scale=speed)


def launches(width: int, height: int, seed: int | None = None):
    """호출자가 물체를 요청할 때마다 화면 바로 아래에서 발사한다.

    Args:
        width: 화면 너비(px).
        height: 화면 높이(px).
        seed: 발사 순서를 재현할 난수 시드.
    Yields:
        무작위 수평 위치와 초기 속도를 가진 과일 또는 폭탄.
    Raises:
        없음.
    Examples:
        >>> next(launches(1280, 720, seed=7)).vy < 0
        True
    """
    rng = Random(seed)
    while True:
        yield launch(rng, width, height)
