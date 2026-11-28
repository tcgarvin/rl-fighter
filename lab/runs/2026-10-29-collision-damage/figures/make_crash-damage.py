"""Draw figures/crash-damage.svg: what a fighter-on-fighter crash costs under rules v3.

The curve is the v3 collision rule (docs/SIM_SPEC.md section 5.5, the entry's "What
changed"), computed, not measured. Inputs, read from the repo:
- ``crates/sim/src/collision.rs``: COLLISION_FREE_SPEED (10 m/s) and
  COLLISION_DAMAGE_PER_J (0.002 hp per joule of excess normal kinetic energy).
- ``assets/hulls/fighter/hull.yaml``: the fighter's mass (10), hp (80) and its nose
  ``impact`` arc (45 degrees either side, 1.5x; 1x elsewhere).

Per fighter, base damage = PER_J * 0.5 * mu * (closing - FREE)^2 with mu the reduced mass
of the pair (5 for two fighters), times the impact multiplier at the contact point. The
check the entry states: a 96 m/s head-on costs each fighter about 55 of its 80 hp. The
velocity-change term added in rules v7 is left out (the figure says so).

Run: uv run python lab/runs/2026-10-29-collision-damage/figures/make_crash-damage.py
"""

from __future__ import annotations

import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = HERE / "crash-damage.svg"
NAME = "crash-damage"

# Plot frame, in viewBox units.
X0, X1 = 48.0, 330.0
SPEED_MAX = 140.0
HP_MAX = 100.0
CHART_TOP = 268.0
CHART_BOTTOM = 448.0
SPEED_TICKS = (0, 20, 40, 60, 80, 100, 120, 140)
HP_TICKS = (0, 20, 40, 60, 80, 100)
TABLE_SPEEDS = (30.0, 60.0, 96.0, 120.0)
ENTRY_SPEED = 96.0  # the typical closing speed the entry quotes


def rust_const(source: str, name: str) -> float:
    """A ``pub const NAME: f32 = <literal>;`` value from a Rust file."""
    match = re.search(rf"pub const {name}: f32 = ([0-9.]+);", source)
    if match is None:
        raise ValueError(f"{name} not found as a literal in collision.rs")
    return float(match.group(1))


def yaml_number(text: str, key: str) -> float:
    """A top-level ``key: <number>`` value from the hull YAML."""
    match = re.search(rf"^{key}:\s*([0-9.]+)", text, re.MULTILINE)
    if match is None:
        raise ValueError(f"{key} not found in fighter hull.yaml")
    return float(match.group(1))


def nose_arc(text: str) -> tuple[float, float]:
    """The fighter's impact entry containing bearing 0: (half-width in degrees, mult)."""
    block = text.split("impact:", 1)[1].split("\ncost:", 1)[0]
    for lo, hi, mult in re.findall(
        r"from_deg:\s*(-?[0-9.]+),\s*to_deg:\s*(-?[0-9.]+),\s*mult:\s*([0-9.]+)", block
    ):
        if float(lo) < 0.0 < float(hi):
            if -float(lo) != float(hi):
                raise ValueError("the nose impact arc is not symmetric")
            return float(hi), float(mult)
    raise ValueError("no impact arc contains the nose")


def px(speed: float) -> float:
    return X0 + (X1 - X0) * speed / SPEED_MAX


def py(hp: float) -> float:
    return CHART_BOTTOM - (CHART_BOTTOM - CHART_TOP) * hp / HP_MAX


def one(v: float) -> str:
    return f"{v:.1f}"


def main() -> None:
    rust = (REPO / "crates/sim/src/collision.rs").read_text()
    free = rust_const(rust, "COLLISION_FREE_SPEED")
    per_j = rust_const(rust, "COLLISION_DAMAGE_PER_J")
    hull = (REPO / "assets/hulls/fighter/hull.yaml").read_text()
    mass = yaml_number(hull, "mass")
    hp = yaml_number(hull, "hp")
    half_arc, nose_mult = nose_arc(hull)
    mu = 1.0 / (1.0 / mass + 1.0 / mass)

    def base(speed: float) -> float:
        excess = max(0.0, speed - free)
        return per_j * 0.5 * mu * excess * excess

    at_entry = nose_mult * base(ENTRY_SPEED)
    if round(at_entry) != 55 and math.floor(at_entry) != 55:
        raise ValueError(f"96 m/s nose first gives {at_entry:.1f}, not the entry's 55")
    kill_nose = free + math.sqrt(hp / (nose_mult * per_j * 0.5 * mu))
    kill_rest = free + math.sqrt(hp / (per_j * 0.5 * mu))

    def curve(mult: float) -> str:
        pts = [f"M{px(0):.1f},{py(0):.1f}", f"L{px(free):.1f},{py(0):.1f}"]
        speed = free
        while speed < SPEED_MAX:
            speed = min(SPEED_MAX, speed + 2.0)
            dmg = mult * base(speed)
            if dmg > HP_MAX:  # stop at the top of the frame
                excess = math.sqrt(HP_MAX / (mult * per_j * 0.5 * mu))
                pts.append(f"L{px(free + excess):.1f},{py(HP_MAX):.1f}")
                break
            pts.append(f"L{px(speed):.1f},{py(dmg):.1f}")
        return " ".join(pts)

    rows = [(s, nose_mult * base(s), base(s)) for s in TABLE_SPEEDS]
    table_text = " ".join(
        f"At {s:.0f} m/s, {one(n)} hp nose first and {one(r)} elsewhere"
        + (", past a fighter's 80 hp" if n >= hp else "")
        + "."
        for s, n, r in rows
    )
    desc = (
        "A head-on crash between two fighters under rules version 3, the rule computed, "
        "not measured. From rules version 3 a crash between two ships damages both. "
        f"Nothing happens below {free:.0f} m/s of closing speed, the speed at which the "
        f"gap between them shrinks. Above that, damage grows with the square of the "
        f"closing speed above {free:.0f} m/s. The top panel shows two fighters flying "
        "nose first at each other, and a close-up of one fighter with its nose marked: "
        f"a contact within {half_arc:.0f} degrees either side of the nose does "
        f"{nose_mult:g} times the damage, and 1 times anywhere else. A chart plots the "
        "damage each fighter takes, in hit points, against closing speed from 0 to "
        f"{SPEED_MAX:.0f} m/s. Both curves are flat at zero up to {free:.0f} m/s, then "
        "rise ever more steeply. The solid curve is a nose-first hit, the dashed one a "
        f"hit elsewhere. A dashed line marks a fighter's {hp:.0f} hp. A dot at "
        f"{ENTRY_SPEED:.0f} m/s, the typical closing speed of the old champion against "
        f"the script, reads {one(at_entry)} hp nose first, about 55 of 80. A nose-first "
        f"crash destroys a fighter from about {kill_nose:.0f} m/s, a hit elsewhere from "
        f"about {kill_rest:.0f} m/s. A table gives four speeds: {table_text} "
        "A fighter has no shield, so all of it lands on the hull. From rules version 7 "
        "a second term adds damage for a ship's own change of speed, so crashes cost "
        "more than this chart shows."
    )

    lines: list[str] = []
    add = lines.append
    add(
        f'<svg class="diagram" viewBox="0 0 360 640" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">'
    )
    add(f'  <title id="{NAME}-title">What a head-on crash costs</title>')
    add(f'  <desc id="{NAME}-desc">{desc}</desc>')
    add("")
    add('  <text class="dg-label dg-label--strong" x="20" y="24">What a head-on crash costs</text>')
    add('  <text class="dg-small" x="20" y="41">Two fighters, rules version 3. A crash now hurts</text>')
    add(f'  <text class="dg-small" x="20" y="54">both ships. Below {free:.0f} m/s of closing speed it costs</text>')
    add('  <text class="dg-small" x="20" y="67">nothing. Above that, damage grows with the square</text>')
    add(f'  <text class="dg-small" x="20" y="80">of the closing speed above {free:.0f} m/s.</text>')
    add("")

    # Panel: two fighters closing, and the nose arc close up.
    add('  <rect class="box" x="8" y="92" width="344" height="134" rx="3" />')
    add('  <g aria-hidden="true">')
    add('    <path class="dg-a" transform="translate(40 122)" d="M-6,-4 L6,0 L-6,4 L-3,0 Z" />')
    add('    <path class="dg-stroke-a" d="M52,122 H74 M70,119 L74,122 L70,125" />')
    add('    <path class="dg-b" transform="translate(150 122) rotate(180)" d="M-6,-4 L6,0 L-6,4 L-3,0 Z" />')
    add('    <path class="dg-stroke-b" d="M138,122 H116 M120,119 L116,122 L120,125" />')
    # Close-up fighter, scale 4, nose to the right, with its +-45 degree nose sector.
    cx, cy, r = 268.0, 160.0, 46.0
    a = math.radians(half_arc)
    sx, sy = cx + r * math.cos(a), cy - r * math.sin(a)
    ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
    add(
        f'    <path class="dg-band-a" d="M{cx:.0f},{cy:.0f} L{sx:.1f},{sy:.1f} '
        f'A{r:.0f},{r:.0f} 0 0 1 {ex:.1f},{ey:.1f} Z" />'
    )
    add(
        f'    <path class="dg-stroke-a dg-dash" d="M{sx:.1f},{sy:.1f} L{cx:.0f},{cy:.0f} '
        f'L{ex:.1f},{ey:.1f}" />'
    )
    add(f'    <path class="dg-a" transform="translate({cx:.0f} {cy:.0f}) scale(3.2)" d="M-6,-4 L6,0 L-6,4 L-3,0 Z" />')
    add("  </g>")
    add('  <text class="dg-small" x="20" y="148">closing speed: how fast</text>')
    add('  <text class="dg-small" x="20" y="161">the gap between them</text>')
    add('  <text class="dg-small" x="20" y="174">shrinks</text>')
    add(f'  <text class="dg-small" x="20" y="198">The nose, {half_arc:.0f}° either side: {nose_mult:g} times.</text>')
    add('  <text class="dg-small" x="20" y="211">Anywhere else on the hull: 1 times.</text>')
    add(f'  <text class="dg-small" x="{cx + 10:.0f}" y="110" text-anchor="middle">nose, {nose_mult:g} times</text>')
    add("")

    # Chart.
    add('  <text class="dg-label dg-label--strong" x="20" y="248">Damage to each fighter, in hp</text>')
    grid = " ".join(f"M{X0:.0f},{py(t):.1f} H{X1:.0f}" for t in HP_TICKS[1:] if t != hp)
    add(f'  <path class="dg-grid" d="{grid}" />')
    ticks = " ".join(f"M{px(s):.1f},{CHART_BOTTOM:.0f} V{CHART_BOTTOM + 5:.0f}" for s in SPEED_TICKS)
    add(f'  <path class="dg-line" d="M{X0:.0f},{CHART_TOP:.0f} V{CHART_BOTTOM:.0f} H{X1:.0f} {ticks}" />')
    for t in HP_TICKS:
        add(f'  <text class="dg-small" x="{X0 - 8:.0f}" y="{py(t) + 3:.1f}" text-anchor="end">{t}</text>')
    for s in SPEED_TICKS:
        add(f'  <text class="dg-small" x="{px(s):.1f}" y="{CHART_BOTTOM + 18:.0f}" text-anchor="middle">{s}</text>')
    add(f'  <text class="dg-small" x="{(X0 + X1) / 2:.0f}" y="{CHART_BOTTOM + 34:.0f}" text-anchor="middle">closing speed (m/s)</text>')
    # A fighter's hp.
    add(f'  <path class="dg-line dg-dash" d="M{X0:.0f},{py(hp):.1f} H{X1:.0f}" />')
    add(f'  <text class="dg-small" x="{X0 + 6:.0f}" y="{py(hp) - 5:.1f}">a fighter\'s {hp:.0f} hp</text>')
    # The curves.
    add(f'  <path class="dg-curve dg-curve-soft dg-dash" d="{curve(1.0)}" />')
    add(f'  <path class="dg-curve" d="{curve(nose_mult)}" />')
    add(f'  <path class="dg-line dg-dash" d="M{px(free):.1f},{CHART_BOTTOM:.0f} V{py(24):.1f}" />')
    add(f'  <text class="dg-small" x="{px(free) + 5:.1f}" y="{py(26):.1f}">nothing below {free:.0f} m/s</text>')
    add(f'  <text class="dg-small" x="{px(kill_nose) - 6:.1f}" y="{py(96) + 6:.1f}" text-anchor="end">nose first</text>')
    add(f'  <text class="dg-small" x="{px(138):.1f}" y="{py(44):.1f}" text-anchor="end">elsewhere</text>')
    # The entry's 96 m/s point.
    add(f'  <path class="dg-line dg-dash" d="M{px(ENTRY_SPEED):.1f},{CHART_BOTTOM:.0f} V{py(at_entry):.1f}" />')
    add(f'  <circle class="dg-arrow" cx="{px(ENTRY_SPEED):.1f}" cy="{py(at_entry):.1f}" r="2.8" />')
    add(f'  <text class="dg-small" x="{px(ENTRY_SPEED) - 8:.1f}" y="{py(at_entry) - 13:.1f}" text-anchor="end">{ENTRY_SPEED:.0f} m/s nose first:</text>')
    add(f'  <text class="dg-small" x="{px(ENTRY_SPEED) - 8:.1f}" y="{py(at_entry):.1f}" text-anchor="end">{one(at_entry)} hp</text>')
    add("")

    # Table.
    top = 496.0
    add(f'  <rect class="box" x="8" y="{top:.0f}" width="344" height="136" rx="3" />')
    add(f'  <text class="dg-small" x="20" y="{top + 20:.0f}">Closing speed</text>')
    add(f'  <text class="dg-small" x="240" y="{top + 20:.0f}" text-anchor="end">nose first</text>')
    add(f'  <text class="dg-small" x="336" y="{top + 20:.0f}" text-anchor="end">elsewhere</text>')
    add(f'  <path class="dg-line" d="M20,{top + 28:.0f} H340" />')
    for i, (s, n, rest) in enumerate(rows):
        y = top + 45 + 17 * i
        add(f'  <text class="dg-num" x="20" y="{y:.0f}">{s:.0f} m/s</text>')
        add(f'  <text class="dg-num" x="240" y="{y:.0f}" text-anchor="end">{one(n)}</text>')
        add(f'  <text class="dg-num" x="336" y="{y:.0f}" text-anchor="end">{one(rest)}</text>')
    y = top + 45 + 17 * len(rows) - 2
    add(f'  <path class="dg-line" d="M20,{y - 10:.0f} H340" />')
    add(f'  <text class="dg-small" x="20" y="{y + 4:.0f}">Hit points each fighter loses. A fighter has no</text>')
    add(f'  <text class="dg-small" x="20" y="{y + 17:.0f}">shield. From rules version 7 a second term adds more.</text>')
    add("</svg>")
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT}: 96 m/s nose first {at_entry:.2f} hp, kills from {kill_nose:.1f} (nose) / {kill_rest:.1f} m/s")


if __name__ == "__main__":
    main()
