"""Draw figures/fight-follow.svg: the second night's pilots by fighting and following.

Inputs (committed): lab/population/2026-11-sim6/members/*.json. For each member with a
rating from the ``second-night`` round robin and a drill record dated 2026-11-07 or
earlier (its latest such record):
- x: the round-robin combat rating of phase ``second-night`` (the entry's "The ten" and
  "Left off" numbers);
- y: following, the mean of three drill scores, ``goto_arrival``, ``attack_flip`` and
  ``defend_flip`` (the entry's "Who follows orders" columns: go-to, attack, defend).
Arrows join a member's ``parent`` to it when both are drawn. Members with no drill record
(they were never drilled, or cannot read orders) are listed under the chart.

Run: uv run python lab/runs/2026-11-07-second-night/figures/make_fight-follow.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
MEMBERS = REPO / "lab" / "population" / "2026-11-sim6" / "members"
OUT = HERE / "fight-follow.svg"
NAME = "fight-follow"
PHASE = "second-night"
DATE = "2026-11-07"
DRILLS = ("goto_arrival", "attack_flip", "defend_flip")

# Chart frame. A pilot rated below X_MIN is off the scale: the script gets a marker at
# the left edge (its corner matters), any other is named under the chart. The room right
# of +350 holds the top fighters' labels.
X_MIN, X_MAX = -150.0, 500.0
PX0, PX1 = 46.0, 336.0
PY_TOP, PY_BOTTOM = 120.0, 460.0
# The corner nobody reaches: rated like the top fighters, following like the followers.
CORNER_RATING, CORNER_FOLLOWING = 200.0, 0.6

# Label placement per pilot: (dx, dy, anchor) from its dot. Chosen by hand so no label
# sits on a dot, an arrow or another label at this night's positions.
LABELS = {
    "fighters_pay1_462": (8, 4, "start"),
    "fighters_506": (8, 4, "start"),
    "fighters_959": (8, 4, "start"),
    "f995_701": (0, 17, "middle"),
    "followers_955": (4, 17, "end"),
    "followers_513": (-8, 22, "end"),
    "transit_300": (-6, -10, "start"),
    "hide_644": (8, 4, "start"),
    "reward_300": (-6, 17, "start"),
    "script": (12, 4, "start"),
}


def load_members() -> tuple[list[dict], list[str]]:
    """Members drawn (id, parent, rating, following) and the ids rated but not drilled."""
    drawn, undrilled = [], []
    for path in sorted(MEMBERS.glob("*.json")):
        member = json.loads(path.read_text())
        ratings = [r for r in member.get("ratings", []) if r["phase"] == PHASE]
        if not ratings:
            continue
        drills = [d for d in member.get("drills", []) if d["date"] <= DATE]
        if not drills:
            undrilled.append((member["id"], ratings[0]["rating"]))
            continue
        scores = drills[-1]["scores"]
        drawn.append(
            {
                "id": member["id"],
                "parent": member.get("parent", ""),
                "rating": ratings[0]["rating"],
                "scores": {k: scores[k] for k in DRILLS},
                "following": sum(scores[k] for k in DRILLS) / len(DRILLS),
            }
        )
    undrilled.sort(key=lambda m: -m[1])
    return drawn, [m[0] for m in undrilled]


def px(rating: float) -> float:
    return PX0 + (PX1 - PX0) * (max(rating, X_MIN) - X_MIN) / (X_MAX - X_MIN)


def py(following: float) -> float:
    return PY_BOTTOM - (PY_BOTTOM - PY_TOP) * following


def arrow(x0: float, y0: float, x1: float, y1: float, back: float = 5.0) -> list[str]:
    """A parent-to-child line ending in a small head just short of the child's dot."""
    dx, dy = x1 - x0, y1 - y0
    length = (dx * dx + dy * dy) ** 0.5
    ux, uy = dx / length, dy / length
    sx, sy = x0 + ux * 4.0, y0 + uy * 4.0
    ex, ey = x1 - ux * back, y1 - uy * back
    nx, ny = -uy, ux
    tip = (ex, ey)
    base = (ex - ux * 6.0, ey - uy * 6.0)
    left = (base[0] + nx * 3.0, base[1] + ny * 3.0)
    right = (base[0] - nx * 3.0, base[1] - ny * 3.0)
    return [
        f'  <path class="dg-line" d="M{sx:.1f},{sy:.1f} L{base[0]:.1f},{base[1]:.1f}" />',
        f'  <path class="dg-arrow" d="M{tip[0]:.1f},{tip[1]:.1f} L{left[0]:.1f},{left[1]:.1f} '
        f'L{right[0]:.1f},{right[1]:.1f} Z" />',
    ]


def main() -> None:
    drawn, undrilled = load_members()
    by_id = {m["id"]: m for m in drawn}
    offscale = [m for m in drawn if m["rating"] < X_MIN and m["id"] not in LABELS]
    missing = set(LABELS) ^ (set(by_id) - {m["id"] for m in offscale})
    if missing:
        raise ValueError(f"label table and members disagree: {sorted(missing)}")

    lines: list[str] = []
    add = lines.append

    # The empty corner: strong fighter and good follower.
    cx0, cy1 = px(CORNER_RATING), py(CORNER_FOLLOWING)
    add(f'  <rect class="dg-line dg-dash" x="{cx0:.1f}" y="{PY_TOP:.1f}" width="{PX1 + 8 - cx0:.1f}" height="{cy1 - PY_TOP:.1f}" rx="3" />')
    add(f'  <text class="dg-small" x="{cx0 + 8:.1f}" y="{PY_TOP + 15:.1f}">the goal: fights like the</text>')
    add(f'  <text class="dg-small" x="{cx0 + 8:.1f}" y="{PY_TOP + 28:.1f}">top four, follows like the</text>')
    add(f'  <text class="dg-small" x="{cx0 + 8:.1f}" y="{PY_TOP + 41:.1f}">followers. Nobody yet.</text>')

    # Axes.
    grid = " ".join(f"M{PX0:.0f},{py(v):.1f} H{PX1:.0f}" for v in (0.25, 0.5, 0.75, 1.0))
    add(f'  <path class="dg-grid" d="{grid}" />')
    xticks = (-100, 0, 100, 200, 300, 400)
    ticks = " ".join(f"M{px(t):.1f},{PY_BOTTOM:.0f} V{PY_BOTTOM + 5:.0f}" for t in xticks)
    add(f'  <path class="dg-line" d="M{PX0:.0f},{PY_TOP - 6:.0f} V{PY_BOTTOM:.0f} H{PX1:.0f} {ticks}" />')
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        add(f'  <text class="dg-small" x="{PX0 - 6:.0f}" y="{py(v) + 3.5:.1f}" text-anchor="end">{v:g}</text>')
    for t in xticks:
        label = f"+{t}" if t > 0 else f"{t}".replace("-", "−")
        add(f'  <text class="dg-small" x="{px(t):.1f}" y="{PY_BOTTOM + 17:.0f}" text-anchor="middle">{label}</text>')
    add(f'  <text class="dg-small" x="{(PX0 + PX1) / 2:.0f}" y="{PY_BOTTOM + 34:.0f}" text-anchor="middle">combat rating, second night\'s round robin</text>')
    add(f'  <text class="dg-small" x="{PX1:.0f}" y="{PY_BOTTOM + 48:.0f}" text-anchor="end">fights better →</text>')
    add(f'  <text class="dg-small" x="20" y="{PY_TOP - 16:.0f}">\u2191 follows better</text>')

    # Parent to child.
    for m in drawn:
        parent = by_id.get(m["parent"])
        if parent is not None:
            lines.extend(arrow(px(parent["rating"]), py(parent["following"]), px(m["rating"]), py(m["following"])))

    # Dots and labels.
    for m in drawn:
        x, y = px(m["rating"]), py(m["following"])
        if m["rating"] < X_MIN:
            if m["id"] in LABELS:
                add(f'  <path class="dg-arrow" d="M{PX0 + 1:.1f},{y:.1f} L{PX0 + 8:.1f},{y - 4:.1f} L{PX0 + 8:.1f},{y + 4:.1f} Z" />')
                add(f'  <text class="dg-small" x="{PX0 + 12:.1f}" y="{y + 10:.1f}">the script, at \u2212{abs(m["rating"]):.0f}</text>')
            continue
        cls = "box" if m["id"] == "script" else "dg-fill-fg"
        add(f'  <circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="3.2" />')
        dx, dy, anchor = LABELS[m["id"]]
        name = "the script" if m["id"] == "script" else m["id"]
        add(f'  <text class="dg-small" x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}">{name}</text>')

    foot_y = PY_BOTTOM + 70
    add(f'  <text class="dg-small" x="20" y="{foot_y:.0f}">Ratings compare pilots within this night\'s field only.</text>')
    add(f'  <text class="dg-small" x="20" y="{foot_y + 13:.0f}">Not drawn, never drilled: {", ".join(undrilled)}.</text>')
    for i, m in enumerate(offscale):
        add(
            f'  <text class="dg-small" x="20" y="{foot_y + 26 + 13 * i:.0f}">Off the scale: {m["id"]}, '
            f'rated \u2212{abs(m["rating"]):.0f}, following {m["following"]:.2f}.</text>'
        )
    height = int(foot_y + 13 + 13 * len(offscale) + 12)

    def fmt_rating(r: float) -> str:
        return f"+{r:.0f}" if r >= 0 else f"minus {abs(r):.0f}"

    points = " ".join(
        f"{m['id']}: rating {fmt_rating(m['rating'])}, go-to {m['scores']['goto_arrival']:.2f}, "
        f"attack {m['scores']['attack_flip']:.2f}, defend {m['scores']['defend_flip']:.2f}, "
        f"following {m['following']:.2f}."
        for m in sorted(drawn, key=lambda m: -m["rating"])
    )
    pairs = " ".join(
        f"{m['parent']} to {m['id']}." for m in drawn if m["parent"] in by_id
    )
    desc = (
        "A scatter of the second night's pilots. Across: combat rating in that night's "
        f"round robin, from minus {abs(X_MIN):.0f} to plus {X_MAX:.0f}, higher fights better. Up: following, "
        "the mean of the three drill scores the entry's table uses (go-to, attack and "
        f"defend), from 0 to 1. A dashed box in the top right corner, rating above plus "
        f"{CORNER_RATING:.0f} and following above {CORNER_FOLLOWING}, is labelled the goal: fights like "
        "the top four, follows like the followers. Nobody yet. "
        f"{points} The script and scratch_417 are off the scale to the left: the script "
        "is marked by an arrow at the left edge, scratch_417 is named under the chart. "
        f"Arrows run from parent to child: {pairs} "
        f"Not drawn, never drilled: {', '.join(undrilled)}."
    )
    head = [
        f'<svg class="diagram" viewBox="0 0 360 {height}" role="img" aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">Fighting against following, second night</title>',
        f'  <desc id="{NAME}-desc">{desc}</desc>',
        "",
        '  <text class="dg-label dg-label--strong" x="20" y="24">Fight or follow, not yet both</text>',
        '  <text class="dg-small" x="20" y="41">Each dot is a pilot. Across: its combat rating. Up:</text>',
        '  <text class="dg-small" x="20" y="54">following, the mean of its go-to, attack and defend</text>',
        '  <text class="dg-small" x="20" y="67">drill scores, 0 to 1. It is not the order gate.</text>',
        '  <text class="dg-small" x="20" y="80">An arrow joins a pilot to a new one trained from it.</text>',
        "",
    ]
    OUT.write_text("\n".join(head + lines + ["</svg>"]) + "\n")
    print(f"wrote {OUT} ({height} high)")
    for m in sorted(drawn, key=lambda m: -m["rating"]):
        print(f"  {m['id']:<20} {m['rating']:+7.1f}  {m['following']:.3f}  {m['scores']}")


if __name__ == "__main__":
    main()
