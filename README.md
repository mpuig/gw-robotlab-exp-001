# Robot Lab · EXP-001

Two simulated grippers finish at exactly the same time. Watch the orange block in [The robot said it was done.](https://gravityworks.cc/research/the-robot-said-it-was-done/)

## Five minutes to a first pick

From this checkout, install [uv](https://docs.astral.sh/uv/), then:

```sh
uv sync --frozen
uv run robot-lab doctor
uv run robot-lab demo --controller nominal --offset-mm 0 --out runs/first-pick
uv run robot-lab inspect runs/first-pick
```

Open `runs/first-pick/report.md` and compare frames 000000, 001200 and 004000 in
`episodes/S001/nominal/frames/`. Each run needs a **new** path. A missed pick is a valid outcome.
The CLI also works as `uv run python -m robot_lab`. Use the editable installation from this
checkout: default assets are resolved relative to the package source. Python 3.12, CPU physics,
no CUDA. All results are local.

[One-hour learning guide](docs/learning-guide.md) · [Technical notes](docs/exp001.md) · [Experiment report](docs/evidence/report.md) · [Paired results](docs/evidence/pairs.csv)

## Watch it move

On macOS the passive viewer needs the main thread provided by mjpython. With uv's standalone
Python on this machine the loader also needs the interpreter library directory.
The wrapper below sets that path only for this process.

```sh
./scripts/mac-view.sh --controller nominal --offset-mm 0
./scripts/mac-view.sh --controller nominal --offset-mm 16 --speed 0.5

# Equivalent Mac module invocation; use this export for viewer replay too.
export DYLD_LIBRARY_PATH="$(uv run python -c 'import sys;print(sys.base_prefix)')/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
uv run mjpython -m robot_lab view --controller wide --offset-mm 12
uv run mjpython scripts/view.py --offset-mm 0
# Linux desktop
uv run robot-lab view --controller nominal --offset-mm 0
```

Space pauses/resumes, N advances 2 ms while paused, R restarts, C switches between
the overview and free camera. Close the window to exit. The final scene stays visible.
The key callback only enqueues keys. A separate display state keeps viewer edits out of
the experiment. Speed changes wall-clock pacing, never the integration step.

## Run, inspect and replay

```sh
uv run robot-lab compare --config configs/exp001.toml --suite dev --out runs/practice --no-render
uv run robot-lab compare --config configs/exp001.toml --out runs/reproduction
uv run robot-lab inspect runs/reproduction
uv run robot-lab replay runs/reproduction --scenario S042 --controller nominal
uv run robot-lab report runs/reproduction
uv run python scripts/audit_run.py runs/reproduction
uv run pytest -q
uv run ruff check .
```

Use `--out runs/replay-42` on replay to save fresh frames and errors separately. With
the Mac export above, `uv run mjpython -m robot_lab replay runs/reproduction --scenario S042 --controller nominal --viewer`
first validates the recording, then plays it. A replay uses archived commands, not a
new policy. Position tolerance is 10 µm, angular tolerance 0.0001 rad (q and −q agree),
event tolerance one tick. Use the same version and platform; do not assume cross-platform
bitwise determinism. A different MuJoCo version is rejected.

Headless RGB still needs a working graphics backend. On Linux try MUJOCO_GL=egl or osmesa
with matching system libraries. If RGB fails, use --no-render in a new directory; this
produces a diagnostic, never an official result. Only a complete frozen rendered run
generates a publication draft. Allow at least 2 GB free. The 41 frames per episode are
observations, not the evaluator's clock.

## How to read the code

1. In assets/workcell.xml the Y bridge carries X, then Z. The wrist origin is the TCP.
   Joint order is Y,X,Z,left,right; actuator order is X,Y,Z,left,right. Opposing slide
   axes mean two positive 12 mm coordinates give a 24 mm opening. Gray rails are visual.
2. config.py loads SI parameters and the stratified design. simulation.py settles once
   per pair, then snapshots mjSTATE_INTEGRATION. After initialization only actuators move
   the mechanism. A free block has no commanded pose.
3. controller.py interpolates the same ten-phase script at 100 Hz. The command at k
   controls the next five 500 Hz intervals. Observations have no object information.
4. runner.py always visits 4,001 states. mj_forward on a scratch data object recomputes
   poses from current qpos. evaluation.py checks eight geom corners on every tick.
   M requires all phases plus 50 elapsed parked intervals, D requires 500 continuous
   inside intervals. Neither stops the other. A held block can count as delivered.
5. archive.py writes the manifest last as completed, only after recording and reporting.
   A killed process may leave running; never treat it as complete. Start a fresh path.
   report.py reads outcomes without simulating. scripts/audit_run.py independently uses
   projected half-widths in the axis-aligned v1 bin to check every state.

### Revisions

Use a sibling TOML inside configs/ and --suite dev to try changes. Do not tune on official
outcomes. The checked-in scenarios/exp001-v1.csv is read back and checked against PCG64.
scenarios/freeze.json pins source, model, config and lock before an official run.
scripts/freeze.py refuses to overwrite it. For a new study preserve this checkout and
results, version the design and freeze a new baseline in a separate revision. To restore
an archived run, put frozen/src, pyproject.toml and uv.lock at the checkout root, workcell.xml
under assets/, exp001.toml under configs/, scenarios.csv at scenarios/exp001-v1.csv,
and the manifest's sha256 object at scenarios/freeze.json. Do not reuse an output path.

### References

MuJoCo 3.17.0 [integration state](https://mujoco.readthedocs.io/en/3.17.0/programming/simulation.html),
[viewer](https://mujoco.readthedocs.io/en/3.17.0/python.html),
[XML](https://mujoco.readthedocs.io/en/3.17.0/XMLreference.html) and
[API](https://mujoco.readthedocs.io/en/3.17.0/APIreference/APIfunctions.html).
See [experiment notes](docs/exp001.md) for calibration and results.
