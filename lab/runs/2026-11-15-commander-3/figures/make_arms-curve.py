"""Draw figures/arms-curve.svg: the three commander arms through the night.

Inputs: each arm's training log, ``<arm>/log.jsonl`` for ``followers``,
``followers_ent01`` and ``live`` (one JSON object per update). These logs are not in git;
the script reads the laptop's copies in the run directory, where the night wrote them.

Per update the log gives ``ordered_share`` (the share of the learner's ship-seconds under
an order) and ``win_unseen`` over ``n_unseen`` training matches against the unseen side
(the scripted commander with its orders hidden). About 67 such matches an update are too
few to plot alone, so each point is the mean over the 25 updates up to and including it:
win rates weighted by matches, the ordered share a plain mean. The first point, at update
25, is the entry's "first 25 updates" (0.28 and 0.38) and the last the "last" numbers
(about 0.48). These are training matches, not the morning's eval.

Run: uv run python lab/runs/2026-11-15-commander-3/figures/make_arms-curve.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
OUT = HERE / "arms-curve.svg"
NAME = "arms-curve"
WINDOW = 25

# (arm directory, label, stroke classes). The two quiet arms solid, the noisy one dashed.
ARMS = (
    ("followers", "followers", "dg-curve"),
    ("live", "live", "dg-curve dg-curve-soft"),
    ("followers_ent01", "noisy arm", "dg-curve dg-curve-soft dg-dash"),
)

X0, X1 = 44.0, 282.0
U_MAX = 240.0
ORD_HI = 0.6
ORD_TOP, ORD_BOTTOM = 116.0, 236.0
WIN_LO, WIN_HI = 0.2, 0.6
WIN_TOP, WIN_BOTTOM = 296.0, 416.0


def load(arm: str) -> list[dict]:
    path = RUN / arm / "log.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    if [r["update"] for r in rows] != list(range(1, len(rows) + 1)):
        raise ValueError(f"{path}: updates are not 1..{len(rows)} in order")
    return rows


def smooth(rows: list[dict]) -> list[tuple[int, float, float]]:
    """(update, ordered share, win rate against unseen) over a trailing window."""
    out = []
    for i in range(WINDOW - 1, len(rows)):
        win = rows[i - WINDOW + 1 : i + 1]
        n = sum(r["n_unseen"] for r in win)
        wins = sum(r["win_unseen"] * r["n_unseen"] for r in win) / n
        share = sum(r["ordered_share"] for r in win) / WINDOW
        out.append((rows[i]["update"], share, wins))
    return out


def px(update: float) -> float:
    return X0 + (X1 - X0) * update / U_MAX


def py_ord(share: float) -> float:
    return ORD_BOTTOM - (ORD_BOTTOM - ORD_TOP) * share / ORD_HI


def py_win(p: float) -> float:
    return WIN_BOTTOM - (WIN_BOTTOM - WIN_TOP) * (p - WIN_LO) / (WIN_HI - WIN_LO)


def f1(v: float) -> str:
    return f"{v:.1f}"


def path_d(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in points)


def spread(ys: list[float], gap: float) -> list[float]:
    """Push end labels apart vertically so none is closer than ``gap`` to the next."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    placed = [ys[i] for i in order]
    for k in range(1, len(placed)):
        placed[k] = max(placed[k], placed[k - 1] + gap)
    shift = (sum(placed) - sum(ys[i] for i in order)) / len(placed)
    out = [0.0] * len(ys)
    for k, i in enumerate(order):
        out[i] = placed[k] - shift
    return out


def main() -> None:
    curves = {arm: smooth(load(arm)) for arm, _, _ in ARMS}
    o: list[str] = []
    add = o.append

    parts = []
    for arm, label, _ in ARMS:
        c = curves[arm]
        parts.append(
            f"{label}: under an order {100 * c[0][1]:.0f}% at update {c[0][0]} and "
            f"{100 * c[-1][1]:.0f}% at update {c[-1][0]}, win rate {c[0][2]:.2f} then "
            f"{c[-1][2]:.2f}"
        )
    desc = (
        "Two stacked charts share one horizontal axis, updates of training from 0 to 240, "
        "with ticks every 50. Each point is the mean over the last 25 updates, so the lines "
        "start at update 25. Three lines: followers thick and solid, live thinner with small "
        "squares and labelled at its end, update 197, where that arm stopped, and the noisy "
        "arm dashed. The top chart is the share of the commander's "
        "ship time under an order, from 0 to 60%. The bottom chart is its win rate in "
        "training matches against the unseen side, from 0.2 to 0.6, with a dashed line at "
        "0.5 labelled even. " + ". ".join(parts) + ". The two quiet arms' ordering falls "
        "while their wins rise. The noisy arm keeps ordering about half the time and stays "
        "far below even."
    )
    add(f'<svg class="diagram" viewBox="0 0 360 476" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">')
    add(f'  <title id="{NAME}-title">The three arms through the night</title>')
    add(f'  <desc id="{NAME}-desc">{desc}</desc>')
    add("")
    add('  <text class="dg-label dg-label--strong" x="20" y="24">The three arms through the night</text>')
    add('  <text class="dg-small" x="20" y="41">From each arm\'s training matches. Each point is</text>')
    add('  <text class="dg-small" x="20" y="54">the mean over the last 25 updates. The noisy arm</text>')
    add('  <text class="dg-small" x="20" y="67">had the larger push to keep its choices random.</text>')
    add("")

    def panel(title: str, top: float, bottom: float, ticks, ylab, y_of, idx: int) -> None:
        add(f'  <text class="dg-label dg-label--strong" x="20" y="{f1(top - 16)}">{title}</text>')
        grid = " ".join(f"M{f1(X0)},{f1(y_of(v))} H{f1(X1)}" for v in ticks[1:])
        add(f'  <path class="dg-grid" d="{grid}" />')
        add(f'  <path class="dg-line" d="M{f1(X0)},{f1(top)} V{f1(bottom)} H{f1(X1)}" />')
        for v in ticks:
            add(f'  <text class="dg-small" x="{f1(X0 - 6)}" y="{f1(y_of(v) + 3)}" text-anchor="end">{ylab(v)}</text>')
        ends = []
        for arm, label, cls in ARMS:
            c = curves[arm]
            add(f'  <path class="{cls}" d="{path_d([(px(r[0]), y_of(r[idx])) for r in c])}" />')
            ex, ey = px(c[-1][0]), y_of(c[-1][idx])
            if arm == "live":
                # Squares mark the thin line, and its label sits at its end: it stopped
                # at update 197, short of the others.
                marks = " ".join(f"M{f1(px(r[0]) - 1.6)},{f1(y_of(r[idx]) - 1.6)} h3.2 v3.2 h-3.2 Z"
                                 for r in c if r[0] % 25 == 0)
                add(f'  <path class="dg-fill-fg" d="{marks} M{f1(ex - 2.2)},{f1(ey - 2.2)} h4.4 v4.4 h-4.4 Z" />')
                if idx == 1:
                    add(f'  <text class="dg-small" x="{f1(ex)}" y="{f1(ey - 8)}" text-anchor="end">live, to update {c[-1][0]}</text>')
                else:
                    # Below, the line is crowded, so the label sits over its early stretch.
                    at = next(r for r in c if r[0] == 62)
                    add(f'  <text class="dg-small" x="{f1(px(62))}" y="{f1(y_of(at[idx]) - 8)}" text-anchor="middle">live</text>')
                continue
            add(f'  <circle class="dg-arrow" cx="{f1(ex)}" cy="{f1(ey)}" r="2" />')
            ends.append((label, ey))
        label_ys = spread([y for _, y in ends], 13.0)
        for (label, _), y in zip(ends, label_ys):
            add(f'  <text class="dg-small" x="{f1(X1 + 6)}" y="{f1(y + 3)}">{label}</text>')

    panel("Share of ship time under an order", ORD_TOP, ORD_BOTTOM, (0.0, 0.2, 0.4, 0.6),
          lambda v: f"{100 * v:.0f}%", py_ord, 1)
    add("")
    panel("Win rate against the unseen side", WIN_TOP, WIN_BOTTOM, (0.2, 0.3, 0.4, 0.5, 0.6),
          lambda v: f"{v:g}", py_win, 2)
    add(f'  <path class="dg-line dg-dash" d="M{f1(X0)},{f1(py_win(0.5))} H{f1(X1)}" />')
    add(f'  <text class="dg-small" x="{f1(X0 + 4)}" y="{f1(py_win(0.5) - 5)}">even</text>')
    ticks = " ".join(f"M{f1(px(u))},{f1(WIN_BOTTOM)} V{f1(WIN_BOTTOM + 5)}" for u in range(0, 241, 50))
    add(f'  <path class="dg-line" d="{ticks}" />')
    for u in range(0, 241, 50):
        add(f'  <text class="dg-small" x="{f1(px(u))}" y="{f1(WIN_BOTTOM + 18)}" text-anchor="middle">{u}</text>')
    add(f'  <text class="dg-small" x="{f1((X0 + X1) / 2)}" y="{f1(WIN_BOTTOM + 36)}" text-anchor="middle">updates of training</text>')
    add("</svg>")
    OUT.write_text("\n".join(o) + "\n")
    print(f"wrote {OUT}")
    for arm, _, _ in ARMS:
        c = curves[arm]
        print(f"  {arm}: first {c[0]}, last {c[-1]}")


if __name__ == "__main__":
    main()
