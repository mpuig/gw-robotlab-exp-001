# One hour with a Cartesian gripper

Run `uv sync --frozen` from the repository root and work from there. Give each run a new output directory. Before each step, write down what you expect to happen. The numbers below come from development runs. They’re examples, not targets for your changes.

## 0–10 minutes · Read the machine

Open [the workcell](../assets/workcell.xml). The table is fixed in `worldbody`. Each `body` defines a coordinate frame that its children inherit. A `joint` allows relative motion. The `geom` elements define surfaces and contribute mass. The `tcp` site is a measurement point, not a solid part. Look at the actuators. Which joint carries the gripper from the table to the bin?

The orange block has `size=".012 .015 .015"`. Those are **half-extents** in meters, so the block measures 24 × 30 × 30 mm.

```sh
cp assets/workcell.xml assets/practice.xml
cp configs/exp001.toml configs/practice.toml
```

In `configs/practice.toml`, set `scene = "../assets/practice.xml"`. In the copied XML, change `.012` to `.013` on the block only. The measured gap at closure should increase even though the controller still requests 20 mm. Check `min_opening_m` in `episodes/S001/nominal/result.json` under each output directory. The second command uses the original workcell.

```sh
uv run robot-lab demo --config configs/practice.toml --out runs/thicker --no-render
uv run robot-lab compare --suite dev --out runs/lesson --no-render
```

## 10–20 minutes · Compare commands with measurements

Open [controller.py](../src/robot_lab/controller.py) and [simulation.py](../src/robot_lab/simulation.py). Start `./scripts/mac-view.sh --speed 0.25` on macOS or `uv run robot-lab view --speed 0.25` on Linux. Press Space as the fingers close. N advances 2 ms, less than a full control cycle. C switches cameras. R restores the initial state.

Does the block move while the command stays the same? In another terminal, inspect the recorded states:

```sh
uv run python - <<'PY'
import numpy as np
from robot_lab.config import load, DEFAULT
from robot_lab.simulation import restore, ORDER

_, model = load(DEFAULT)
run = np.load('runs/lesson/episodes/S001/nominal/trajectory.npz')
for tick in [600, 700, 800, 801, 805, 1200]:
    state = restore(model, run['states'][tick])
    print(tick, 'qpos', state.qpos[ORDER], 'qvel', state.qvel[ORDER], 'ctrl', state.ctrl)
print('Next command at tick 800:', run['actions'][160])
PY
```

`qpos` gives joint positions, `qvel` gives velocities, and `ctrl` holds the command that led to this state. The recorder saves each state **before** applying any new command at that tick. At tick 800, the next command is `run['actions'][160]`.

The actuator can apply only so much force, and the block resists closure. Set `closed_mm` to 22 in your practice configuration. Repeat the first demo with a fresh output directory and compare the difference between the requested and measured gaps.

## 20–35 minutes · Predict contact

In your practice configuration, restore `scene = "../assets/workcell.xml"` and `closed_mm = 20.0`. Open the [Gravity Works diagram](https://gravityworks.cc/) or draw two lines 20 mm on either side of center. Subtract the block’s half-width of 12 mm. That leaves 8 mm of clearance on each side. A 52 mm opening leaves 14 mm. Neither number tells you where the block will move after contact.

Try offsets of 0, 8, and 16 mm with each opening. For example:

```sh
./scripts/mac-view.sh --controller nominal --offset-mm 16 --speed 0.5
./scripts/mac-view.sh --controller wide --offset-mm 16 --speed 0.5
```

Find S001, S005, and S009 in `runs/lesson`. **The official study uses different scenario IDs for these positions.** Predict whether the fingers will grasp, graze, or push the block. Compare your notes with `bilateral_lift_ticks`, `lift_peak_m`, and `max_tracking_m.descend`.

In the development run, only `wide` delivered at +12 mm (S007). Set `opening_mm = 48.0` for `nominal` in your copy. What happens right at the clearance limit?

## 35–45 minutes · Score a delivery

Open [evaluation.py](../src/robot_lab/evaluation.py) and `runs/lesson/episodes/S001/nominal/events.jsonl`. Reconstruct the sequence starting at `descend`.

In the development run, the evaluator recorded `enter` at tick 2107, `exit` at 2121, and another `enter` at 2132. The block briefly penetrated the simulated bin floor, resetting the timer. Count 500 intervals from the second entry. The evaluator verified delivery at tick 2632, before the gripper finished its return at tick 3059.

Those 500 intervals aren’t 500 photographs. When rendering is enabled, the camera records one frame every 100 ticks. It can miss the entire interruption.

Restore the original settings in your practice configuration, then change only `dwell_s` to 0.5. Predict how much the timestamps for `verified_delivery` and `motion_completed` will shift. Check with a fresh demo using your practice configuration.

## 45–60 minutes · Replay a failure or run a new trial?

Reset your practice configuration again. This time, change only the `nominal` controller’s `opening_mm` to 48.

```sh
uv run robot-lab replay runs/lesson --scenario S007 --controller nominal
uv run robot-lab compare --suite dev --config configs/practice.toml --out runs/variation --no-render
```

Open [replay.py](../src/robot_lab/replay.py). The first command restores the recorded initial state byte for byte and feeds the original commands back into the simulator. It never calls `Scripted.act`. Look for `first_divergent_tick` and the angular error.

The second command lets the modified controller choose its own actions. Compare `pairs.csv` across the two directories, then check the `M` and `D` columns in each `results.csv`. If S007 improved, did another scenario get worse? The fingers now travel farther in the same 0.4 seconds. What changed besides the opening?

Finish by explaining why a perfect replay of a failure **doesn’t** show that a new controller fixed it.
