"""Draw the shared diagram web/notebook/diagrams/family-tree.svg from the member records.

Inputs: every ``lab/population/*/members/*.json`` (rlf.population.member/1): ``id``,
``parent``, ``family``, ``founder``, ``status`` and ``archived_reason``. Each member is
one row, joined to its parent by a line. The script is the root. Any other member with
no parent (``scratch_417``) was trained from random weights, drawn as a second root. Founders are the
members whose ``founder`` is their own id. Members with ``status`` archived are faded.

The note on what "archived" meant reads the ``archived_reason`` of every archived member
and fails if one fits none of the three kinds the note names, so the note stays true.

Run: uv run python lab/runs/2026-11-01-pilot-families/figures/make_family-tree.py
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "web" / "notebook" / "diagrams" / "family-tree.svg"
NAME = "family-tree"

ROW = 15.0
TOP = 190.0
LANE = 13.0
X0 = 26.0
RANDOM = "random weights"

FAMILY_NOTES = {
    "script": "the hand-written pilot",
    "fighters": "founds the fighters family",
    "followers": "founds the followers family",
    "scratch": "the scratch line",
}


def load() -> dict[str, dict]:
    members: dict[str, dict] = {}
    for path in sorted(REPO.glob("lab/population/*/members/*.json")):
        member = json.loads(path.read_text())
        if member["id"] in members:
            raise ValueError(f"member {member['id']} is in two seasons")
        members[member["id"]] = member
    return members


def archived_kind(member: dict) -> str:
    """Which of the note's three kinds an archived member is."""
    reason = member.get("archived_reason", "")
    if reason.startswith("Pre-population pilot"):
        return "older"
    if "drill gate" in reason:
        return "gate"
    if "WAR cull" in reason or "founder cap" in reason:
        return "war"
    raise ValueError(f"{member['id']}: archived for a reason the note does not name: {reason!r}")


def sort_key(member: dict) -> tuple[str, str]:
    """Children in the order they were made: first drill or rating date, else run date."""
    dates = [d["date"] for d in member.get("drills", [])] + [r["date"] for r in member.get("ratings", [])]
    checkpoint = member.get("checkpoint", "")
    run_date = checkpoint.split("/")[2][:10] if checkpoint.startswith("lab/runs/") else "0000"
    return (min([run_date] + dates), member["id"])


def main() -> None:
    members = load()
    children: dict[str, list[str]] = {}
    roots: list[str] = []
    for mid, m in members.items():
        parent = m.get("parent", "")
        if mid == "script":
            roots.append(mid)
        elif not parent or parent == mid:
            # No parent but the script's own line: trained from random weights.
            children.setdefault(RANDOM, []).append(mid)
        else:
            if parent not in members:
                raise ValueError(f"{mid}: parent {parent} has no record")
            children.setdefault(parent, []).append(mid)
    for kids in children.values():
        kids.sort(key=lambda k: sort_key(members[k]))
    roots.sort()
    if RANDOM in children:
        roots.append(RANDOM)

    # Depth-first rows. A lone child stays in its parent's lane, so a straight line of
    # descent reads as one column; brothers and sisters step one lane right.
    rows: list[tuple[str, int, str]] = []  # (id, lane, parent)

    def walk(node: str, lane: int, parent: str) -> None:
        rows.append((node, lane, parent))
        kids = children.get(node, [])
        child_lane = lane if len(kids) == 1 else lane + 1
        for kid in kids:
            walk(kid, child_lane, node)

    for root in roots:
        walk(root, 0, "")

    y_of = {node: TOP + i * ROW for i, (node, _, _) in enumerate(rows)}
    x_of = {node: X0 + lane * LANE for node, lane, _ in rows}
    kinds = {mid: archived_kind(m) for mid, m in members.items() if m["status"] == "archived"}
    founders = {mid for mid, m in members.items() if m.get("founder") == mid}

    body: list[str] = []
    lines: list[str] = []
    for node, _, parent in rows:
        if not parent:
            continue
        px, py = x_of[parent], y_of[parent]
        cx, cy = x_of[node], y_of[node]
        if px == cx:
            lines.append(f"M{px:.0f},{py + 3.5:.1f} V{cy - 3.5:.1f}")
        else:
            lines.append(f"M{px:.0f},{py + 3.5:.1f} V{cy - 3:.1f} Q{px:.0f},{cy:.1f} {px + 3:.0f},{cy:.1f} H{cx - 3.5:.1f}")
    body.append(f'  <path class="dg-line" d="{" ".join(lines)}" />')

    for node, _, _ in rows:
        x, y = x_of[node], y_of[node]
        faint = " dg-faint" if node in kinds else ""
        if node == RANDOM:
            body.append(f'  <rect class="box" x="{x - 3.5:.1f}" y="{y - 3.5:.1f}" width="7" height="7" />')
            body.append(f'  <text class="dg-small" x="{x + 8:.1f}" y="{y + 3.5:.1f}">random weights, no parent</text>')
            continue
        # Archived shows in the mark only (an open dot), so every name stays legible.
        dot = "box" if node in kinds else "dg-fill-fg"
        body.append(f'  <circle class="{dot}" cx="{x:.1f}" cy="{y:.1f}" r="3" />')
        strong = " dg-label--strong" if node in founders else ""
        label = "the script" if node == "script" else node
        body.append(f'  <text class="dg-small{strong}" x="{x + 8:.1f}" y="{y + 3.5:.1f}">{label}</text>')
        if node in founders:
            note = FAMILY_NOTES[members[node]["family"]]
            body.append(f'  <text class="dg-small" x="340" y="{y + 3.5:.1f}" text-anchor="end">{note}</text>')

    end = TOP + (len(rows) - 1) * ROW
    counts = {k: sum(1 for v in kinds.values() if v == k) for k in ("older", "gate", "war")}
    gate_ids = sorted(m for m, k in kinds.items() if k == "gate")
    foot_y = end + 30
    foot = [
        f'  <path class="dg-line" d="M20,{foot_y - 14:.0f} H340" />',
        f'  <text class="dg-small" x="20" y="{foot_y:.0f}">Archived meant different things by date. The</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 13:.0f}">{counts["older"]} older pilots, from before the families, are kept as</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 26:.0f}">ancestors and opponents. {", ".join(gate_ids)} failed the</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 39:.0f}">order gate (pass marks on order drills). The other</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 52:.0f}">{counts["war"]} were dropped after a WAR rating (wins above</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 65:.0f}">replacement, from 9 November), mostly to keep one</text>',
        f'  <text class="dg-small" x="20" y="{foot_y + 78:.0f}">founder\'s line to four active pilots.</text>',
    ]
    height = int(foot_y + 78 + 12)

    active = sum(1 for m in members.values() if m["status"] == "active")
    head = [
        '  <text class="dg-label dg-label--strong" x="20" y="24">The pilot family tree</text>',
        f'  <text class="dg-small" x="20" y="41">All {len(members)} pilots in the records. Each is joined to the</text>',
        '  <text class="dg-small" x="20" y="54">pilot it was trained from: follow its line up and left</text>',
        '  <text class="dg-small" x="20" y="67">to the parent. A lone child sits straight below, and</text>',
        '  <text class="dg-small" x="20" y="80">a parent\'s children step one place right. Row order</text>',
        '  <text class="dg-small" x="20" y="93">is not time or skill. Most names end with the round</text>',
        '  <text class="dg-small" x="20" y="106">of training (update) the pilot was saved at.</text>',
        '  <circle class="dg-fill-fg" cx="26" cy="128" r="3" />',
        '  <text class="dg-small" x="34" y="131.5">active</text>',
        '  <circle class="box" cx="90" cy="128" r="3" />',
        '  <text class="dg-small" x="98" y="131.5">archived (see the note at the end)</text>',
        '  <text class="dg-small dg-label--strong" x="20" y="150">Bold: a founder, the first pilot of a named family.</text>',
        f'  <text class="dg-small" x="20" y="167">{active} active, {len(kinds)} archived, as of the latest record.</text>',
    ]

    def describe(node: str, lane: int, parent: str) -> str:
        if node == RANDOM:
            return "Random weights, with no parent."
        status = " (archived)" if node in kinds else ""
        founder = ", a founder" if node in founders else ""
        origin = f"trained from {parent}" if parent and parent != RANDOM else (
            "from random weights" if parent == RANDOM else "the root"
        )
        name = "The script" if node == "script" else node
        return f"{name}{status}{founder}, {origin}."

    desc = (
        f"A family tree of all {len(members)} pilots in the lab's records, read top to "
        "bottom, each joined by a line to the pilot it was trained from. A lone child "
        "continues straight down, and brothers and sisters step one place right. "
        f"Founders, the first pilots of the named families, are in bold. Archived pilots "
        f"have an open dot: {active} active and "
        f"{len(kinds)} archived. The rows in order: "
        + " ".join(describe(*r) for r in rows)
        + f" A note says archived meant different things by date: the {counts['older']} "
        "older pilots from before the families are kept as ancestors and opponents,"
        f" {', '.join(gate_ids)} failed the order gate, and the other {counts['war']} "
        "were dropped after a rating by wins above replacement (WAR, from 9 November), mostly to keep one founder's line to four "
        "active pilots."
    )
    svg = [
        f'<svg class="diagram" viewBox="0 0 360 {height}" role="img" aria-labelledby="{NAME}-title {NAME}-desc">',
        f'  <title id="{NAME}-title">The pilot family tree</title>',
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
    print(f"wrote {OUT} ({height} high, {len(rows)} rows, max lane {max(l for _, l, _ in rows)})")


if __name__ == "__main__":
    main()
