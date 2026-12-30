"""Validate a recorded command stream without consulting Scripted.act."""

import json
import platform

import mujoco as mj
import numpy as np

from .archive import sha, versions
from .config import load
from .rendering import Camera, view
from .runner import Episode, dump
from .simulation import MASK


def errors(actual, reference):
    pos = np.linalg.norm(actual["block_pos"] - reference["block_pos"], axis=1)
    dots = np.abs((actual["block_quat"] * reference["block_quat"]).sum(axis=1))
    return pos, 2 * np.arccos(np.clip(dots, 0, 1))


def replay(args):
    root = args.root
    frozen = root / "frozen"
    meta = json.loads((root / "manifest.json").read_text())
    if meta["versions"]["mujoco"] != versions()["mujoco"]:
        raise ValueError("MuJoCo version mismatch; restore frozen lockfile")
    if meta["system"] != platform.platform():
        print("Warning: platform changed")
    for f in ("workcell.xml", "exp001.toml"):
        if sha(frozen / f) != meta["sha256"][f]:
            raise ValueError(f"changed {f}")
    c, m = load(frozen / "exp001.toml", frozen / "workcell.xml")
    path = root / "episodes" / args.scenario / args.controller
    r = json.loads((path / "result.json").read_text())
    initial = root / r["initial"]
    if sha(initial) != r["initial_sha256"]:
        raise ValueError("initial state hash mismatch")
    with np.load(initial) as data:
        state = data["state"]
        if data["mask"] != MASK or len(state) != mj.mj_stateSize(m, MASK):
            raise ValueError("state mismatch")
    with np.load(path / "trajectory.npz") as data:
        ref = dict(data)
    n = round(c["deadline_s"] / c["dt_s"])
    ticks = np.arange(0, n, c["control_every_steps"])
    if not np.array_equal(ticks, ref["action_ticks"]) or ref["actions"].shape != (len(ticks), 5):
        raise ValueError("invalid action schedule")
    ep = Episode(m, c, state, args.controller, args.scenario, r["offset_mm"], ref["actions"])
    out = args.out
    if out:
        out.mkdir(parents=True)
    camera = Camera(m, c["camera"]) if out and meta["render"] else None
    try:
        result = ep.run(camera, out / "frames" if out else None)
    finally:
        if camera:
            camera.close()
    pos, angle = errors(ep.trace, ref)
    bad = (
        (pos > c["replay_position_m"]) | (angle > c["replay_angle_rad"]) | ~np.isfinite(pos + angle)
    )
    original = [json.loads(s) for s in (path / "events.jsonl").read_text().splitlines()]
    for a, b in zip(original, ep.events, strict=False):
        if a["type"] != b["type"] or abs(a["tick"] - b["tick"]) > 1:
            bad[min(a["tick"], b["tick"])] = True
    if len(original) != len(ep.events) or any(
        result[k] != r[k] for k in ("M", "D", "classification")
    ):
        bad[-1] = True
    stats = {
        "max_position_m": float(pos.max()),
        "max_angle_rad": float(angle.max()),
        "first_divergent_tick": int(bad.argmax()) if bad.any() else None,
        "classification": result["classification"],
    }
    print(json.dumps(stats, allow_nan=False))
    if out:
        dump(out / "replay.json", stats)
    if bad.any():
        raise ValueError("replay outside tolerance")
    if args.viewer:
        view(m, ep.stream, args.speed, c["camera"])
