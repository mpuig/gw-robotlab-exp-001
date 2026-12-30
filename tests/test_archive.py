import csv
import json

import numpy as np
import pytest

from robot_lab.cli import main
from robot_lab.config import DEFAULT, load
from robot_lab.replay import errors
from robot_lab.report import report


def test_quaternion_double_cover():
    a = {"block_pos": np.zeros((1, 3)), "block_quat": np.array([[1, 0, 0, 0]])}
    b = {**a, "block_quat": -a["block_quat"]}
    assert errors(a, b)[1][0] == 0


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("0.002", "0.003"),
        ("0.021", "21.0"),
        ("0.021", "nan"),
        ("0.021", "inf"),
        ("0.021", '"21mm"'),
        ("0.0001", "0.0001\nunknown = 42"),
        ("1.2,", "1.201,"),
    ],
)
def test_config_rejects(tmp_path, old, new):
    p = tmp_path / "config.toml"
    p.write_text(DEFAULT.read_text().replace(old, new, 1))
    with pytest.raises(ValueError):
        load(p, DEFAULT.parent.parent / "assets/workcell.xml")


def test_partial(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"status": "partial"}))
    with pytest.raises(ValueError):
        report(tmp_path)
    assert not (tmp_path / "publication").exists()


def test_failed_grasp_is_valid(tmp_path):
    out = tmp_path / "miss"
    assert main(["demo", "--out", str(out), "--offset-mm", "16", "--no-render"]) == 0
    (row,) = csv.DictReader((out / "results.csv").read_text().splitlines())
    r = json.loads((out / "episodes/S001/nominal/result.json").read_text())
    assert r["classification"] == row["classification"] == "completed_missed"
    assert r["valid"] and r["delivery_s"] is None and r["motion_timeout"] is False
    assert main(["replay", str(out), "--scenario", "S001"]) == 0
    with (out / "frozen/workcell.xml").open("a") as f:
        f.write(" ")
    assert main(["replay", str(out), "--scenario", "S001"]) != 0
