"""Draw figures/carrier-timeline.svg: a carrier battle on a 150 s timeline.

Inputs (committed): ``survey/live.json``, the final live-mode survey (schema
``rlf.survey.mission/1``, 128 matches per roster), mission ``carrier_battle``:
per roster ``launches_by_bin`` (launches per 30 s slice, both sides together),
``launches_per_match``; for the pooled ``overall`` row ``launch_median_s``,
``launch_p90_s``, ``length_median_s``, ``length_p90_s``, ``time_limit_rate``,
``end_reasons``, ``strike_left``, ``hangar_left``, ``carrier_hp``.
The "last 60 s" rule is the scripted commander's (docs/SIM_SPEC.md §5.9, the
results' tuning step 8): in the last 60 s a carrier closes on the enemy carrier even
when threatened. No per-second data exists for the wings, so the figure gives their
state at the end, as the entry does, and draws no curve for it.

Run: uv run python lab/runs/2026-10-30-mission-survey/figures/make_carrier-timeline.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SURVEY = HERE.parent / "survey" / "live.json"
OUT = HERE / "carrier-timeline.svg"
NAME = "carrier-timeline"

# Horizontal time axis, shared by every panel: 0 to 150 s.
X0, X1 = 52.0, 336.0
T_MAX = 150.0
BIN_S = 30.0
# Bars: launches per slice, 0 to 8.
BAR_MAX = 8.0
BAR_H = 44.0
BAR_W = 36.0
ROSTER_ORDER = ("wing of 6", "wing of 8", "wing of 9")
P2_H = 240


def tx(seconds: float) -> float:
    """The x of a time in seconds."""
    return X0 + (X1 - X0) * seconds / T_MAX


def one(value: float) -> str:
    """A launch count as the entry's tables print it: one decimal, plain 0 for none."""
    text = f"{value:.1f}"
    return "0" if text == "0.0" else text


def load() -> tuple[dict[str, dict], dict]:
    """The carrier battle's rosters by name and its pooled row."""
    survey = json.loads(SURVEY.read_text())
    if survey.get("mode") != "live" or survey.get("sim_version") != 4:
        raise ValueError(f"{SURVEY}: expected the live survey at SIM_VERSION 4")
    (carrier,) = [m for m in survey["missions"] if m["mission"] == "carrier_battle"]
    rosters = {r["name"]: r for r in carrier["rosters"]}
    missing = [n for n in ROSTER_ORDER if n not in rosters]
    if missing:
        raise ValueError(f"{SURVEY}: rosters {missing} not found")
    return rosters, carrier["overall"]


def bar_panel(top: float, name: str, roster: dict) -> list[str]:
    """One roster's five slices as bars, with its heading and the counts above them."""
    base = top + 30 + BAR_H
    wing = int(name.split()[-1])
    out = [
        f'  <text class="dg-label dg-label--strong" x="20" y="{top + 12:.0f}">{name.capitalize()}</text>',
        f'  <text class="dg-small" x="{X1:.0f}" y="{top + 12:.0f}" text-anchor="end">'
        f"{roster['launches_per_match']:.0f} launches a match</text>",
        f'  <path class="dg-grid" d="M{X0:.0f},{base:.1f} H{X1:.0f}" />',
    ]
    for i, value in enumerate(roster["launches_by_bin"]):
        mid = tx((i + 0.5) * BIN_S)
        h = BAR_H * value / BAR_MAX
        if h >= 0.5:
            out.append(
                f'  <rect class="dg-fill-fg" x="{mid - BAR_W / 2:.1f}" y="{base - h:.1f}" '
                f'width="{BAR_W:.0f}" height="{h:.1f}" rx="1" />'
            )
        out.append(
            f'  <text class="dg-num" x="{mid:.1f}" y="{base - h - 4:.1f}" '
            f'text-anchor="middle">{one(value)}</text>'
        )
    return out


def time_axis(y: float) -> list[str]:
    """Ticks every 30 s under a panel, labelled in seconds."""
    ticks = " ".join(f"M{tx(t):.1f},{y:.0f} V{y + 4:.0f}" for t in range(0, 151, 30))
    out = [f'  <path class="dg-line" d="M{X0:.0f},{y:.0f} H{X1:.0f} {ticks}" />']
    for t in range(0, 151, 30):
        out.append(
            f'  <text class="dg-small" x="{tx(t):.1f}" y="{y + 16:.0f}" text-anchor="middle">{t}</text>'
        )
    return out


def main() -> None:
    rosters, overall = load()
    median_end = overall["length_median_s"]
    p90_end = overall["length_p90_s"]
    launch_median = overall["launch_median_s"]
    launch_p90 = overall["launch_p90_s"]
    clock_share = overall["time_limit_rate"]
    kill_share = overall["end_reasons"]["carrier_destroyed"]
    strike_left = sum(overall["strike_left"]) / 2
    hangar_left = sum(overall["hangar_left"])
    hull_left = sum(overall["carrier_hp"]) / 2

    lines: list[str] = []
    add = lines.append

    # Heading.
    add('  <text class="dg-label dg-label--strong" x="20" y="22">A carrier battle over its 150 s</text>')
    for k, text in enumerate(
        (
            "The learned pilot of the day flies the strike craft,",
            "scripts fly the carriers, and the scripted commander",
            "leads both sides. 128 matches of each wing size.",
        )
    ):
        add(f'  <text class="dg-small" x="20" y="{39 + 13 * k}">{text}</text>')

    # Panel 1: launches per 30 s slice.
    p1 = 80
    add(f'  <rect class="box" x="8" y="{p1}" width="344" height="350" rx="3" />')
    add(f'  <text class="dg-label dg-label--strong" x="20" y="{p1 + 18}">Launches in each 30 s of the match</text>')
    add(f'  <text class="dg-small" x="20" y="{p1 + 34}">Strike craft sent out of the hangars, both sides</text>')
    add(f'  <text class="dg-small" x="20" y="{p1 + 47}">together, on average. Two a side jump in at the start.</text>')
    add(f'  <text class="dg-small" x="20" y="{p1 + 60}">All three rows share one scale.</text>')
    top = p1 + 70
    for name in ROSTER_ORDER:
        lines.extend(bar_panel(top, name, rosters[name]))
        top += 80
    axis_y = top - 80 + 30 + BAR_H + 4
    lines.extend(time_axis(axis_y))
    add(f'  <text class="dg-small" x="{(X0 + X1) / 2:.0f}" y="{axis_y + 30:.0f}" text-anchor="middle">seconds into the match</text>')

    # Panel 2: how the matches end, on the same time scale.
    p2 = p1 + 362
    add(f'  <rect class="box" x="8" y="{p2}" width="344" height="{P2_H}" rx="3" />')
    add(f'  <text class="dg-label dg-label--strong" x="20" y="{p2 + 18}">When things happen</text>')
    band_top, band_bottom = p2 + 28, p2 + 140
    add(
        f'  <rect class="dg-band" x="{tx(90):.1f}" y="{band_top}" width="{tx(150) - tx(90):.1f}" '
        f'height="{band_bottom - band_top}" />'
    )
    rows = (
        (band_top + 58, "Launches, all wing sizes", launch_median, launch_p90,
         f"half by {launch_median:.0f} s, nine in ten by {launch_p90:.0f} s"),
        (band_top + 104, "Match over, all wing sizes", median_end, p90_end,
         f"half by {median_end:.0f} s, nine in ten by {p90_end:.0f} s"),
    )
    add(f'  <text class="dg-small" x="{tx(90) + 6:.1f}" y="{band_top + 14}">last 60 s: each</text>')
    add(f'  <text class="dg-small" x="{tx(90) + 6:.1f}" y="{band_top + 27}">carrier closes on</text>')
    add(f'  <text class="dg-small" x="{tx(90) + 6:.1f}" y="{band_top + 40}">the enemy carrier</text>')
    for y, label, t50, t90, text in rows:
        add(f'  <text class="dg-label dg-label--strong" x="20" y="{y - 22}">{label}</text>')
        add(f'  <text class="dg-small" x="20" y="{y - 9}">{text}</text>')
        add(f'  <path class="dg-grid" d="M{X0:.0f},{y} H{X1:.0f}" />')
        add(f'  <path class="dg-curve" d="M{tx(t50):.1f},{y} H{tx(t90):.1f}" />')
        add(f'  <path class="dg-line" d="M{tx(t90):.1f},{y - 5} V{y + 5}" />')
        add(f'  <circle class="dg-arrow" cx="{tx(t50):.1f}" cy="{y}" r="3" />')
    lines.extend(time_axis(band_bottom))
    foot = band_bottom + 40
    for k, text in enumerate(
        (
            f"{kill_share * 100:.0f} % end with a carrier destroyed, {clock_share * 100:.0f} % on the clock.",
            f"By the end both wings are spent: {strike_left:.1f} strike craft",
            f"left a side, {hangar_left:.0f} in the hangars. A surviving carrier",
            f"keeps about {hull_left * 100:.0f} % of its hull.",
        )
    ):
        add(f'  <text class="dg-small" x="20" y="{foot + 13 * k}">{text}</text>')

    height = p2 + P2_H + 8
    roster_sentences = " ".join(
        f"{name.capitalize()}, {int(name.split()[-1])} craft a side and "
        f"{rosters[name]['launches_per_match']:.0f} launches a match: "
        + ", ".join(one(v) for v in rosters[name]["launches_by_bin"])
        + "."
        for name in ROSTER_ORDER
    )
    desc = (
        "A carrier battle over its 150 s, from the final survey in rules version 4. "
        "The learned pilot of the day flies the strike craft, scripts fly the carriers, "
        "and the scripted commander leads both sides. 128 matches of each wing size. "
        "The first panel, launches in each 30 s of the match, shows bar charts of the "
        "strike craft sent out of the hangars, both sides together, on average, in the "
        "slices 0 to 30, 30 to 60, 60 to 90, 90 to 120 and 120 to 150 seconds into the match, "
        "all on one scale. Two a side "
        f"jump in at the start. {roster_sentences} The launches come early, and almost none "
        "come after 90 s. The second panel, when things happen, uses the same time scale. A "
        "shaded band covers the last 60 s, when each carrier closes on the enemy carrier. "
        f"A line labelled launches, all wing sizes, runs from a dot at {launch_median:.0f} s, half the launches "
        f"made, to a tick at {launch_p90:.0f} s, nine in ten made. A line labelled match over, all wing sizes, "
        f"runs from a dot at {median_end:.0f} s, half the matches over, to a tick at "
        f"{p90_end:.0f} s, nine in ten over. {kill_share * 100:.0f} % end with a carrier "
        f"destroyed, {clock_share * 100:.0f} % on the clock. By the end both wings are "
        f"spent: {strike_left:.1f} strike craft left a side, {hangar_left:.0f} in the "
        f"hangars. A surviving carrier keeps about {hull_left * 100:.0f} % of its hull."
    )
    svg = "\n".join(
        [
            f'<svg class="diagram" viewBox="0 0 360 {height}" role="img" '
            f'aria-labelledby="{NAME}-title {NAME}-desc">',
            f'  <title id="{NAME}-title">A carrier battle over its 150 s</title>',
            f'  <desc id="{NAME}-desc">{desc}</desc>',
            *lines,
            "</svg>",
        ]
    )
    OUT.write_text(svg + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
