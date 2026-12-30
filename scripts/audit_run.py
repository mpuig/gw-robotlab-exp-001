"""Read-only independent cross-check of EXP-001 v1, including impact transients."""

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def read(path):
    return json.loads(path.read_text())


def table(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(root):
    meta = read(root / "manifest.json")
    summary = read(root / "summary.json")
    assert meta["status"] == "completed" and meta["official"] and summary["official"]
    for path, digest in meta["sha256"].items():
        assert sha(root / "frozen" / path) == digest
    rows = table(root / "results.csv")
    pairs = table(root / "pairs.csv")
    ids = {f"S{k:03d}" for k in range(1, 101)}
    assert len(rows) == 200 and len(pairs) == 100 and {r["scenario"] for r in pairs} == ids
    assert summary["totals"] == dict(planned=200, started=200, valid=200, invalid=0)
    frames = 0
    maximum = 0.0
    verified_floor = 0.0
    longest = 0
    for pair in pairs:
        sid = pair["scenario"]
        initial = root / "initial" / (sid + ".npz")
        assert sha(initial) == pair["initial_sha256"]
        for name in ("nominal", "wide"):
            path = root / "episodes" / sid / name
            r = read(path / "result.json")
            (row,) = [x for x in rows if x["scenario"] == sid and x["controller"] == name]
            assert row["classification"] == pair[name] == r["classification"]
            assert row["initial_sha256"] == r["initial_sha256"] == sha(initial)
            events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
            assert events[-1]["tick"] == 4000 and events[-1]["type"] == "end"
            with np.load(path / "trajectory.npz") as a, np.load(initial) as start:
                states = a["states"]
                assert np.isfinite(states).all() and states.shape[0] == 4001
                np.testing.assert_array_equal(states[0], start["state"])
                np.testing.assert_array_equal(a["action_ticks"], np.arange(0, 4000, 5))
                assert a["actions"].shape == (800, 5)  # 8 seconds at 100 Hz
                # Projection of a rotated box onto each world axis. Independent
                # of the eight-corner implementation. This bin is axis-aligned.
                w, x, y, z = a["block_quat"].T
                matrix = np.array(
                    [
                        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
                    ]
                )
                radius = np.abs(matrix.transpose(2, 0, 1)) @ [0.012, 0.015, 0.015]
                p = a["block_pos"]
                ok = (abs(p - [0, 0.12, 0.035]) + radius <= [0.0601, 0.0501, 0.0301]).all(axis=1)
                np.testing.assert_array_equal(ok, a["inside"])
                elapsed = (
                    np.arange(4001) - np.maximum.accumulate(np.where(ok, -1, np.arange(4001))) - 1
                )
                hits = np.flatnonzero(elapsed >= 500)
                assert bool(hits.size) == r["D"]
                if hits.size:
                    assert hits[0] == round(r["delivery_s"] * 500)
                    depth = 0.005 + radius[:, 2] - p[:, 2]
                    maximum = max(maximum, depth[2000:].max())
                    verified_floor = max(verified_floor, depth[hits[0] - 500 : hits[0] + 1].max())
                    longest = max(longest, int((depth[2000:] > 0.0001).sum()))
            for tick in range(0, 4001, 100):
                with Image.open(path / "frames" / f"{tick:06}.png") as im:
                    assert im.mode == "RGB" and im.size == (640, 480)
                    im.verify()
                frames += 1
    for name, counts in summary["controllers"].items():
        for key, value in counts["cells"].items():
            assert value == sum(p[name] == key for p in pairs)
    print(f"{len(rows)} episodes; {frames} PNGs; independent geometry and duration checks OK")
    print(
        f"Peak floor penetration after release {maximum * 1000:.6f} mm; "
        f"maximum samples over epsilon {longest}; peak in first qualifying windows {verified_floor * 1000:.6f} mm"
    )


if __name__ == "__main__":
    check(Path(sys.argv[1]))
