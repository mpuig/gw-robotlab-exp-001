import argparse
import math
import platform
import shutil
import sys
import tempfile
from pathlib import Path

import mujoco as mj

from .archive import batch, versions
from .config import DEFAULT, load
from .rendering import Camera, view
from .replay import replay
from .report import inspect, report
from .runner import Episode
from .simulation import prepare, restore


def doctor(c, m):
    print(platform.platform(), versions(), "mjpython:", shutil.which("mjpython"))
    print("Viewer: interactive launch required; use mjpython on macOS")
    d = restore(m, prepare(m, 0, 250))
    mj.mj_forward(m, d)
    print("MJCF OK; settled for", d.time, "seconds")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            camera = Camera(m, c["camera"])
            try:
                camera.save(d, Path(tmp) / "frame.png")
            finally:
                camera.close()
        print("RGB OK 640x480")
    except Exception as e:
        print("RGB unavailable:", e, "; use --no-render for diagnostics")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="robot-lab")
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("doctor", "view", "demo", "compare", "replay", "inspect", "report"):
        p = sub.add_parser(cmd)
        if cmd in ("replay", "inspect", "report"):
            p.add_argument("root", type=Path)
        else:
            p.add_argument("--config", type=Path, default=DEFAULT)
        if cmd in ("demo", "view", "replay"):
            p.add_argument("--controller", choices=["nominal", "wide"], default="nominal")
        if cmd in ("demo", "view"):
            p.add_argument("--offset-mm", type=float, default=0.0)
        if cmd in ("view", "replay"):
            p.add_argument("--speed", type=float, default=1.0)
        if cmd in ("demo", "compare", "replay"):
            p.add_argument("--out", type=Path, required=cmd != "replay")
        if cmd in ("demo", "compare"):
            p.add_argument("--no-render", action="store_true")
        if cmd == "compare":
            p.add_argument("--suite", choices=["official", "dev"], default="official")
        if cmd == "replay":
            p.add_argument("--scenario", required=True)
            p.add_argument("--viewer", action="store_true")
    args = parser.parse_args(argv)
    try:
        if hasattr(args, "speed") and not 0 < args.speed < math.inf:
            raise ValueError("invalid speed")
        match args.command:
            case "inspect":
                inspect(args.root)
                import json

                if json.loads((args.root / "manifest.json").read_text())["status"] != "completed":
                    return 1
            case "report":
                report(args.root)
            case "replay":
                replay(args)
            case "doctor":
                doctor(*load(args.config))
            case "view":
                c, m = load(args.config)
                if not -100 <= args.offset_mm <= 100:
                    raise ValueError("invalid offset")
                state = prepare(m, args.offset_mm, round(c["settle_s"] / c["dt_s"]))
                ep = Episode(m, c, state, args.controller, "demo", args.offset_mm)
                view(m, ep.stream, args.speed, c["camera"])
            case _:
                batch(args)
    except Exception as e:
        print(f"{type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0
