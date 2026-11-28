"""Draw figures/long-run-curve.svg: the long commander run's curve, update by update.

Inputs, read from the run directory:
- ``eval/unseen_<U>.json`` (rlf.eval.commander/1), one per 100th update from 100 to
  7100, written by ``eval_loop.sh``: the learner's checkpoint against ``unseen`` (the
  scripted commander with its orders hidden), 192 matches a mission over the four
  missions, 768 a checkpoint. ``score_a`` is the win rate (a draw counts half) and
  ``orders_a.ordered_share`` the share of the learner's ship time under an order. The
  files past update 800 were written on Beast; they are copied from there into
  ``eval/`` (scp 192.168.50.202:~/code/rl-fighter/lab/runs/2026-11-21-commander-long/eval/).
- ``final/7149_vs_unseen.json``: the last checkpoint, 576 matches a mission (2,304),
  copied from Beast's ``final/`` the same way.

The band is each checkpoint's 95% margin, 1.96 * sqrt(p (1 - p) / n), about +-0.035 at
768 matches, as the entry states. The thick segments are the means over the stretches of
the entry's table (100 to 1,200, 1,300 to 1,900, then each thousand), so they match its
numbers. The trainer fixes landed at update 1235 (plan.md).

Run: uv run python lab/runs/2026-11-21-commander-long/figures/make_long-run-curve.py
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = HERE.parent
OUT = HERE / "long-run-curve.svg"
NAME = "long-run-curve"

FIX_UPDATE = 1235
LAST_UPDATE = 7149
STRETCHES = ((100, 1200), (1300, 1900), (2000, 2900), (3000, 3900), (4000, 4900),
             (5000, 5900), (6000, 7100))

X0, X1 = 44.0, 336.0
U_MAX = 7200.0
WIN_LO, WIN_HI = 0.35, 0.60
WIN_TOP, WIN_BOTTOM = 112.0, 272.0
ORD_HI = 0.40
ORD_TOP, ORD_BOTTOM = 330.0, 440.0


def load_checkpoints() -> list[tuple[int, float, float, int]]:
    """(update, win rate, share under an order, matches) for every eval, by update."""
    rows = []
    for path in (RUN / "eval").glob("unseen_*.json"):
        match = re.fullmatch(r"unseen_(\d+)\.json", path.name)
        if match is None:
            continue
        data = json.loads(path.read_text())
        if data["schema"] != "rlf.eval.commander/1" or data["b"] != "unseen":
            raise ValueError(f"{path.name}: not a commander eval against unseen")
        n = sum(m["n"] for m in data["missions"].values())
        rows.append((int(match.group(1)), data["score_a"],
                     data["orders_a"]["ordered_share"], n))
    rows.sort()
    expected = list(range(100, 7200, 100))
    if [r[0] for r in rows] != expected:
        missing = sorted(set(expected) - {r[0] for r in rows})
        raise FileNotFoundError(f"evals missing for updates {missing}; copy them from Beast")
    return rows


def load_final() -> tuple[float, int]:
    data = json.loads((RUN / "final" / f"{LAST_UPDATE}_vs_unseen.json").read_text())
    if data["b"] != "unseen":
        raise ValueError("final eval is not against unseen")
    return data["score_a"], sum(m["n"] for m in data["missions"].values())


def margin(p: float, n: int) -> float:
    return 1.96 * math.sqrt(p * (1.0 - p) / n)


def px(update: float) -> float:
    return X0 + (X1 - X0) * update / U_MAX


def py_win(p: float) -> float:
    return WIN_BOTTOM - (WIN_BOTTOM - WIN_TOP) * (p - WIN_LO) / (WIN_HI - WIN_LO)


def py_ord(share: float) -> float:
    return ORD_BOTTOM - (ORD_BOTTOM - ORD_TOP) * share / ORD_HI


def f1(v: float) -> str:
    return f"{v:.1f}"


def path_d(points: list[tuple[float, float]]) -> str:
    return "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in points)


def pct(share: float) -> str:
    v = 100.0 * share
    return f"{v:.1f}%" if v < 10 else f"{v:.0f}%"


def main() -> None:
    rows = load_checkpoints()
    final_p, final_n = load_final()
    means = []
    for lo, hi in STRETCHES:
        sel = [r for r in rows if lo <= r[0] <= hi]
        means.append((lo, hi, sum(r[1] for r in sel) / len(sel), sum(r[2] for r in sel) / len(sel)))
    n_each = rows[0][3]
    if any(r[3] != n_each for r in rows):
        raise ValueError("checkpoints were not all measured on the same number of matches")
    avg_margin = sum(margin(r[1], r[3]) for r in rows) / len(rows)

    upper = [(px(u), py_win(p + margin(p, n))) for u, p, _, n in rows]
    lower = [(px(u), py_win(p - margin(p, n))) for u, p, _, n in reversed(rows)]
    band = path_d(upper + lower) + " Z"
    win_line = path_d([(px(u), py_win(p)) for u, p, _, _ in rows])
    ord_line = path_d([(px(u), py_ord(s)) for u, _, s, _ in rows])
    win_means = " ".join(f"M{f1(px(lo))},{f1(py_win(w))} H{f1(px(hi))}" for lo, hi, w, _ in means)
    ord_means = " ".join(f"M{f1(px(lo))},{f1(py_ord(s))} H{f1(px(hi))}" for lo, hi, _, s in means)
    first, dip, last = means[0], means[1], means[-1]
    peak_u, _, peak_s, _ = max(rows, key=lambda r: r[2])
    fx = px(FIX_UPDATE)
    final_x, final_y = px(LAST_UPDATE), py_win(final_p)
    final_m = margin(final_p, final_n)

    o: list[str] = []
    add = o.append
    desc = (
        f"Two stacked charts share one horizontal axis, updates of training from 0 to "
        f"{LAST_UPDATE:,}, with ticks at 0, 2,000, 4,000 and 6,000. Every 100th update "
        f"played {n_each} matches against the side with no orders. A dashed vertical line "
        f"at update {FIX_UPDATE:,} marks the three trainer fixes. The top chart is the win "
        f"rate against the side with no orders, on a scale from 0.35 to 0.6, with a dashed "
        f"line at 0.5 labelled even. A thin line joins the checkpoints, inside a shaded band "
        f"for the margin of error, about plus or minus {avg_margin:.3f}. Thick segments give "
        f"the mean over each stretch of the table: {first[2]:.3f} from update 100 to 1,200, "
        f"{dip[2]:.3f} from 1,300 to 1,900 just after the fixes, then "
        + ", ".join(f"{m[2]:.3f}" for m in means[2:-1])
        + f" for each thousand updates after, and {last[2]:.3f} from 6,000 to 7,100. A dot "
        f"with an error bar, its margin of error, marks the last checkpoint, update {LAST_UPDATE:,}, measured on "
        f"{final_n:,} matches: {final_p:.3f}. The bottom chart is the share of its ships' "
        f"time under an order, on a scale from 0 to 40%. It averages {pct(first[3])} before "
        f"the fixes, jumps to {pct(dip[3])} from 1,300 to 1,900, with one checkpoint at "
        f"{pct(peak_s)} at update {peak_u:,}, then falls to {pct(last[3])} from 6,000 on."
    )
    add(f'<svg class="diagram" viewBox="0 0 360 486" role="img" '
        f'aria-labelledby="{NAME}-title {NAME}-desc">')
    add(f'  <title id="{NAME}-title">The long run, update by update</title>')
    add(f'  <desc id="{NAME}-desc">{desc}</desc>')
    add("")
    add('  <text class="dg-label dg-label--strong" x="20" y="24">The long run, update by update</text>')
    add(f'  <text class="dg-small" x="20" y="41">Every 100 updates, {n_each} matches against no orders.</text>')
    add('  <text class="dg-small" x="20" y="54">Thin lines join those tests. Thick segments show</text>')
    add('  <text class="dg-small" x="20" y="67">the table\'s averages. The shaded band is the</text>')
    add('  <text class="dg-small" x="20" y="80">margin of error.</text>')
    add("")
    # Top panel: win rate.
    add('  <text class="dg-label dg-label--strong" x="20" y="96">Win rate against no orders</text>')
    grid = " ".join(f"M{f1(X0)},{f1(py_win(v))} H{f1(X1)}" for v in (0.4, 0.6))
    add(f'  <path class="dg-grid" d="{grid}" />')
    add(f'  <path class="dg-line dg-dash" d="M{f1(X0)},{f1(py_win(0.5))} H{f1(X1)}" />')
    add(f'  <path class="dg-line" d="M{f1(X0)},{f1(WIN_TOP)} V{f1(WIN_BOTTOM)} H{f1(X1)}" />')
    for v in (0.4, 0.5, 0.6):
        add(f'  <text class="dg-small" x="{f1(X0 - 6)}" y="{f1(py_win(v) + 3)}" text-anchor="end">{v:g}</text>')
    add(f'  <path class="dg-band" d="{band}" />')
    add(f'  <path class="dg-curve dg-curve-soft" d="{win_line}" />')
    add(f'  <path class="dg-curve" d="{win_means}" />')
    add(f'  <path class="dg-line" d="M{f1(final_x)},{f1(py_win(final_p + final_m))} V{f1(py_win(final_p - final_m))}" />')
    add(f'  <circle class="dg-arrow" cx="{f1(final_x)}" cy="{f1(final_y)}" r="2.5" />')
    add(f'  <text class="dg-small" x="{f1(X0 - 6)}" y="{f1(py_win(0.5) + 16)}" text-anchor="end">even</text>')
    add(f'  <text class="dg-num" x="{f1(px(650))}" y="{f1(py_win(0.37) + 4)}" text-anchor="middle">{first[2]:.3f}</text>')
    add(f'  <text class="dg-num" x="{f1(px(1700))}" y="{f1(py_win(0.374) + 30)}" text-anchor="middle">{dip[2]:.3f}</text>')
    add(f'  <text class="dg-num" x="{f1(px(6550))}" y="{f1(py_win(0.41) + 4)}" text-anchor="middle">{last[2]:.3f}</text>')
    add(f'  <text class="dg-small" x="{f1(X1 - 4)}" y="{f1(py_win(final_p + final_m) - 26)}" text-anchor="end">update {LAST_UPDATE:,}: {final_p:.3f}</text>')
    add(f'  <text class="dg-small" x="{f1(X1 - 4)}" y="{f1(py_win(final_p + final_m) - 13)}" text-anchor="end">{final_n:,} matches</text>')
    add("")
    # Bottom panel: share of ship time under an order.
    add(f'  <text class="dg-label dg-label--strong" x="20" y="{f1(ORD_TOP - 16)}">Share of ship time under an order</text>')
    grid = " ".join(f"M{f1(X0)},{f1(py_ord(v))} H{f1(X1)}" for v in (0.2, 0.4))
    add(f'  <path class="dg-grid" d="{grid}" />')
    add(f'  <path class="dg-line" d="M{f1(X0)},{f1(ORD_TOP)} V{f1(ORD_BOTTOM)} H{f1(X1)}" />')
    for v in (0.0, 0.2, 0.4):
        add(f'  <text class="dg-small" x="{f1(X0 - 6)}" y="{f1(py_ord(v) + 3)}" text-anchor="end">{100 * v:.0f}%</text>')
    add(f'  <path class="dg-curve dg-curve-soft" d="{ord_line}" />')
    add(f'  <path class="dg-curve" d="{ord_means}" />')
    add(f'  <text class="dg-num" x="{f1(px(650))}" y="{f1(py_ord(0.175))}" text-anchor="middle">{pct(first[3])}</text>')
    add(f'  <text class="dg-num" x="{f1(px(1600) + 22)}" y="{f1(py_ord(dip[3]) + 4)}">{pct(dip[3])}</text>')
    add(f'  <text class="dg-num" x="{f1(px(6550))}" y="{f1(py_ord(last[3]) - 10)}" text-anchor="middle">{pct(last[3])}</text>')
    add("")
    # The fixes, across both panels, and the shared axis.
    add(f'  <path class="dg-line dg-dash" d="M{f1(fx)},{f1(WIN_TOP - 2)} V{f1(WIN_BOTTOM)} M{f1(fx)},{f1(ORD_TOP)} V{f1(ORD_BOTTOM)}" />')
    add(f'  <text class="dg-small" x="{f1(fx + 4)}" y="{f1(WIN_TOP + 8)}">fixes at update {FIX_UPDATE:,}</text>')
    ticks = " ".join(f"M{f1(px(u))},{f1(ORD_BOTTOM)} V{f1(ORD_BOTTOM + 5)}" for u in (0, 2000, 4000, 6000))
    add(f'  <path class="dg-line" d="{ticks}" />')
    for u in (0, 2000, 4000, 6000):
        add(f'  <text class="dg-small" x="{f1(px(u))}" y="{f1(ORD_BOTTOM + 18)}" text-anchor="middle">{u:,}</text>')
    add(f'  <text class="dg-small" x="{f1((X0 + X1) / 2)}" y="{f1(ORD_BOTTOM + 36)}" text-anchor="middle">updates of training</text>')
    add("</svg>")
    OUT.write_text("\n".join(o) + "\n")
    print(f"wrote {OUT}")
    for lo, hi, w, s in means:
        print(f"  {lo}-{hi}: wins {w:.3f}, under an order {100 * s:.1f}%")
    print(f"  final {final_p:.3f} +- {final_m:.3f} on {final_n}; mean margin {avg_margin:.3f}")


if __name__ == "__main__":
    main()
