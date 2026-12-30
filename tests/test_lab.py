import json
from dataclasses import fields

import mujoco as mj
import numpy as np
import pytest
from PIL import Image

from robot_lab.cli import main
from robot_lab.config import DEFAULT, ROOT, load, scenarios
from robot_lab.controller import PHASES, Observation, Scripted
from robot_lab.evaluation import SIGNS, Evaluator, Window, classify, inside
from robot_lab.rendering import Camera
from robot_lab.report import _pairs, _ratio
from robot_lab.runner import Episode
from robot_lab.simulation import check, forward, prepare, restore


@pytest.fixture
def lab():
    return load(DEFAULT)


def test_geometry():
    eye = np.eye(3)
    R = np.array([[1, -1, 0], [1, 1, 0], [0, 0, 2**0.5]]) / 2**0.5
    corners = SIGNS * [0.012, 0.015, 0.015]
    half = np.array([0.06, 0.05, 0.03])

    def ok(p, r=eye):
        return inside(corners, np.array(p), r, np.zeros(3), eye, half, 0.0001)

    assert ok([0.048, 0, 0.015])
    assert not ok([0.04811, 0, 0])
    assert not ok([0.045, 0, 0], R)
    assert not ok([0, 0, 0.016])
    center = np.array([1.0, 2.0, 3.0])
    assert inside(corners, center + R @ [0.047, 0, 0], R, center, R, half, 0.0001)


@pytest.mark.parametrize("start,expected", [(3500, 4000), (3501, None)])
def test_dwell(start, expected):
    w = Window(500)
    for k in range(4001):
        w.update(k, k >= start or start - 500 <= k < start - 1)
    assert w.first == expected


@pytest.mark.parametrize("M,D", [(True, False), (True, True), (False, False), (False, True)])
def test_synthetic(lab, M, D):
    c, m = lab
    j = Evaluator(c, "nominal", m)
    for k in range(510):
        j.update(
            k,
            PHASES[min(k, 9)],
            np.array(c["park_m"]),
            0.04 if M else 0.02,
            np.zeros(5),
            np.zeros(3) if D else np.ones(3),
            np.eye(3),
            np.zeros(3),
            np.eye(3),
        )
    r = j.result()
    assert (r["M"], r["D"]) == (M, D)
    assert r["classification"] == classify(M, D)
    assert r["motion_timeout"] == (not M) and r["delivery_timeout"] == (not D)
    j.update(510, "hold", np.ones(3), 0, np.ones(5), np.ones(3), np.eye(3), np.zeros(3), np.eye(3))
    assert j.result()["exited_after_verification"] == D
    assert j.result()["D"] == D
    assert _ratio(0, 0) is None


def test_scene(lab):
    c, m = lab
    d = restore(m, prepare(m, 0, 250))
    mj.mj_forward(m, d)
    assert d.qpos[7] == pytest.approx(0.015, abs=0.0001)
    assert d.ncon and all(m.geom("table").id in pair for pair in d.contact.geom)
    site = d.site("interior")
    half = m.site("interior").size
    np.testing.assert_allclose(site.xpos, [0, 0.12, 0.035])
    for name, i, sign in [
        ("west", 0, -1),
        ("east", 0, 1),
        ("north", 1, 1),
        ("south", 1, -1),
        ("floor", 2, -1),
    ]:
        assert d.geom(name).xpos[i] - sign * m.geom(name).size[i] == pytest.approx(
            site.xpos[i] + sign * half[i]
        )
    assert d.geom("west").xpos[2] + m.geom("west").size[2] == pytest.approx(0.065)
    for gap in [0.018, 0.040, 0.060]:
        d.qpos[3:5] = gap / 2
        mj.mj_forward(m, d)
        assert d.geom("left").xpos[0] == pytest.approx(-gap / 2 - 0.004)
        assert d.geom("right").xpos[0] == pytest.approx(gap / 2 + 0.004)
    d.qpos[5] = 0.09
    aux = mj.MjData(m)
    forward(m, d, aux)
    assert aux.geom("block").xpos[0] == 0.09
    with pytest.raises(RuntimeError):
        check(d, 9)


def test_design(lab):
    c, m = lab
    text = scenarios(c, "official")
    assert text == (ROOT / "scenarios/exp001-v1.csv").read_text()
    assert len(set(x[:4] for x in text.splitlines()[1:])) == 100
    assert [f.name for f in fields(Observation)] == [
        "tick",
        "joint_positions",
        "joint_velocities",
        "phase",
    ]
    for name in c["controllers"]:
        p = Scripted(c, name)
        for k in range(0, 4000, 5):
            obs = Observation(k, (), (), p.schedule.phase(k))
            a = p.act(obs)
            assert a == Scripted(c, name).act(obs)
            assert np.all(a.targets_m >= m.actuator_ctrlrange[:, 0]) and np.all(
                a.targets_m <= m.actuator_ctrlrange[:, 1]
            )
    with pytest.raises(ValueError):
        _pairs([dict(scenario="S001", controller="nominal")])


def test_contact(lab):
    c, m = lab
    state = prepare(m, 0, 250)
    ep = Episode(m, c, state, "nominal", "S001", 0)
    r = ep.run()
    assert r["M"] and r["D"] and r["bilateral_lift_ticks"] > 100 and r["lift_peak_m"] > 0.12
    assert 0.023 < r["min_opening_m"] < 0.025
    assert np.isfinite(ep.trace["states"]).all()
    ep2 = Episode(m, c | {"capture_every_steps": 50}, state, "wide", "S001", 0)
    ep2.run()
    np.testing.assert_array_equal(ep.trace["states"][0], ep2.trace["states"][0])


def test_cli(tmp_path):
    root = tmp_path / "test"
    cmd = ["demo", "--no-render", "--out", str(root)]
    assert main(cmd) == 0 and main(cmd) != 0
    assert main(["report", str(root)]) == 0 and not (root / "publication").exists()
    assert json.loads((root / "summary.json").read_text())["totals"]["valid"] == 1
    replay = ["replay", str(root), "--scenario", "S001"]
    assert main(replay) == 0
    path = root / "episodes/S001/nominal/trajectory.npz"
    with np.load(path) as a:
        data = dict(a)
    data["block_pos"][500, 0] += 0.01
    np.savez(path, **data)
    assert main(replay) != 0


def test_rgb(lab, tmp_path):
    c, m = lab
    try:
        cam = Camera(m, c["camera"])
    except Exception as e:
        pytest.skip(f"No RGB backend: {e}")
    try:
        ep = Episode(m, c | {"capture_every_steps": 4000}, prepare(m, 0, 250), "nominal", "S001", 0)
        ep.run(cam, tmp_path / "frames")
        for k in [0, 4000]:
            d = restore(m, ep.trace["states"][k])
            mj.mj_forward(m, d)
            cam.save(d, tmp_path / "reference.png")
            image = np.asarray(Image.open(tmp_path / "frames" / f"{k:06}.png"))
            assert image.shape == (480, 640, 3) and image.std() > 10
            np.testing.assert_array_equal(image, np.asarray(Image.open(tmp_path / "reference.png")))
    finally:
        cam.close()
