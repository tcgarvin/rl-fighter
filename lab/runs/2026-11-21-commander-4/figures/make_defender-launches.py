"""Draw figures/defender-launches.svg: when the citadel's defender launched its reserve.

Inputs (rlf.lab.station_rules/1, committed in the run directory), each 512 citadel
station assaults on the same starting layouts, the commander defending:
- ``preflight/citadel_check_unseen.json``: no orders, the script's launches. Its
  attacker win rate is used, but not its launch times: that check ran with
  ``role: attacker``, so its ``launches`` block (3 s and 7 s, 6 craft docked at the start)
  times the attacker's carrier, not the citadel. The figure draws no bar for that row and
  says the defender's times were not recorded.
- ``preflight/citadel_defender_hold_late.json``: the hand rule ``hold_late``.
- ``eval/hold_quiet_<U>.../citadel_defender_learned.json`` for U = 0, 10, 30, 57 (update
  0 is the launch prior alone), and the ends of the other runs: ``hold_run2_56``,
  ``hold_run1_68``, ``hold_ent0_108``.

Per row: ``launches.first_launch_median_s`` (the defender's first launch), and
``launches.hangar_empty_median_s`` (its last, the median over the matches in which the
hangar emptied, ``hangar_empty_share`` of them), and ``attacker_win_rate``. These are the
entry's table numbers.

Run: uv run python lab/runs/2026-11-21-commander-4/figures/make_defender-launches.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
OUT = HERE / "defender-launches.svg"
NAME = "defender-launches"

GROUPS = (
    ("Before training", (
        ("preflight/citadel_check_unseen.json", "No orders: the script's launches"),
        ("preflight/citadel_defender_hold_late.json", "Hand rule: wait until the hull is below 60%"),
        ("eval/hold_quiet_0/citadel_defender_learned.json", "Start: the launch habit, untrained"),
    )),
    ("One run as it trained, launches only", (
        ("eval/hold_quiet_10/citadel_defender_learned.json", "After 10 updates"),
        ("eval/hold_quiet_30/citadel_defender_learned.json", "After 30 updates"),
        ("eval/hold_quiet_57/citadel_defender_learned.json", "After 57 updates"),
    )),
    ("Where the other runs ended", (
        ("eval/hold_run2_56/citadel_defender_learned.json", "Second run, after 56 updates"),
        ("eval/hold_run1_68/citadel_defender_learned.json", "First run, after 68 updates"),
        ("eval/hold_ent0_108/citadel_defender_learned.json", "No push to explore, after 108 updates"),
    )),
)

X0, X1 = 20.0, 272.0
T_MAX = 80.0
COL = 336.0  # right edge of the attacker-wins column
TOP = 117.0
ROW = 34.0
GROUP_GAP = 22.0


def load(rel: str) -> dict:
    data = json.loads((RUN / rel).read_text())
    if data["schema"] != "rlf.lab.station_rules/1":
        raise ValueError(f"{rel}: not a station-rules eval")
    if data["role"] != "defender" and data["rule"] != "unseen":
        raise ValueError(f"{rel}: a rule eval of the attacker, not the defender")
    if data["n"] != 512:
        raise ValueError(f"{rel}: expected 512 matches, got {data['n']}")
    return data


def px(t: float) -> float:
    return X0 + (X1 - X0) * t / T_MAX


def f1(v: float) -> str:
    return f"{v:.1f}"


def main() -> None:
    o: list[str] = []
    body: list[str] = []
    add = body.append
    desc_rows: list[str] = []
    y = TOP
    for kicker, rows in GROUPS:
        add(f'  <text class="dg-small dg-label--strong" x="{f1(X0)}" y="{f1(y)}">{kicker}</text>')
        y += 18
        for rel, label in rows:
            d = load(rel)
            att = d["attacker_win_rate"]
            add(f'  <text class="dg-small" x="{f1(X0)}" y="{f1(y)}">{label}</text>')
            add(f'  <text class="dg-num" x="{f1(COL)}" y="{f1(y + 14)}" text-anchor="end">{att:.3f}</text>')
            if d["role"] != "defender":
                add(f'  <text class="dg-small" x="{f1(X0)}" y="{f1(y + 14)}">launch times not recorded for this side</text>')
                desc_rows.append(
                    f"{label}: launch times not recorded for the defender, attacker wins {att:.3f}"
                )
                y += ROW
                continue
            la = d["launches"]
            first, empty = la["first_launch_median_s"], la["hangar_empty_median_s"]
            share = la["hangar_empty_share"]
            bar_y = y + 6
            add(f'  <rect class="box dg-curve-soft" x="{f1(px(first))}" y="{f1(bar_y)}" width="{f1(max(px(empty) - px(first), 1.5))}" height="8" rx="2" />')
            add(f'  <circle class="dg-arrow" cx="{f1(px(first))}" cy="{f1(bar_y + 4)}" r="3" />')
            add(f'  <path class="dg-curve dg-curve-soft" d="M{f1(px(empty))},{f1(bar_y - 2)} V{f1(bar_y + 10)}" />')
            if share >= 0.9:
                add(f'  <text class="dg-small" x="{f1(px(empty) + 6)}" y="{f1(bar_y + 8)}">{first:.0f} to {empty:.0f} s</text>')
            note = ""
            if share < 0.9:
                note = f", empty in {100 * share:.0f}% of matches"
                add(f'  <text class="dg-small" x="{f1(px(first))}" y="{f1(bar_y + 24)}">{first:.0f} to {empty:.0f} s, empty in only {100 * share:.0f}% of matches</text>')
                y += 13
            desc_rows.append(
                f"{label}: first launch {first:.0f} s, hangar empty {empty:.0f} s{note}, "
                f"attacker wins {att:.3f}"
            )
            y += ROW
        y += GROUP_GAP - 12
    axis_y = y - 2
    ticks = " ".join(f"M{f1(px(t))},{f1(axis_y)} V{f1(axis_y + 5)}" for t in range(0, 81, 20))
    add(f'  <path class="dg-line" d="M{f1(X0)},{f1(axis_y)} H{f1(X1)} {ticks}" />')
    for t in range(0, 81, 20):
        add(f'  <text class="dg-small" x="{f1(px(t))}" y="{f1(axis_y + 18)}" text-anchor="middle">{t} s</text>')
    add(f'  <text class="dg-small" x="{f1((X0 + X1) / 2)}" y="{f1(axis_y + 34)}" text-anchor="middle">seconds into the match</text>')
    height = axis_y + 48

    desc = (
        "A timeline for each defender of the citadel, 512 matches a row on the same starts. "
        "A dot marks the median time of the defender's first launch, and a bar runs to a "
        "stroke at the median time its hangar was empty, among the matches where it emptied. "
        "Short bars also carry their times as text. The horizontal axis runs from 0 to "
        "80 seconds into the match. The right column gives the share of matches the "
        "attacker won, so lower is better for the defender. Rows: " + ". ".join(desc_rows)
        + ". The untrained start held its reserve almost as well as the hand rule. Every run "
        "trained that away, toward launching everything at 2 s, and ended with the attacker "
        "winning more often than against no orders."
    )
    o.append(f'<svg class="diagram" viewBox="0 0 360 {height:.0f}" role="img" '
             f'aria-labelledby="{NAME}-title {NAME}-desc">')
    o.append(f'  <title id="{NAME}-title">When the citadel launched its reserve</title>')
    o.append(f'  <desc id="{NAME}-desc">{desc}</desc>')
    o.append("")
    o.append('  <text class="dg-label dg-label--strong" x="20" y="24">When the citadel launched its reserve</text>')
    o.append('  <text class="dg-small" x="20" y="41">Dot: the first ship out. Bar end: the hangar empty.</text>')
    o.append('  <text class="dg-small" x="20" y="54">Medians over 512 matches a row, on the same starts.</text>')
    o.append('  <text class="dg-small" x="20" y="67">The empty time counts only matches where it emptied.</text>')
    o.append(f'  <text class="dg-small" x="{f1(COL)}" y="{f1(TOP - 24)}" text-anchor="end">attacker wins,</text>')
    o.append(f'  <text class="dg-small" x="{f1(COL)}" y="{f1(TOP - 11)}" text-anchor="end">share of matches</text>')
    o.append('  <text class="dg-small" x="20" y="80">Fewer attacker wins is better for the defender.</text>')
    o.append("")
    o.extend(body)
    o.append("</svg>")
    OUT.write_text("\n".join(o) + "\n")
    print(f"wrote {OUT}")
    for r in desc_rows:
        print("  " + r)


if __name__ == "__main__":
    main()
