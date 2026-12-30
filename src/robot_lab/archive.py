"""Freeze inputs before stepping; mark completion only after the last derivative."""

import csv
import hashlib
import json
import platform
import shutil
import subprocess
from datetime import UTC, datetime
from importlib.metadata import version

import numpy as np

from .config import DEFAULT, ROOT, load, scenarios
from .rendering import Camera, backend
from .report import inspect, report
from .runner import Episode, dump
from .simulation import MASK, prepare


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(*args):
    if not shutil.which("git") or not (ROOT / ".git").exists():
        return None
    p = subprocess.run(["git", *args], cwd=ROOT, check=False, capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def versions():
    return {p: version(p) for p in ("mujoco", "numpy", "pillow")} | {
        "python": platform.python_version()
    }


def record(root, m, c, state, initial, row, name, camera):
    sid = row["scenario"]
    path = root / "episodes" / sid / name
    path.mkdir(parents=True)
    ep = Episode(m, c, state, name, sid, float(row["offset_mm"]))
    try:
        r = ep.run(camera, path / "frames")
        np.savez_compressed(path / "trajectory.npz", **ep.trace)
        (path / "events.jsonl").write_text(
            "".join(json.dumps(e, allow_nan=False) + "\n" for e in ep.events)
        )
        last = int(ep.trace["ticks"][-1])
        if camera:
            expected = set(range(0, last, c["capture_every_steps"])) | {last}
            if any(not (path / "frames" / f"{k:06}.png").stat().st_size for k in expected):
                raise RuntimeError("missing frame")
        r.update(
            initial=str(initial.relative_to(root)),
            initial_sha256=sha(initial),
            trajectory="trajectory.npz",
            events="events.jsonl",
            final={
                "png": f"frames/{last:06}.png" if camera else None,
                "state_tick": last,
                "action_tick": int(ep.trace["action_ticks"][-1]),
                "state": ep.trace["states"][-1].tolist(),
            },
        )
        dump(path / "result.json", r)
    except Exception as exc:
        k = getattr(ep, "tick", 0)
        err = {"scenario": sid, "controller": name, "valid": False, "error": str(exc)}
        dump(path / "result.json", err)
        with (path / "events.jsonl").open("a") as f:
            f.write(json.dumps(dict(err, type="anomaly", tick=k, time_s=k * c["dt_s"])) + "\n")
        raise


def batch(args):
    root = args.out
    suite = "demo" if args.command == "demo" else args.suite
    c, m = load(args.config)
    csv_text = scenarios(c, suite, getattr(args, "offset_mm", 0))
    if suite == "official":
        source = ROOT / "scenarios/exp001-v1.csv"
        if source.read_text() != csv_text:
            raise ValueError("scenario manifest differs from seeded design")
        csv_text = source.read_text()
    names = [args.controller] if suite == "demo" else ["nominal", "wide"]
    planned = len(names) * (len(csv_text.splitlines()) - 1)
    if root.exists():
        raise FileExistsError(f"{root} exists; choose a new --out path")
    root.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "run_id": root.name,
        "utc": datetime.now(UTC).isoformat(),
        "protocol": c["protocol_version"],
        "suite": suite,
        "seed": c["seed"],
        "planned": planned,
        "started": 0,
        "valid": 0,
        "status": "running",
        "config": c,
        "render": not args.no_render,
        "official": False,
        "versions": versions(),
        "system": platform.platform(),
        "architecture": platform.machine(),
        "cpu": platform.processor(),
        "backend": backend() if not args.no_render else None,
        "git_revision": git("rev-parse", "HEAD"),
        "git_status": git("status", "--short"),
        "resolution": [640, 480],
    }
    file = root / "manifest.json"
    dump(file, manifest)
    camera = None
    try:
        frozen = root / "frozen"
        frozen.mkdir()
        shutil.copytree(ROOT / "src", frozen / "src", ignore=shutil.ignore_patterns("__pycache__"))
        for f in ["uv.lock", "pyproject.toml"]:
            shutil.copy(ROOT / f, frozen / f)
        shutil.copy(args.config, frozen / "exp001.toml")
        scene = args.config.parent / c["scene"]
        shutil.copy(scene, frozen / "workcell.xml")
        (frozen / "scenarios.csv").write_text(csv_text)
        manifest["sha256"] = {
            str(f.relative_to(frozen)): sha(f) for f in frozen.rglob("*") if f.is_file()
        }
        if suite == "official" and not args.no_render:
            baseline = json.loads((ROOT / "scenarios/freeze.json").read_text())
            if manifest["sha256"] != baseline:
                raise ValueError("frozen inputs changed: use --suite dev or review a new revision")
        dump(file, manifest)
        (root / "initial").mkdir()
        if manifest["render"]:
            if shutil.disk_usage(root).free < planned * 10_000_000:
                raise RuntimeError("insufficient free space")
            camera = Camera(m, c["camera"])
        for row in csv.DictReader((frozen / "scenarios.csv").read_text().splitlines()):
            state = prepare(m, float(row["offset_mm"]), round(c["settle_s"] / c["dt_s"]))
            initial = root / "initial" / (row["scenario"] + ".npz")
            np.savez(
                initial,
                state=state,
                mask=MASK,
                nq=m.nq,
                nv=m.nv,
                nu=m.nu,
                time=state[0],
                size=len(state),
            )
            for name in names:
                manifest["started"] += 1
                record(root, m, c, state, initial, row, name, camera)
                manifest["valid"] += 1
            dump(file, manifest)
            print(row["scenario"], manifest["valid"], "/", planned, flush=True)
        official = (
            suite == "official"
            and planned == 200
            and camera is not None
            and c == load(DEFAULT)[0]
            and sha(scene) == sha(ROOT / "assets/workcell.xml")
        )
        report(root, official=official)
        manifest.update(status="completed", official=official)
    except BaseException as e:
        manifest.update(
            status="partial" if isinstance(e, KeyboardInterrupt) else "invalid", error=str(e)
        )
        raise
    finally:
        dump(file, manifest)
        if camera:
            camera.close()
    inspect(root)
