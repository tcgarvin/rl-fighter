"""Draw figures/training-line.svg: the new mission rising and the old ones sagging.

Inputs (committed, this run's eval directories, read as summary.py reads them):
- ``eval_before/station_self_{carrier,convoy}.json``: the parent, 1052, attacking itself
  (update 0 of both lines): ``attacker_win_rate``, the two readings averaged.
- ``eval/s{1,2}_{725,2200,final}/station_attack_{carrier,convoy}.json``: each saved
  copy attacking a 1052 defence, averaged the same way. Bar (a) is 0.45.
- ``eval/s{1,2}_{...}/missions.json``: ``missions.carrier_battle.win_rate`` and
  ``missions.convoy_escort.win_rate`` against 1052, and ``fleet.json``
  ``classes["3v3"].win_rate`` (48 matches). The parent scores 0.5 against itself by
  symmetry. Bar (c) is 0.45 for each.
The finals are updates 2422 (mix_s1) and 2447 (mix_s2), from the entry.

Run: uv run python lab/runs/2026-11-19-station-mix/figures/make_training-line.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
OUT = HERE / "training-line.svg"
NAME = "training-line"
READINGS = ("carrier", "convoy")
STAGES = ("725", "2200", "final")
FINAL_UPDATE = {"s1": 2422, "s2": 2447}
BAR = 0.45
X_MAX_UPDATE = 2500.0


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def station(directory: Path, kind: str) -> float:
    runs = [load(directory / f"station_{kind}_{r}.json") for r in READINGS]
    return sum(r["attacker_win_rate"] for r in runs) / len(runs)


def old_missions(directory: Path) -> dict[str, float]:
    missions = load(directory / "missions.json")["missions"]
    fleet = load(directory / "fleet.json")["classes"]["3v3"]
    return {
        "carrier": missions["carrier_battle"]["win_rate"],
        "convoy": missions["convoy_escort"]["win_rate"],
        "fleet3": fleet["win_rate"],
    }


def series() -> dict[str, dict[str, list[tuple[float, float]]]]:
    """Per seed and measure, (update, value) from the parent at 0 to the final."""
    parent_station = station(RUN / "eval_before", "self")
    out: dict[str, dict[str, list[tuple[float, float]]]] = {}
    for seed in ("s1", "s2"):
        lines = {k: [(0.0, 0.5)] for k in ("carrier", "convoy", "fleet3")}
        lines["station"] = [(0.0, parent_station)]
        for stage in STAGES:
            directory = RUN / "eval" / f"{seed}_{stage}"
            update = float(FINAL_UPDATE[seed] if stage == "final" else int(stage))
            lines["station"].append((update, station(directory, "attack")))
            for key, value in old_missions(directory).items():
                lines[key].append((update, value))
        out[seed] = lines
    return out


class Panel:
    """A small chart: updates 0 to 2500 across, a win share up."""

    def __init__(self, x0: float, x1: float, y_top: float, y_bottom: float, v0: float, v1: float):
        self.x0, self.x1, self.y_top, self.y_bottom, self.v0, self.v1 = x0, x1, y_top, y_bottom, v0, v1

    def px(self, update: float) -> float:
        return self.x0 + (self.x1 - self.x0) * update / X_MAX_UPDATE

    def py(self, value: float) -> float:
        return self.y_bottom - (self.y_bottom - self.y_top) * (value - self.v0) / (self.v1 - self.v0)

    def path(self, points: list[tuple[float, float]]) -> str:
        return "M" + " L".join(f"{self.px(u):.1f},{self.py(v):.1f}" for u, v in points)

    def frame(self, ticks: tuple[float, ...], tick_labels: bool, x_labels: bool) -> list[str]:
        out = []
        grid = " ".join(f"M{self.x0:.0f},{self.py(t):.1f} H{self.x1:.0f}" for t in ticks if t != self.v0)
        out.append(f'  <path class="dg-grid" d="{grid}" />')
        marks = " ".join(f"M{self.px(u):.1f},{self.y_bottom:.0f} V{self.y_bottom + 4:.0f}" for u in (0, 1000, 2000))
        out.append(f'  <path class="dg-line" d="M{self.x0:.0f},{self.y_top:.0f} V{self.y_bottom:.0f} H{self.x1:.0f} {marks}" />')
        out.append(f'  <path class="dg-line dg-dash" d="M{self.x0:.0f},{self.py(BAR):.1f} H{self.x1:.0f}" />')
        if tick_labels:
            for t in ticks:
                out.append(f'  <text class="dg-small" x="{self.x0 - 5:.0f}" y="{self.py(t) + 3.5:.1f}" text-anchor="end">{t:g}</text>')
        if x_labels:
            for u in (0, 1000, 2000):
                out.append(f'  <text class="dg-small" x="{self.px(u):.1f}" y="{self.y_bottom + 15:.0f}" text-anchor="middle">{u:,}</text>')
        return out


def curves(panel: "Panel", s1: list, s2: list, r1: float, r2: float) -> list[str]:
    """Both lines on one panel: s1 bright with filled dots, s2 soft with open dots. Only
    the plan's mark is dashed. Each line is labelled at its end, its final value beside it."""
    out = [
        f'  <path class="dg-curve dg-curve-soft" d="{panel.path(s2)}" />',
        f'  <path class="dg-curve" d="{panel.path(s1)}" />',
    ]
    out += [f'  <circle class="dg-fill-fg" cx="{panel.px(u):.1f}" cy="{panel.py(v):.1f}" r="2.6" />' for u, v in s1]
    out += [f'  <circle class="box" cx="{panel.px(u):.1f}" cy="{panel.py(v):.1f}" r="2.5" />' for u, v in s2[1:]]
    y1, y2 = panel.py(s1[-1][1]), panel.py(s2[-1][1])
    # Keep the two end labels at least 12 units apart, the higher value above.
    if abs(y1 - y2) < 12:
        mid = (y1 + y2) / 2
        y1, y2 = (mid - 6, mid + 6) if s1[-1][1] >= s2[-1][1] else (mid + 6, mid - 6)
    x = panel.x1 + 8
    out.append(f'  <text class="dg-small" x="{x:.0f}" y="{y1 + r1:.1f}">s1 {s1[-1][1]:.2f}</text>')
    out.append(f'  <text class="dg-small" x="{x:.0f}" y="{y2 + r2:.1f}">s2 {s2[-1][1]:.2f}</text>')
    return out


def main() -> None:
    data = series()
    s1, s2 = data["s1"], data["s2"]
    body: list[str] = []
    add = body.append

    # Top panel: the new mission, the full 0 to 1 scale.
    top = Panel(48, 296, 128, 268, 0.0, 1.0)
    add('  <text class="dg-label dg-label--strong" x="20" y="112">New: attacking the station</text>')
    body.extend(top.frame((0.0, 0.25, 0.5, 0.75, 1.0), True, True))
    add(f'  <text class="dg-small" x="{top.x1 + 8:.0f}" y="{top.py(BAR) + 3.5:.1f}">mark 0.45</text>')
    body.extend(curves(top, s1["station"], s2["station"], 3.5, 3.5))
    p0 = s1["station"][0][1]
    add(f'  <text class="dg-small" x="{top.px(0) + 8:.1f}" y="{top.py(p0) + 13:.1f}">1052 attacking its own defence, {p0:.2f}</text>')

    # The old missions, one panel each, stacked, on a closer scale.
    add('  <text class="dg-label dg-label--strong" x="20" y="316">Old: the missions it already knew</text>')
    add('  <text class="dg-small" x="20" y="332">A closer scale, 0.2 to 0.6. Each starts at 0.5, an even</text>')
    add('  <text class="dg-small" x="20" y="345">fight, since 1052 against itself wins half.</text>')
    names = (
        ("carrier", "Carrier battle", "192 matches a point, about \u00b1 0.07"),
        ("convoy", "Convoy escort", "192 matches a point, about \u00b1 0.07"),
        ("fleet3", "3 v 3 fight", "48 matches a point, about \u00b1 0.14"),
    )
    lows: list[str] = []
    y = 372.0
    for key, title, noise in names:
        panel = Panel(48, 296, y + 12, y + 82, 0.2, 0.6)
        add(f'  <text class="dg-small dg-label--strong" x="48" y="{y:.0f}">{title}</text>')
        add(f'  <text class="dg-small" x="296" y="{y:.0f}" text-anchor="end">{noise}</text>')
        body.extend(panel.frame((0.2, 0.4, 0.6), True, False))
        body.extend(curves(panel, s1[key], s2[key], 3.5, 3.5))
        lows.append(
            f"{title}: s1 {', '.join(f'{v:.2f}' for _, v in s1[key][1:])}, "
            f"s2 {', '.join(f'{v:.2f}' for _, v in s2[key][1:])}."
        )
        y += 104
    bottom = y - 104 + 82
    for u in (0, 1000, 2000):
        add(f'  <text class="dg-small" x="{panel.px(u):.1f}" y="{bottom + 15:.0f}" text-anchor="middle">{u:,}</text>')
    foot_y = bottom + 34
    foot = [
        f'  <text class="dg-small" x="172" y="{foot_y:.0f}" text-anchor="middle">round of training (update), on every chart</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 22:.0f}">Bright line, filled dots: s1 (mix_s1, seed 191).</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 35:.0f}">Soft line, open dots: s2 (mix_s2, seed 192).</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 48:.0f}">Dashed: the plan\'s pass mark, 0.45. \u00b1 is the margin</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 61:.0f}">of error. Finals: s1 at {FINAL_UPDATE["s1"]:,}, s2 at {FINAL_UPDATE["s2"]:,}.</text>',
    ]
    height = int(foot_y + 61 + 12)
    head = [
        '  <text class="dg-label dg-label--strong" x="20" y="24">Two copies from one parent</text>',
        '  <text class="dg-small" x="20" y="41">Pilot 1052 trained twice the same way, with different</text>',
        '  <text class="dg-small" x="20" y="54">randomness (seeds 191 and 192). Each line starts at 1052</text>',
        '  <text class="dg-small" x="20" y="67">and runs through its saved copies at 725, 2,200 and the</text>',
        '  <text class="dg-small" x="20" y="80">final. Up: the share of matches won against 1052.</text>',
    ]

    def vals(points: list[tuple[float, float]]) -> str:
        return ", ".join(f"{v:.2f} at {u:.0f}" for u, v in points)

    desc = (
        "Two copies of pilot 1052 trained the same way with different randomness, mix_s1 "
        "(seed 191, bright line, filled dots) and mix_s2 (seed 192, soft line, open dots), "
        "each with saved copies at updates 725, 2200 and its final "
        f"({FINAL_UPDATE['s1']} and {FINAL_UPDATE['s2']}). Every value is the share of "
        "matches won against 1052. Top chart, new: attacking the station, 0 to 1. Both "
        f"start at {p0:.2f}, 1052 attacking its own defence. mix_s1: "
        f"{vals(s1['station'][1:])}. mix_s2: {vals(s2['station'][1:])}. A dashed line "
        "marks the plan's pass mark of 0.45. Below, old: three stacked charts on a closer "
        "scale from 0.2 to 0.6, each starting at 0.5, an even fight with the parent, with "
        "values at 725, 2200 and the final. " + " ".join(lows) + " The 3 v 3 is 48 "
        "matches a point, a margin of error of about plus or minus 0.14, the missions 192, "
        "about plus or minus 0.07."
    )
    svg = [
        f'<svg class="diagram" viewBox="0 0 360 {height}" role="img" aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">Station mix: two training lines</title>',
        f'  <desc id="{NAME}-desc">{desc}</desc>',
        "",
        *head,
        "",
        *body,
        "",
        *foot,
        "</svg>",
    ]
    OUT.write_text("\n".join(svg) + "\n")
    print(f"wrote {OUT} ({height} high)")
    for seed, lines in data.items():
        for key, points in lines.items():
            print(f"  {seed} {key:<8} " + "  ".join(f"{u:.0f}:{v:.3f}" for u, v in points))


if __name__ == "__main__":
    main()
