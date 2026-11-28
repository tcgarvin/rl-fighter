"""Draw figures/hold-odds.svg: why holding the reserve is hard to stumble on.

Computed, not measured. Inputs, read from the repo:
- ``crates/sim/src/command.rs``: ``LEARNED_COMMAND_TICKS`` (30 ticks at the sim's
  30 Hz, one decision a second, docs/COMMANDER.md "Cadence") and ``N_LAUNCH_HULLS`` (3:
  one launch-or-hold choice per kind of strike craft, fighter, strafer and gunship, at
  every decision).
- ``crates/sim/src/mission.rs``: the "strike of 8" garrison (``STATION_GARRISON_6``) and
  the station assault's picket (``DEFAULT_STATION_JUMP_IN``): the first two strike craft
  start on picket, the other four (fighter, gunship, fighter, strafer) wait docked, so
  all three launch choices are live while the reserve is full.
- The entry: the hand rule ``hold_late`` first launches at about 30 s.

If each launch choice says "launch" with chance p at each decision, the whole reserve is
still docked after t decisions with chance (1 - p) ** (3 t). The figure gives that for
p = 0.3 and p = 0.1 (the figure idea's examples), and for t = 30, the hold the hand rule
makes. The bays are assumed ready (both are, while nothing has launched).

Run: uv run python lab/runs/2026-11-19-station-commander/figures/make_hold-odds.py
"""

from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = HERE / "hold-odds.svg"
NAME = "hold-odds"

HOLD_S = 30  # hold_late's first launch, about 30 s (the entry)
CHANCES = (0.3, 0.1)
X0 = 30.0
CELL = 10.0  # one decision; 30 cells span x 30 to 330


def rust_usize(path: Path, name: str) -> int:
    match = re.search(rf"pub const {name}: \w+ = (\d+);", path.read_text())
    if match is None:
        raise ValueError(f"{name} not found as a literal in {path.name}")
    return int(match.group(1))


def garrison_reserve() -> list[str]:
    src = (REPO / "crates/sim/src/mission.rs").read_text()
    block = re.search(r"const STATION_GARRISON_6: &\[&str\] = &\[(.*?)\];", src, re.S)
    jump = re.search(r"pub const DEFAULT_STATION_JUMP_IN: \[u8; 2\] = \[(\d+), (\d+)\];", src)
    if block is None or jump is None:
        raise ValueError("station garrison or picket size not found in mission.rs")
    ships = re.findall(r'"(\w+)"', block.group(1))
    if ships[0] != "station":
        raise ValueError("the garrison does not start with the station")
    return ships[1 + int(jump.group(1)) :]


def odds(q: float) -> str:
    """A small probability as plain words."""
    if q >= 0.01:
        return f"{100 * q:.0f}%"
    n = 1.0 / q
    if n < 1e6:
        return f"1 in {round(n, -2 if n > 1000 else -1):,.0f}"
    for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if n >= size:
            return f"1 in {n / size:.0f} {word}"
    raise AssertionError("unreachable")


def f1(v: float) -> str:
    return f"{v:.1f}"


def main() -> None:
    ticks = rust_usize(REPO / "crates/sim/src/command.rs", "LEARNED_COMMAND_TICKS")
    if ticks != 30:
        raise ValueError(f"expected one decision a second (30 ticks), got {ticks}")
    choices = rust_usize(REPO / "crates/sim/src/commander_io.rs", "N_LAUNCH_HULLS")
    reserve = garrison_reserve()
    kinds = sorted(set(reserve))
    if len(kinds) != choices:
        raise ValueError(f"reserve {reserve} does not use all {choices} launch choices")

    body: list[str] = []
    add = body.append
    desc_parts = []
    y = 136.0
    for p in CHANCES:
        per = (1 - p) ** choices
        add(f'  <text class="dg-label dg-label--strong" x="20" y="{f1(y)}">Each choice launches {100 * p:.0f}% of the time</text>')
        add(f'  <text class="dg-small" x="20" y="{f1(y + 14)}">nothing launches in a decision {100 * per:.0f}% of the time</text>')
        cy = y + 22
        for k in range(1, HOLD_S + 1):
            q = per ** k
            x = X0 + (k - 1) * CELL
            cls = "dg-fill-fg" if q >= 0.5 else ("dg-fill-fg dg-faint" if q >= 0.01 else "box")
            add(f'  <rect class="{cls}" x="{f1(x + 1)}" y="{f1(cy)}" width="{f1(CELL - 2)}" height="14" rx="1.5" />')
        marks = (1, 5, 10, HOLD_S)
        words = [f"{odds(per ** k)} after {k} s" for k in marks]
        add(f'  <text class="dg-small" x="20" y="{f1(cy + 30)}">Still all docked: {words[0]}, {words[1]},</text>')
        add(f'  <text class="dg-small" x="20" y="{f1(cy + 43)}">{words[2]}, {words[3]}</text>')
        desc_parts.append(
            f"Each choice launches {100 * p:.0f}% of the time, so nothing launches in a "
            f"decision {100 * per:.0f}% of the time. The reserve is still all docked after "
            + ", ".join(f"{k} s: {odds(per ** k)}" for k in marks)
        )
        y += 86
    # The hand rule's run.
    add(f'  <text class="dg-label dg-label--strong" x="20" y="{f1(y)}">What the hand rule does</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(y + 14)}">"don\'t launch" at every choice until the hull is below</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(y + 27)}">60%, about {HOLD_S} s here: about {choices * HOLD_S} choices in a row</text>')
    cy = y + 35
    for k in range(1, HOLD_S + 1):
        x = X0 + (k - 1) * CELL
        add(f'  <rect class="dg-fill-fg" x="{f1(x + 1)}" y="{f1(cy)}" width="{f1(CELL - 2)}" height="14" rx="1.5" />')
    y = cy + 34
    # The alternative: one choice.
    add(f'  <rect class="box" x="8" y="{f1(y)}" width="344" height="73" rx="3" />')
    add(f'  <text class="dg-label dg-label--strong" x="20" y="{f1(y + 18)}">Or one choice: hold until the hull is below 60%?</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(y + 34)}">With two equally likely options, a choice made</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(y + 47)}">once holds half the time. These commanders had</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(y + 60)}">no such choice.</text>')
    height = y + 81

    desc = (
        f"Computed, with the same launch chance at every choice. A strip of {HOLD_S} cells for each case, one cell a second, one decision a second. "
        f"At each decision the commander makes {choices} launch choices, one for each kind of "
        f"ship in the station's reserve of {len(reserve)}: launch one, or don't. A cell is solid "
        "while the chance that the whole reserve is still docked is at least 50%, faint from 1% "
        "to 50%, and outlined below 1%. " + ". ".join(desc_parts) + ". What the hand rule "
        f"does: don't launch at every choice until the hull is below 60%, about {HOLD_S} s here, "
        f"about {choices * HOLD_S} choices in a row, drawn as a strip of solid cells. A box at "
        "the bottom: or one choice, hold until the hull is below 60%. With two equally likely "
        "options, a choice made once holds half the time. These commanders had no such choice."
    )
    o = [
        f'<svg class="diagram" viewBox="0 0 360 {height:.0f}" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">Why holding is hard to stumble on</title>',
        f'  <desc id="{NAME}-desc">{desc}</desc>',
        "",
        '  <text class="dg-label dg-label--strong" x="20" y="24">Why holding is hard to stumble on</text>',
        '  <text class="dg-small" x="20" y="41">Every second the commander chooses, for each of the</text>',
        f'  <text class="dg-small" x="20" y="54">{choices} kinds of ship in reserve, launch one or don\'t.</text>',
        '  <text class="dg-small" x="20" y="67">Computed, with the same launch chance at every choice.</text>',
        '  <text class="dg-small" x="20" y="80">Each cell is one second, shaded by the chance the whole</text>',
        '  <text class="dg-small" x="20" y="93">reserve is still docked: solid at least 50%, faint 1% to</text>',
        '  <text class="dg-small" x="20" y="106">50%, outlined below 1%.</text>',
        "",
        *body,
        "</svg>",
    ]
    OUT.write_text("\n".join(o) + "\n")
    print(f"wrote {OUT}; reserve {reserve}, {choices} choices a decision")
    for d in desc_parts:
        print("  " + d)


if __name__ == "__main__":
    main()
