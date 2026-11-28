"""Draw the shared diagram web/notebook/diagrams/fleet-suite.svg: the sixteen line-ups.

Inputs:
- ``spacefight/eval/fleet.py``: the ``"fleet_v1"`` entry of ``SUITES``, read as text
  (every ``_entry(class, team0, team1)`` line, hull letters F, S, G), so this script needs
  nothing outside the standard library.
- ``assets/hulls/<hull>/hull.yaml``: each hull's ``cost:``, for the drafts' budgets.

Run: uv run python lab/runs/2026-11-26-fight-ablation/figures/make_fleet-suite.py
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
FLEET_PY = REPO / "spacefight" / "eval" / "fleet.py"
HULLS = REPO / "assets" / "hulls"
OUT = REPO / "web" / "notebook" / "diagrams" / "fleet-suite.svg"
NAME = "fleet-suite"

FULL = {"F": "fighter", "S": "strafer", "G": "gunship"}
GLYPH = {
    "F": "M-6,-4 L6,0 L-6,4 L-3,0 Z",
    "S": "M-5,-5 L-1,-5 L6,0 L-1,5 L-5,5 L-3,0 Z",
    "G": "M-8,-6 L3,-6 L8,0 L3,6 L-8,6 L-6,0 Z",
}
# Turret chips on the gunship, in its own frame.
TURRETS = ((-3.0, -2.5), (-3.0, 2.5))
CLASS_TITLES = {
    "1v1": ("One a side", "a mirror of each hull"),
    "2v2": ("Two a side", ""),
    "3v3": ("Three a side", ""),
    "2v3": ("Uneven: two against three", ""),
    "draft": ("Drafts", "each side bought ships with the same budget"),
    "4v4": ("Four a side", ""),
}
WORDS = {1: "one", 2: "two", 3: "three", 4: "four"}

CENTRE = 180.0
GAP = 13.0  # from the centre line to the nearest edge of the first ship
STEP = 27.0
ROW = 25.0


def read_suite() -> list[tuple[str, str, str]]:
    """``(class, team0, team1)`` for every roster of ``fleet_v1``, in order."""
    text = FLEET_PY.read_text()
    start = text.index('"fleet_v1": (')
    end = text.index("\n    ),", start)
    entries = re.findall(r'_entry\("([^"]+)", "([FSG]+)", "([FSG]+)"\)', text[start:end])
    if len(entries) != 16:
        raise ValueError(f"expected 16 line-ups in fleet_v1, found {len(entries)}")
    return entries


def hull_cost(letter: str) -> int:
    """The ``cost:`` of one hull, from its YAML."""
    text = (HULLS / FULL[letter] / "hull.yaml").read_text()
    match = re.search(r"^cost:\s*(\d+)\s*$", text, re.MULTILINE)
    if match is None:
        raise ValueError(f"no cost in {FULL[letter]}'s hull.yaml")
    return int(match.group(1))


def ship(letter: str, x: float, y: float, side: str) -> list[str]:
    """One ship glyph, azure pointing right or ember pointing left."""
    rot = "" if side == "a" else " rotate(180)"
    out = [f'    <path class="dg-{side}" d="{GLYPH[letter]}" transform="translate({x:.0f} {y:.0f}){rot} scale(1.3)" />']
    if letter == "G":
        sign = 1 if side == "a" else -1
        for tx, ty in TURRETS:
            out.append(f'    <circle class="dg-chip" cx="{x + sign * tx * 1.3:.1f}" cy="{y + ty * 1.3:.1f}" r="2" />')
    return out


def team_words(team: str) -> str:
    counts = {h: team.count(h) for h in "FSG" if team.count(h)}
    parts = []
    for h, n in counts.items():
        word = FULL[h] if n == 1 else FULL[h] + "s"
        parts.append(f"{WORDS[n]} {word}" if n > 1 else f"a {word}")
    if len(parts) == 1:
        return parts[0]
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def main() -> None:
    suite = read_suite()
    cost = {h: hull_cost(h) for h in "FSG"}

    body: list[str] = []
    desc_rows: list[str] = []
    y = 176.0
    current = ""
    for klass, team0, team1 in suite:
        if klass != current:
            current = klass
            title, note = CLASS_TITLES[klass]
            y += 8
            body.append(f'  <text class="dg-label dg-label--strong" x="20" y="{y:.0f}">{title}</text>')
            if klass == "draft":
                body.append(f'  <text class="dg-small" x="340" y="{y:.0f}" text-anchor="end">cost a side</text>')
            if note:
                body.append(f'  <text class="dg-small" x="20" y="{y + 13:.0f}">{note}</text>')
                y += 13
            y += 18
            desc_rows.append(f"{title}{', ' + note if note else ''}.")
        cy = y
        for i, h in enumerate(reversed(team0)):
            body.extend(ship(h, CENTRE - GAP - 8 - i * STEP, cy, "a"))
        for i, h in enumerate(team1):
            body.extend(ship(h, CENTRE + GAP + 8 + i * STEP, cy, "b"))
        body.append(f'  <text class="dg-small" x="{CENTRE:.0f}" y="{cy + 3.5:.1f}" text-anchor="middle">v</text>')
        line = f"{team_words(team0)} against {team_words(team1)}"
        if klass == "draft":
            c0 = sum(cost[h] for h in team0)
            c1 = sum(cost[h] for h in team1)
            body.append(f'  <text class="dg-small" x="340" y="{cy + 3.5:.1f}" text-anchor="end">{c0} v {c1}</text>')
            line += f", costs {c0} against {c1}"
        desc_rows.append(line[0].upper() + line[1:] + ".")
        y += ROW
    y += 4
    foot_y = y + 8

    height = int(foot_y + 3 * 13 + 10)
    desc = (
        "The fleet suite: sixteen fixed fleet fights, small ships only, from one a side "
        "to four a side, some of them uneven. The pilot under test flies one side, "
        "usually against the script, the hand-written pilot. Each line-up is played "
        "many times, the pilot on the left in half and on the right in half. Its score is the share of matches won, a draw counting half. A key shows "
        "the three hulls seen from above: fighter, strafer and gunship. Each row is one "
        "line-up, the left side in azure facing right and the right side in ember facing "
        "left. " + " ".join(desc_rows) + " Drafts are marked with each side's total cost: "
        f"a fighter or a strafer costs {cost['F']} and a gunship {cost['G']}. "
        "No line-up has a bomber, a carrier or any capital ship."
    )

    head = [
        f'<svg class="diagram" viewBox="0 0 360 {height}" role="img" aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">The fleet suite</title>',
        f'  <desc id="{NAME}-desc">{desc}</desc>',
        "",
        '  <text class="dg-label dg-label--strong" x="20" y="24">The fleet suite: sixteen fixed fights</text>',
        '  <text class="dg-small" x="20" y="41">Fleet fights of small ships, 1 to 4 a side. The pilot</text>',
        '  <text class="dg-small" x="20" y="54">under test flies one side, usually against the script,</text>',
        '  <text class="dg-small" x="20" y="67">the hand-written pilot. Each line-up is played many</text>',
        '  <text class="dg-small" x="20" y="80">times, the pilot on the left in half and on the right</text>',
        '  <text class="dg-small" x="20" y="93">in half. Its score is the share of matches it wins,</text>',
        '  <text class="dg-small" x="20" y="106">a draw counting half.</text>',
        "",
        '  <rect class="box" x="8" y="120" width="344" height="40" rx="3" />',
    ]
    key_x = (60.0, 160.0, 260.0)
    for x, h in zip(key_x, "FSG"):
        head.extend(ship(h, x, 140, "a"))
        head.append(f'  <text class="dg-small" x="{x + 16:.0f}" y="{143.5:.1f}">{FULL[h]}</text>')

    foot = [
        f'  <path class="dg-line" d="M20,{foot_y - 12:.0f} H340" />',
        f'  <text class="dg-small" x="20" y="{foot_y + 4:.0f}">Drafts show each side\'s cost: a fighter or strafer</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 17:.0f}">costs {cost["F"]}, a gunship {cost["G"]}. No line-up has a bomber</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 30:.0f}">or a capital ship.</text>',
    ]
    OUT.write_text("\n".join(head + [""] + body + foot + ["</svg>"]) + "\n")
    print(f"wrote {OUT} ({height} high)")


if __name__ == "__main__":
    main()
