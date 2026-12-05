"""The absolute head pose (I2C target X / Y) follows imu_fusion_x_axis / _y_axis.

Found on the bench 2026-12-04: the hat-mounted cap's config says x = -yaw, y = -roll,
but the firmware ignored those keys and sent +yaw / pitch, so on the badge both
directions were reversed and nodding barely moved Y.
"""
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "source"))
from imu_bno08x import Pointing, _quat_to_euler   # noqa: E402

LEVEL = (0.0, 0.0, 0.0, 1.0)          # (i, j, k, real)
STILL = (0.0, 0.0, 0.0)


def about(axis, deg):
    """Unit quaternion (i, j, k, real) for a rotation of deg about sensor x / y / z."""
    h = math.radians(deg) / 2.0
    v = [0.0, 0.0, 0.0]
    v["xyz".index(axis)] = math.sin(h)
    return (v[0], v[1], v[2], math.cos(h))


def pose(p, quat):
    p.update(STILL, LEVEL, now=0.0)             # first sample sets the zero pose
    _, _, x, y = p.update(STILL, quat, now=0.02)
    return x, y


def test_euler_helper_names():
    yaw, pitch, roll = _quat_to_euler(*about("z", 20))
    assert math.degrees(yaw) == pytest_approx(20)
    yaw, pitch, roll = _quat_to_euler(*about("x", 15))
    assert math.degrees(roll) == pytest_approx(15)


def pytest_approx(v, tol=1e-6):
    class A:
        def __eq__(self, other):
            return abs(other - v) < tol
    return A()


def test_default_is_yaw_and_pitch_as_before():
    p = Pointing()
    x, y = pose(p, about("z", 20))
    assert abs(x - 20) < 1e-6 and abs(y) < 1e-6
    x, y = pose(Pointing(), about("y", 10))
    assert abs(x) < 1e-6 and abs(y - 10) < 1e-6


def test_hat_config_negates_yaw_and_reads_nod_as_roll():
    mk = lambda: Pointing(abs_x_axis="-yaw", abs_y_axis="-roll")
    x, y = pose(mk(), about("z", 20))           # a turn
    assert abs(x + 20) < 1e-6 and abs(y) < 1e-6
    x, y = pose(mk(), about("x", 12))           # a nod, which this mounting reads as roll
    assert abs(x) < 1e-6 and abs(y + 12) < 1e-6
    assert mk().abs_axis_map == "x=-yaw y=-roll"


def test_recenter_includes_roll():
    p = Pointing(abs_x_axis="yaw", abs_y_axis="roll")
    p.update(STILL, about("x", 30), now=0.0)    # zero pose already rolled 30 deg
    _, _, x, y = p.update(STILL, about("x", 40), now=0.02)
    assert abs(y - 10) < 1e-6


def test_bad_axis_falls_back_instead_of_crashing(capsys):
    p = Pointing(abs_x_axis="sideways", abs_y_axis="")
    assert p.abs_axis_map == "x=yaw y=pitch"
    assert "bad fusion axis" in capsys.readouterr().out
