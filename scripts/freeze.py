"""Run deliberately *before* a new protocol revision. Never overwrite a baseline."""

import json

from robot_lab.archive import sha
from robot_lab.config import DEFAULT, ROOT

paths = {
    "workcell.xml": ROOT / "assets/workcell.xml",
    "exp001.toml": DEFAULT,
    "scenarios.csv": ROOT / "scenarios/exp001-v1.csv",
    "uv.lock": ROOT / "uv.lock",
    "pyproject.toml": ROOT / "pyproject.toml",
}
paths.update({str(f.relative_to(ROOT)): f for f in (ROOT / "src").rglob("*.py")})
with (ROOT / "scenarios/freeze.json").open("x") as f:
    json.dump({name: sha(path) for name, path in paths.items()}, f, indent=2, sort_keys=True)
