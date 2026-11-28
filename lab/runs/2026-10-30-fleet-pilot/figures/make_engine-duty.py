"""Draw figures/engine-duty.svg: fighter engine duty through training, both arms.

Inputs (all committed, in this run's eval/ directory):
- ``<arm>_<stage>_fleet_vs_script.json`` for arm in fresh, warm and stage in dagger,
  200, 400, 600: side_a.hulls.fighter.engine_duty, the learned pilot's fighters.
- ``script_vs_script_fleet.json``: side_a.hulls.fighter.engine_duty, the script's own
  fighters in the same suite (the 0.39 the entry quotes).
The 0.15 floor is the original G3 bound from plan.md section 5.

Run: uv run python lab/runs/2026-10-30-fleet-pilot/figures/make_engine-duty.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent / "eval"
OUT = HERE / "engine-duty.svg"
NAME = "engine-duty"

STAGES = ("dagger", "200", "400", "600")
STAGE_LABELS = ("copy", "200", "400", "600")
FLOOR = 0.15

# Plot frame, in viewBox units.
X0, X1 = 52.0, 300.0
Y_TOP, Y_BOTTOM = 96.0, 296.0
DUTY_MAX = 0.5


def fighter_duty(path: Path) -> float:
    """The fighter engine duty of side a in one fleet eval report."""
    report = json.loads(path.read_text())
    return float(report["side_a"]["hulls"]["fighter"]["engine_duty"])


def px(index: int) -> float:
    return X0 + (X1 - X0) * index / (len(STAGES) - 1)


def py(duty: float) -> float:
    return Y_BOTTOM - (Y_BOTTOM - Y_TOP) * duty / DUTY_MAX


def polyline(values: list[float]) -> str:
    return "M" + " L".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(values))


def main() -> None:
    arms = {
        arm: [fighter_duty(EVAL / f"{arm}_{s}_fleet_vs_script.json") for s in STAGES]
        for arm in ("warm", "fresh")
    }
    script = fighter_duty(EVAL / "script_vs_script_fleet.json")
    warm, fresh = arms["warm"], arms["fresh"]

    def r2(v: float) -> str:
        return f"{v:.2f}"

    def r3(v: float) -> str:
        return f"{v:.3f}"

    desc = (
        "How hard the learned pilot's fighters used their engines at each saved copy "
        "of the run, in fleet matches against the script. Engine duty is the average "
        "thrust of a ship's strongest thruster, from 0 to 1. The horizontal axis is "
        "the training stage: copy, the best copy of the script before trial and "
        "error, then trial-and-error updates 200, 400 and 600. The vertical axis runs "
        "from 0 to 0.5. "
        f"The warm arm, started from the duel pilot, reads {', '.join(r3(v) for v in warm)}. "
        f"The fresh arm, started from random weights, reads {', '.join(r3(v) for v in fresh)}. "
        f"A dashed line marks the script's own fighters at {r2(script)}. A second dashed "
        f"line marks the original pass mark of {FLOOR:.2f}, which the owner waived. The "
        f"promoted pilot, warm at update 400, sits at {r3(warm[2])}, below the floor. "
        "Both arms fly close to the script while copying and at update 200, and both "
        "drop to coasting by update 400."
    )

    lines: list[str] = []
    add = lines.append
    add(
        f'<svg class="diagram" viewBox="0 0 360 372" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">'
    )
    add(f'  <title id="{NAME}-title">Fighter engine duty through training</title>')
    add(f'  <desc id="{NAME}-desc">{desc}</desc>')
    add("")
    add('  <text class="dg-label dg-label--strong" x="20" y="24">The fighters learn to coast</text>')
    add('  <text class="dg-small" x="20" y="41">Engine duty: the average thrust of a fighter\'s strongest</text>')
    add('  <text class="dg-small" x="20" y="54">thruster, from 0 to 1, in fleet matches against the</text>')
    add('  <text class="dg-small" x="20" y="67">script, the hand-written pilot. One reading per saved</text>')
    add('  <text class="dg-small" x="20" y="80">copy of each version of the run (each arm).</text>')
    add("")

    # Axes and ticks.
    ticks = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
    grid = " ".join(f"M{X0:.0f},{py(t):.1f} H{X1:.0f}" for t in ticks[1:])
    add(f'  <path class="dg-grid" d="{grid}" />')
    tick_marks = " ".join(f"M{px(i):.1f},{Y_BOTTOM:.0f} V{Y_BOTTOM + 5:.0f}" for i in range(len(STAGES)))
    add(f'  <path class="dg-line" d="M{X0:.0f},{Y_TOP:.0f} V{Y_BOTTOM:.0f} H{X1:.0f} {tick_marks}" />')
    for t in ticks:
        add(f'  <text class="dg-small" x="{X0 - 8:.0f}" y="{py(t) + 3:.1f}" text-anchor="end">{t:.1f}</text>')
    for i, label in enumerate(STAGE_LABELS):
        add(f'  <text class="dg-small" x="{px(i):.1f}" y="{Y_BOTTOM + 18:.0f}" text-anchor="middle">{label}</text>')
    add(f'  <text class="dg-small" x="{(X0 + X1) / 2:.0f}" y="{Y_BOTTOM + 36:.0f}" text-anchor="middle">round of training (copy: copying the script first)</text>')
    add("")

    # Reference lines, labelled on the right.
    add(f'  <path class="dg-line dg-dash" d="M{X0:.0f},{py(script):.1f} H{X1:.0f}" />')
    add(f'  <text class="dg-small" x="{X1 + 6:.0f}" y="{py(script) - 2:.1f}">script</text>')
    add(f'  <text class="dg-small" x="{X1 + 6:.0f}" y="{py(script) + 11:.1f}">{r2(script)}</text>')
    add(f'  <path class="dg-line dg-dash" d="M{X0:.0f},{py(FLOOR):.1f} H{X1:.0f}" />')
    add(f'  <text class="dg-small" x="{X1 + 6:.0f}" y="{py(FLOOR) - 2:.1f}">pass mark</text>')
    add(f'  <text class="dg-small" x="{X1 + 6:.0f}" y="{py(FLOOR) + 11:.1f}">{FLOOR:.2f},</text>')
    add(f'  <text class="dg-small" x="{X1 + 6:.0f}" y="{py(FLOOR) + 24:.1f}">waived</text>')
    add("")

    # The two arms.
    add(f'  <path class="dg-curve dg-curve-soft dg-dash" d="{polyline(fresh)}" />')
    add(f'  <path class="dg-curve" d="{polyline(warm)}" />')
    for i, v in enumerate(fresh):
        add(f'  <circle class="box" cx="{px(i):.1f}" cy="{py(v):.1f}" r="2.5" />')
    for i, v in enumerate(warm):
        add(f'  <circle class="dg-fill-fg" cx="{px(i):.1f}" cy="{py(v):.1f}" r="2.8" />')
    # Direct labels, placed in the open space above the falling segment.
    add(f'  <text class="dg-small" x="{px(0) + 12:.1f}" y="{py(0.27):.1f}">both versions</text>')
    add(f'  <text class="dg-small" x="{px(0) + 12:.1f}" y="{py(0.27) + 13:.1f}">about 0.35</text>')
    # Update-400 labels sit beside their own dots: warm below left, fresh above right.
    add(f'  <text class="dg-label" x="{px(2) - 6:.1f}" y="{py(warm[2]) + 25:.1f}" text-anchor="end">warm {r3(warm[2])}</text>')
    add(f'  <text class="dg-small" x="{px(2) - 6:.1f}" y="{py(warm[2]) + 38:.1f}" text-anchor="end">the promoted pilot</text>')
    add(f'  <text class="dg-small" x="{px(2) + 7:.1f}" y="{py(fresh[2]) - 9:.1f}">fresh {r3(fresh[2])}</text>')
    add("")
    add('  <text class="dg-small" x="20" y="352">Solid: warm, started from the earlier duel pilot.</text>')
    add('  <text class="dg-small" x="20" y="365">Dashed: fresh, started from scratch (random weights).</text>')
    add("</svg>")
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
