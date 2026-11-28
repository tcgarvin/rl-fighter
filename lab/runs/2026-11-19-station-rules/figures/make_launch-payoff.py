"""Draw figures/launch-payoff.svg: when the station's defender launches, and what it wins.

Inputs (rlf.lab.station_rules/1, committed in ``out/``), the carrier reading, 1,024
matches a cell on the same seeds, the "strike of 8" roster, rules version 9:
- ``carrier_check_unseen.json``: the baseline ``none`` (the script's launches, no orders),
  which reproduces ``unseen`` match for match (the entry's setup). Its launches go into
  the jump-in trio at t = 2 to 4 s.
- ``carrier_defender_hold_reserve.json``: launch once the main wave (4 attacking strike
  craft) is inside 320 m.
- ``carrier_defender_hold_late.json``: launch once the station's hull is below 60%.
- ``carrier_defender_hold_never.json``: never launch.

The defender's score is 1 - ``attacker_win_rate`` (clock endings are the defender's
wins, and there are no draws), with its 95% margin 1.96 * ``attacker_win_se``. These are
the entry's "Rule side's score" column: 0.564, 0.704, 0.749, 0.075. The figure gives no
launch time for the main-wave rule, which the entry does not measure.

Run: uv run python lab/runs/2026-11-19-station-rules/figures/make_launch-payoff.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
OUT = HERE / "launch-payoff.svg"
NAME = "launch-payoff"

# (file, label, when line), earliest launch first, never last.
ROWS = (
    ("carrier_check_unseen.json", "At once, as the script does",
     "into the first three attackers, at 2 to 4 s"),
    ("carrier_defender_hold_reserve.json", "On the main wave",
     "once 4 attackers are within 320 m"),
    ("carrier_defender_hold_late.json", "At 60% hull",
     "once the station's hull falls below 60%"),
    ("carrier_defender_hold_never.json", "Never",
     "the two picket ships and the turrets fight alone"),
)

X0, X1 = 20.0, 300.0  # bar scale: 0 to 1
TOP = 92.0
ROW = 58.0


def load(name: str) -> tuple[float, float, int]:
    data = json.loads((RUN / "out" / name).read_text())
    if data["schema"] != "rlf.lab.station_rules/1":
        raise ValueError(f"{name}: not a station-rules eval")
    if data["n"] != 1024:
        raise ValueError(f"{name}: expected 1,024 matches, got {data['n']}")
    return 1.0 - data["attacker_win_rate"], 1.96 * data["attacker_win_se"], data["n"]


def px(p: float) -> float:
    return X0 + (X1 - X0) * p


def f1(v: float) -> str:
    return f"{v:.1f}"


def main() -> None:
    body: list[str] = []
    add = body.append
    desc_rows = []
    y = TOP
    for name, label, when in ROWS:
        score, err, _ = load(name)
        add(f'  <text class="dg-label dg-label--strong" x="{f1(X0)}" y="{f1(y)}">{label}</text>')
        add(f'  <text class="dg-small" x="{f1(X0)}" y="{f1(y + 14)}">{when}</text>')
        bar_y = y + 22
        add(f'  <rect class="box dg-curve-soft" x="{f1(X0)}" y="{f1(bar_y)}" width="{f1(max(px(score) - X0, 1.5))}" height="12" rx="3" />')
        add(f'  <path class="dg-curve dg-curve-soft" d="M{f1(px(score - err))},{f1(bar_y + 6)} H{f1(px(score + err))} '
            f'M{f1(px(score - err))},{f1(bar_y + 3)} V{f1(bar_y + 9)} '
            f'M{f1(px(score + err))},{f1(bar_y + 3)} V{f1(bar_y + 9)}" />')
        add(f'  <text class="dg-num" x="{f1(px(score + err) + 6)}" y="{f1(bar_y + 10)}">{score:.3f}</text>')
        desc_rows.append(f"{label}, {when}: {score:.3f}, plus or minus {err:.3f}")
        y += ROW
    axis_y = y - 12
    ticks = " ".join(f"M{f1(px(v))},{f1(axis_y)} V{f1(axis_y + 5)}" for v in (0, 0.5, 1))
    add(f'  <path class="dg-line" d="M{f1(X0)},{f1(axis_y)} H{f1(X1)} {ticks}" />')
    halves = " ".join(f"M{f1(px(0.5))},{f1(TOP + k * ROW + 19)} V{f1(TOP + k * ROW + 37)}" for k in range(len(ROWS)))
    add(f'  <path class="dg-line dg-dash" d="{halves}" />')
    for v in (0, 0.5, 1):
        add(f'  <text class="dg-small" x="{f1(px(v))}" y="{f1(axis_y + 18)}" text-anchor="middle">{v:g}</text>')
    add(f'  <text class="dg-small" x="{f1((X0 + X1) / 2)}" y="{f1(axis_y + 34)}" text-anchor="middle">share of matches the station\'s side won</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(axis_y + 56)}">Capped lines: the margin of error.</text>')
    add(f'  <text class="dg-small" x="20" y="{f1(axis_y + 69)}">Dashed marks: half the matches won.</text>')
    height = axis_y + 80

    desc = (
        "Four horizontal bars, one for each hand rule that chooses when, or whether, the "
        "station's defender launches its four reserve ships, with no orders, ordered from earliest to never. Each bar is the share of 1,024 "
        "matches the station's side won, with a margin of error, on a scale from 0 to 1 "
        "with a dashed mark at 0.5 on each bar. " + ". ".join(desc_rows) + ". Of these four, waiting for 60% hull "
        "won the most, and never launching is by far the worst. Notes under the axis: capped "
        "lines are the margin of error, dashed marks are half the matches won."
    )
    o = [
        f'<svg class="diagram" viewBox="0 0 360 {height:.0f}" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">When the station launches its reserve</title>',
        f'  <desc id="{NAME}-desc">{desc}</desc>',
        "",
        '  <text class="dg-label dg-label--strong" x="20" y="24">When the station launches its reserve</text>',
        '  <text class="dg-small" x="20" y="41">Four hand rules choose when, or whether, the station</text>',
        '  <text class="dg-small" x="20" y="54">launches its four reserve ships. No orders, 1,024</text>',
        '  <text class="dg-small" x="20" y="67">matches each. Waiting for 60% hull won the most.</text>',
        "",
        *body,
        "</svg>",
    ]
    OUT.write_text("\n".join(o) + "\n")
    print(f"wrote {OUT}")
    for r in desc_rows:
        print("  " + r)


if __name__ == "__main__":
    main()
