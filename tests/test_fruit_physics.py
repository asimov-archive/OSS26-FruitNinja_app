from itertools import islice
from random import Random

import pytest

from finger_slash_game.fruit_physics import FRUIT_RADII, GRAVITY, RADIUS, Projectile, launch, launches


@pytest.mark.parametrize("dt, steps", [(0.5, 1), (0.01, 50)])
def test_trajectory(dt, steps):
    obj = Projectile(100, 700, 50, -600, "fruit")
    for _ in range(steps):
        obj.update(dt)
    assert (obj.x, obj.y, obj.vx, obj.vy) == pytest.approx(
        (125, 525, 50, -100), abs=1e-6, rel=0
    )


def test_seeded_launches():
    first = list(islice(launches(1280, 720, seed=7), 20))
    replay = launches(1280, 720, seed=7)
    for obj in first:
        assert vars(obj) == vars(next(replay))
        assert 0 <= obj.x < 1280 and obj.y - obj.radius >= 720
        assert obj.vy < 0 and not obj.has_fallen(720)
    assert {obj.kind for obj in first} == {"fruit", "bomb"}
    for field in ("x", "vx", "vy"):
        assert len({getattr(obj, field) for obj in first}) > 1


@pytest.mark.parametrize("dy, vy, fallen", [(1, -1, False), (1, 0, False),
                                           (0, 1, False), (1, 1, True)])
def test_fall_boundary(dy, vy, fallen):
    y = 720 + RADIUS + dy
    assert Projectile(10, y, 0, vy, "fruit").has_fallen(720) is fallen


def test_slice_removes_only_target_once():
    twin = Projectile(10, 100, 0, 10, "fruit")
    target = Projectile(10, 100, 0, 10, "fruit")
    active = [twin, target]
    assert target.slice(active)
    assert active == [twin]
    assert not target.slice(active)
    target.update(2)
    assert target.y - target.radius > 720
    assert not target.has_fallen(720)
    with pytest.raises(ValueError):
        twin.slice([])
    assert not twin.sliced


def test_launch_bomb_chance_and_speed():
    """같은 시드면 시작 x와 최고점 높이(vy)는 같고, speed는 time_scale과 좌우 퍼짐에 쓰인다."""
    slow = [launch(Random(s), 1280, 720, speed=1, bomb_chance=0) for s in range(50)]
    fast = [launch(Random(s), 1280, 720, speed=1.5, bomb_chance=0) for s in range(50)]
    assert {obj.kind for obj in slow + fast} == {"fruit"}
    assert all(a.x == b.x and a.vy == b.vy for a, b in zip(slow, fast))
    assert any(a.vx != b.vx for a, b in zip(slow, fast))
    assert {a.time_scale for a in slow} == {1} and {b.time_scale for b in fast} == {1.5}


def test_time_scale_plays_same_trajectory_faster():
    fast = Projectile(100, 700, 50, -600, "fruit", time_scale=2)
    normal = Projectile(100, 700, 50, -600, "fruit")
    fast.update(0.25)
    normal.update(0.5)
    assert (fast.x, fast.y, fast.vx, fast.vy) == (normal.x, normal.y, normal.vx, normal.vy)


def _fly(obj, dt=1 / 60):
    """시작 높이로 돌아오기 전까지 프레임마다 (x, y, vy)를 모은다."""
    start_y, points = obj.y, []
    while True:
        obj.update(dt)
        if obj.vy > 0 and obj.y >= start_y:
            return points
        points.append((obj.x, obj.y, obj.vy))


@pytest.mark.parametrize("seed", range(3))
def test_higher_speed_reaches_apex_in_fewer_frames(seed):
    frames = {}
    for speed in (1.0, 1.25, 1.5):
        points = _fly(launch(Random(seed), 1280, 720, speed=speed, bomb_chance=0))
        frames[speed] = next(i for i, (_, _, vy) in enumerate(points) if vy >= 0)
    assert frames[1.0] > frames[1.25] > frames[1.5]
    assert frames[1.5] == pytest.approx(frames[1.0] / 1.5, abs=1)


@pytest.mark.parametrize("speed", [1.0, 1.2, 1.5])
def test_flight_stays_in_apex_band_and_on_screen(speed):
    """여러 시드에서 실제로 날려 봐도 최고점 y는 위 15~40%, x는 화면 안이다."""
    for seed in range(40):
        points = _fly(launch(Random(seed), 1280, 720, speed=speed, bomb_chance=0.3))
        apex_y = min(y for _, y, _ in points)
        assert 720 * 0.15 <= apex_y <= 720 * 0.4 + 1
        assert all(0 <= x <= 1280 for x, _, _ in points)


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("speed", [1.0, 1.5])
def test_launch_apex_is_upper_half_and_on_screen(seed, speed):
    """최고점 y는 화면 위쪽 절반, 최고점의 x는 화면 안이다."""
    rng = Random(seed)
    for _ in range(50):
        obj = launch(rng, 1280, 720, speed=speed, bomb_chance=0.3)
        t_apex = -obj.vy / GRAVITY
        assert obj.y - obj.vy**2 / (2 * GRAVITY) < 720 * 0.5
        assert 0 <= obj.x + obj.vx * t_apex <= 1280


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("speed", [1.0, 1.5])
def test_launch_returns_to_start_height_on_screen(seed, speed):
    """시작 높이로 돌아왔을 때(t = 2 × 최고점 시간)의 x도 화면 안이다."""
    rng = Random(seed)
    for _ in range(50):
        obj = launch(rng, 1280, 720, speed=speed, bomb_chance=0.3)
        assert 0 <= obj.x + obj.vx * 2 * (-obj.vy / GRAVITY) <= 1280


@pytest.mark.parametrize("speed, bomb_chance", [(0, 0.5), (-1, 0.5), (1, -0.1), (1, 1.1)])
def test_launch_rejects_bad_values(speed, bomb_chance):
    with pytest.raises(ValueError):
        launch(Random(7), 1280, 720, speed, bomb_chance)


def test_fruit_radius_matches_its_type_and_apple_is_smallest():
    rng = Random(3)
    fruits = [launch(rng, 1280, 720, bomb_chance=0) for _ in range(60)]
    assert {f.fruit for f in fruits} == set(FRUIT_RADII)
    assert all(f.radius == FRUIT_RADII[f.fruit] and f.y == 720 + f.radius for f in fruits)
    assert FRUIT_RADII["apple"] == 40 < FRUIT_RADII["orange"] < FRUIT_RADII["watermelon"]


def test_bomb_keeps_default_radius():
    bomb = launch(Random(3), 1280, 720, bomb_chance=1)
    assert (bomb.kind, bomb.fruit, bomb.radius) == ("bomb", None, RADIUS)
