"""Derive EXP-001 statistics and figures from archived evidence, never from simulation."""

import csv
import json
import shlex
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

POLICIES = ("nominal", "wide")
SYMBOLS = {
    "completed_delivered": ("circle", "#08736b"),
    "completed_missed": ("cross", "#b53a13"),
    "incomplete_delivered": ("triangle", "#334aba"),
    "incomplete_missed": ("square", "#434654"),
}
DISAGREEMENTS = ("completed_missed", "incomplete_delivered")
RESULT_FIELDS = (
    "scenario",
    "controller",
    "offset_mm",
    "initial_sha256",
    "valid",
    "M",
    "D",
    "motion_s",
    "delivery_s",
    "classification",
    "motion_timeout",
    "delivery_timeout",
    "inside_at_deadline",
    "exited_after_verification",
)


def _read(root: Path):
    manifest = json.loads((root / "manifest.json").read_text())
    rows = [json.loads(p.read_text()) for p in sorted(root.glob("episodes/*/*/result.json"))]
    return manifest, rows


def _totals(planned, rows):
    valid = sum(row["valid"] for row in rows)
    return {"planned": planned, "started": len(rows), "valid": valid, "invalid": len(rows) - valid}


def _ratio(count, n):
    return count / n if n else None


def _times(seconds):
    if not seconds:
        return {"n": 0, "median_s": None, "p95_s": None}
    median, p95 = np.percentile(seconds, [50, 95], method="linear")
    return {"n": len(seconds), "median_s": float(median), "p95_s": float(p95)}


def _controller(planned, rows):
    valid = [r for r in rows if r["valid"]]
    n = len(valid)
    cells = Counter(r["classification"] for r in valid)
    motion = sum(r["M"] for r in valid)
    delivery = sum(r["D"] for r in valid)
    xor = sum(cells[k] for k in DISAGREEMENTS)
    return {
        **_totals(planned, rows),
        "cells": {k: cells[k] for k in SYMBOLS},
        "motion": motion,
        "motion_rate": _ratio(motion, n),
        "delivery": delivery,
        "delivery_rate": _ratio(delivery, n),
        "miss_given_motion": _ratio(cells["completed_missed"], motion),
        "completed_missed_rate": _ratio(cells["completed_missed"], n),
        "incomplete_delivered_rate": _ratio(cells["incomplete_delivered"], n),
        "xor": xor,
        "xor_rate": _ratio(xor, n),
        "motion_timeout": sum(r["motion_timeout"] for r in valid),
        "delivery_timeout": sum(r["delivery_timeout"] for r in valid),
        "both_timeouts": sum(r["motion_timeout"] and r["delivery_timeout"] for r in valid),
        "inside_at_deadline": sum(r["inside_at_deadline"] for r in valid),
        "exited_after_verification": sum(r["exited_after_verification"] for r in valid),
        "delivery_time": _times([r["delivery_s"] for r in valid if r["D"]]),
    }


def _pairs(rows):
    by_id = defaultdict(dict)
    for r in rows:
        group = by_id[r["scenario"]]
        if r["controller"] not in POLICIES or r["controller"] in group:
            raise ValueError(f"Unexpected or duplicate controller for {r['scenario']}")
        group[r["controller"]] = r
    pairs = []
    for scenario, group in by_id.items():
        if group.keys() != set(POLICIES):
            raise ValueError(f"Incomplete pair: {scenario}")
        a, b = (group[name] for name in POLICIES)
        if a["initial_sha256"] != b["initial_sha256"] or a["offset_mm"] != b["offset_mm"]:
            raise ValueError(f"Initial state mismatch: {scenario}")
        outcome = ("neither", "wide_only", "nominal_only", "both")[2 * a["D"] + b["D"]]
        pairs.append(
            {
                "scenario": scenario,
                "offset_mm": a["offset_mm"],
                "initial_sha256": a["initial_sha256"],
                "nominal": a["classification"],
                "wide": b["classification"],
                "delivery": outcome,
                "nominal_delivery_s": a["delivery_s"],
                "wide_delivery_s": b["delivery_s"],
                "delta_s": b["delivery_s"] - a["delivery_s"] if outcome == "both" else None,
            }
        )
    return pairs


def _paired(pairs):
    counts = Counter(p["delivery"] for p in pairs)
    shared = [p for p in pairs if p["delivery"] == "both"]
    return {
        "n": len(pairs),
        **{key: counts[key] for key in ("both", "nominal_only", "wide_only", "neither")},
        "delta_pp": 100 * (counts["wide_only"] - counts["nominal_only"]) / len(pairs),
        "gained": [p["scenario"] for p in pairs if p["delivery"] == "wide_only"],
        "lost": [p["scenario"] for p in pairs if p["delivery"] == "nominal_only"],
        "nominal_time": _times([p["nominal_delivery_s"] for p in shared]),
        "wide_time": _times([p["wide_delivery_s"] for p in shared]),
        "delta_time": _times([p["delta_s"] for p in shared]),
    }


def _examples(rows):
    first = {}
    for r in rows:
        if r["valid"] and r["classification"] in DISAGREEMENTS:
            first.setdefault((r["classification"], r["controller"]), r)
    return list(first.values())


def _fraction(k, n):
    return f"{k}/{n} ({k / n:.1%})" if n else f"{k}/{n} (N/A)"


def _primary(data):
    return _fraction(data["cells"]["completed_missed"], data["motion"])


def inspect(root: Path):
    manifest, rows = _read(root)
    totals = _totals(manifest["planned"], rows)
    print(
        f"{manifest['run_id']} | {manifest['suite']} | {manifest['status']} | "
        f"official={manifest['official']} | render={manifest['render']}"
    )
    print(" ".join(f"{k}={v}" for k, v in totals.items()))
    for name in POLICIES:
        selected = [r for r in rows if r["controller"] == name]
        if selected:
            data = _controller(len(selected), selected)
            print(
                f"{name}: M={data['motion']}/{data['valid']} D={data['delivery']}/{data['valid']} "
                f"misses among completed motions={_primary(data)}; cells={data['cells']}"
            )
    for r in _examples(rows):
        print(
            f"{r['classification']}: robot-lab replay {shlex.quote(str(root))} "
            f"--scenario {r['scenario']} --controller {r['controller']}"
        )
    if (
        manifest["status"] != "completed"
        or totals["valid"] != totals["planned"]
        or totals["invalid"]
    ):
        raise ValueError("Run is incomplete or invalid; inspect manifest and episode logs")


def _chart(path, rows, names):
    # Stack close offsets vertically rather than hiding overlapping outcomes.
    limit = max(20, max(abs(r["offset_mm"]) for r in rows))

    def x(mm):
        return 610 + mm * 480 / limit

    elements = []
    y = 56
    for name in names:
        lanes = []
        elements.append(f'<text x="16" y="{y + 5}">{name}</text>')
        for row in sorted(rows, key=lambda r: r["offset_mm"]):
            if row["controller"] != name:
                continue
            pos = x(row["offset_mm"])
            lane = next((i for i, last in enumerate(lanes) if pos - last >= 12), len(lanes))
            if lane == len(lanes):
                lanes.append(pos)
            lanes[lane] = pos
            shape, color = SYMBOLS[row["classification"]]
            elements.append(
                f'<use href="#{shape}" x="{pos:.3f}" y="{y + 14 * lane}" color="{color}"/>'
            )
        y += len(lanes) * 14 + 32
    guides = []
    for mm in sorted({-limit, -14, -8, 0, 8, 14, limit}):
        pos = x(mm)
        color = "#818ca0" if abs(mm) in (8, 14) else "#dde1eb"
        guides.append(
            f'<path d="M{pos} 32 V{y - 16}" stroke="{color}" stroke-dasharray="4 3"/>'
            f'<text x="{pos}" y="22" text-anchor="middle">{mm:g}</text>'
        )
    for i, (label, (shape, color)) in enumerate(SYMBOLS.items()):
        pos = 24 + i * 276
        elements.append(
            f'<use href="#{shape}" x="{pos}" y="{y + 40}" color="{color}"/>'
            f'<text x="{pos + 14}" y="{y + 45}">{label}</text>'
        )
    path.write_text(f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 {y + 70}"
        font-family="sans-serif" font-size="16" fill="#192941" role="img">
<title>Motion and delivery by controller and initial lateral offset (mm)</title>
<rect width="100%" height="100%" fill="white"/>
<defs>
  <circle id="circle" r="5" fill="currentColor"/>
  <path id="cross" d="M-4 -4 L4 4 M4 -4 L-4 4" stroke="currentColor" stroke-width="3"/>
  <path id="triangle" d="M0 -6 L5 4 H-5 Z" fill="currentColor"/>
  <rect id="square" x="-4" y="-4" width="8" height="8" fill="currentColor"/>
</defs>
<text x="16" y="22">Offset (mm)</text>
{"".join(guides)}{"".join(elements)}
</svg>\n""")


def _montage(root, examples, config):
    tick = round(config["deadline_s"] / config["dt_s"])
    canvas = Image.new("RGB", (640, 512 * len(examples)), "#192941")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=18)
    for i, r in enumerate(examples):
        label = f"{r['scenario']} | {r['controller']} | {r['classification']} | tick {tick}"
        draw.text((10, 512 * i + 4), label, font=font, fill="white")
        episode = root / "episodes" / r["scenario"] / r["controller"]
        with Image.open(episode / "frames" / f"{tick:06}.png") as image:
            canvas.paste(image, (0, 512 * i + 32))
    canvas.save(root / "figures/disagreements.png")


def _table(headers, rows):
    def line(items):
        return "| " + " | ".join(map(str, items)) + " |"

    return "\n".join([line(headers), line(["---"] * len(headers)), *map(line, rows)])


def _seconds(value):
    return "N/A" if value is None else f"{value:.5g}"


def _markdown(summary, config, rows, examples, publication=False):
    controllers = summary["controllers"]
    paired = summary["paired"]
    totals = summary["totals"]
    prefix = "../" if publication else ""
    label = "Official comparison" if summary["official"] else "Diagnostic only"
    blocks = [
        "# EXP-001 · Motion completion and verified delivery",
        f"**{label}** · {summary['suite']} suite · rendering: {summary['render']}",
        "## How often does a controller finish its motion while the object misses the target?",
        _table(
            ["Controller", "Misses among completed motions", "M / N", "D / N"],
            [
                [
                    name,
                    _primary(d),
                    _fraction(d["motion"], d["valid"]),
                    _fraction(d["delivery"], d["valid"]),
                ]
                for name, d in controllers.items()
            ],
        ),
        "## Method",
    ]
    openings = ", ".join(
        f"{name}: {config['controllers'][name]['opening_mm']:g} mm" for name in controllers
    )
    method = (
        f"A simulated Cartesian gripper attempts one transfer per episode ({openings}). "
        f"The script runs to {config['deadline_s']:g} s. M requires hold and measured "
        f"parking within position, opening and velocity tolerances for {config['motion_dwell_s']:g} s. "
        f"D requires all eight block corners inside the bin for {config['dwell_s']:g} s "
        f"continuously (tolerance {1000 * config['geometry_epsilon_m']:g} mm), evaluated every "
        f"{config['dt_s']:g} s. D stays true after verification, even after an exit."
    )
    if paired:
        method += (
            " Only the lateral starting offset varies across scenarios. Both controllers "
            "start from the same settled state per ID and differ in opening targets."
        )
    if summary["official"]:
        method += (
            f" One offset was sampled in each of 100 equal strata in "
            f"[{config['offset_min_mm']:g}, {config['offset_max_mm']:g}) mm "
            f"(PCG64 seed {config['seed']})."
        )
    blocks.extend(
        [
            method,
            "## Counts and disagreements",
            "N counts valid episodes per controller. Cells use (M, D).",
            _table(
                ["Controller", "Planned", "Started", "Valid", "Invalid"],
                [
                    [name, d["planned"], d["started"], d["valid"], d["invalid"]]
                    for name, d in [("Total", totals), *controllers.items()]
                ],
            ),
            _table(
                ["Controller", *SYMBOLS],
                [[name, *d["cells"].values()] for name, d in controllers.items()],
            ),
            _table(
                ["Controller", "(1, 0) / N", "(0, 1) / N", "XOR / N"],
                [
                    [
                        name,
                        *[_fraction(d["cells"][k], d["valid"]) for k in DISAGREEMENTS],
                        _fraction(d["xor"], d["valid"]),
                    ]
                    for name, d in controllers.items()
                ],
            ),
            "Timeouts overlap the cells; they are not additional outcomes.",
            _table(
                [
                    "Controller",
                    "Motion timeout",
                    "Delivery timeout",
                    "Both",
                    "Inside at deadline",
                    "Exited after verification",
                ],
                [
                    [
                        name,
                        d["motion_timeout"],
                        d["delivery_timeout"],
                        d["both_timeouts"],
                        d["inside_at_deadline"],
                        d["exited_after_verification"],
                    ]
                    for name, d in controllers.items()
                ],
            ),
            "## Time to first verified delivery",
            (
                "Delivered episodes only. Quantiles interpolate linearly between adjacent sorted times "
                "at zero-based rank (n − 1) × q. No time is imputed for a miss."
            ),
            _table(
                ["Controller", "n", "Median (s)", "p95 (s)"],
                [
                    [name, t["n"], _seconds(t["median_s"]), _seconds(t["p95_s"])]
                    for name, d in controllers.items()
                    for t in [d["delivery_time"]]
                ],
            ),
        ]
    )
    if paired:
        blocks.extend(
            [
                "## Paired delivery",
                _table(
                    ["Pairs", "Both", "Nominal only", "Wide only", "Neither"],
                    [[paired[k] for k in ("n", "both", "nominal_only", "wide_only", "neither")]],
                ),
                (
                    f"Wide minus nominal: **{paired['delta_pp']:+.2f} percentage points**. "
                    f"Gained: {', '.join(paired['gained']) or 'none'}. Lost: {', '.join(paired['lost']) or 'none'}."
                ),
                "Times below use only IDs delivered by both; differences are computed within each pair.",
                _table(
                    ["Measure", "n", "Median (s)", "p95 (s)"],
                    [
                        [name, t["n"], _seconds(t["median_s"]), _seconds(t["p95_s"])]
                        for name, t in [
                            ("Nominal", paired["nominal_time"]),
                            ("Wide", paired["wide_time"]),
                            ("Wide − nominal", paired["delta_time"]),
                        ]
                    ],
                ),
            ]
        )
    blocks.append("## Examples")
    if not examples:
        blocks.append(
            "No disagreements were observed: M and D matched in every valid episode. "
            "This does not establish equivalence. Test a wider offset range in a separate, "
            "predeclared follow-up without changing this run."
        )
    for r in examples or rows[:1]:
        blocks.append(
            f"- {r['scenario']}, {r['controller']}, {r['offset_mm']:+.9f} mm: "
            f"{r['classification']} (M={int(r['M'])}, D={int(r['D'])})."
        )
    figures = ["offset-outcomes.svg"]
    if examples and summary["render"]:
        figures.append("disagreements.png")
        blocks.append(
            f"![Deadline frames for the disagreement examples]({prefix}figures/disagreements.png)"
        )
    blocks.extend(
        [
            "## Outcomes by offset",
            f"![Outcome symbols by lateral offset and controller]({prefix}figures/offset-outcomes.svg)",
            (
                "Vertical guides at ±8 and ±14 mm show static clearances for a 24 mm block with "
                "40 and 52 mm openings, not dynamic predictions. Nearby symbols stack vertically."
            ),
            _table(
                ["ID", "Offset (mm)", "Controller", "Outcome"],
                [
                    [r["scenario"], f"{r['offset_mm']:.9f}", r["controller"], r["classification"]]
                    for r in sorted(rows, key=lambda r: r["offset_mm"])
                ],
            ),
            "## Limitations",
            (
                "This deterministic simulation characterizes only the tested cases, not physical reliability "
                "or factory performance. A held block can satisfy the geometric test. Different openings can "
                "also change finger speed and contacts; a difference in rates does not isolate a physical cause."
            ),
        ]
    )
    if publication:
        blocks.insert(0, "---\nvisibility: draft\n---")
        blocks.extend(
            [
                "## Reproduce",
                "Use the frozen revision, configuration, model, scenario CSV and lockfile. From the lab root:",
                (
                    "```sh\nuv sync --frozen\nuv run robot-lab compare --config configs/exp001.toml --out runs/reproduction\n"
                    "uv run robot-lab inspect runs/reproduction\n```"
                ),
                "## Artifacts to copy after human review",
                "\n".join(
                    f"- `{item}`"
                    for item in [
                        "publication/exp001-draft.md",
                        *(f"figures/{f}" for f in figures),
                        "results.csv",
                        "pairs.csv",
                        "summary.json",
                    ]
                ),
            ]
        )
    return "\n\n".join(blocks) + "\n"


def _csv(path, rows, fields):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def report(root: Path, official: bool | None = None):
    """Regenerate derivatives; the runner supplies eligibility after its evidence checks."""
    manifest, rows = _read(root)
    running = manifest["status"] == "running" and official is not None
    if manifest["status"] != "completed" and not running:
        raise ValueError(f"Cannot report run with status {manifest['status']}")
    totals = _totals(manifest["planned"], rows)
    if not rows or totals["valid"] != totals["planned"] or totals["invalid"]:
        raise ValueError(f"Incomplete or invalid episodes: {totals}")
    demo = manifest["suite"] == "demo"
    pairs = [] if demo else _pairs(rows)
    eligible = official if running else manifest["official"]
    if eligible and not (
        manifest["suite"] == "official" and manifest["render"] and len(pairs) == 100
    ):
        raise ValueError("Official report requires 100 valid rendered pairs in the official suite")
    names = [rows[0]["controller"]] if demo else POLICIES
    controllers = {
        name: _controller(
            totals["planned"] // len(names), [r for r in rows if r["controller"] == name]
        )
        for name in names
    }
    summary = {
        "run_id": manifest["run_id"],
        "suite": manifest["suite"],
        "official": eligible,
        "render": manifest["render"],
        "totals": totals,
        "controllers": controllers,
        "paired": _paired(pairs) if pairs else None,
    }
    config = manifest["config"]
    examples = _examples(rows)
    (root / "figures").mkdir(exist_ok=True)
    _chart(root / "figures/offset-outcomes.svg", rows, names)
    if examples and manifest["render"]:
        _montage(root, examples, config)
    _csv(root / "results.csv", rows, RESULT_FIELDS)
    if pairs:
        _csv(root / "pairs.csv", pairs, pairs[0].keys())
    (root / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    (root / "report.md").write_text(_markdown(summary, config, rows, examples))
    if eligible:
        (root / "publication").mkdir(exist_ok=True)
        (root / "publication/exp001-draft.md").write_text(
            _markdown(summary, config, rows, examples, publication=True)
        )
    return summary
