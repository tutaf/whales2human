"""Does the rule of #1338 name the right whale when we know who made the doubly listed clicks?

maker_close.py clall.txt FOLDER     FOLDER holds click_maker.py of #1338 at commit 4416e42

Rules and thresholds: plan.md. Prints no click times. Needs numpy.
"""
import hashlib
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

RULE = "1ff333b88ec549818d28f7851844977b204e38efd28d469a57858a02b2a2760c"
source = Path(sys.argv[2]) / "click_maker.py"
assert hashlib.sha256(source.read_bytes()).hexdigest() == RULE, "a different click_maker.py"
sys.path.insert(0, sys.argv[2])
import click_maker as cm  # noqa: E402

SIDE = 400.0


def onsets(t, shared):
    """(first click, silence before it) for each clean start after at least 120 s of silence."""
    out = []
    for k in np.flatnonzero(np.diff(t) >= 120) + 1:
        busy = np.searchsorted(t, t[k] + 60) - k >= 20
        clean = not len(shared) or np.abs(shared - t[k]).min() > 600
        if busy and clean:
            out.append((t[k], t[k] - t[k - 1]))
    return out


def around(t, zero):
    return t[(t > zero - SIDE) & (t < zero + 2 * SIDE)] - zero


def listed(t, miss, rng):
    return t[rng.random(len(t)) >= miss]


def copied(train, until, rng, start=0.0):
    """The part of another whale's train that also lands on this list."""
    part = train[(train >= start) & (train < until)]
    return part + rng.normal(0, 1e-4, len(part)) + rng.uniform(-.15, .15)


def judge(lists, truth, rng):
    """Names given to the shared stretches of two lists, as right, wrong or none. truth: index of the maker, or None."""
    order = rng.permutation(2)
    x, y = lists[order[0]], lists[order[1]]
    names = [cm.maker(x, y, b) for b in cm.bouts(x, y)]
    said = [None if n is None else order[{"a": 0, "b": 1}[n]] for n in names]
    return ["none" if s is None else "right" if s == truth else "wrong" for s in said]


def world_a(maker, other, rng, miss=.01, middle=False):
    (tm, m0, _), (tl, l0, quiet) = maker, other
    lag = rng.uniform(20, min(300, quiet - 5))
    train, own = around(tm, m0), around(tl, l0) + lag
    begin = rng.uniform(0, lag - 15) if middle else 0.0
    twin = copied(train, lag, rng, begin)
    return judge((listed(train, miss, rng), listed(np.sort(np.r_[own, twin]), miss, rng)), 0, rng)


def world_b(one, two, third, rng, miss=.01):
    train, lists = around(third[0], third[1]), []
    for t, zero, quiet in (one, two):
        lag = rng.uniform(20, min(300, quiet - 5))
        lists.append(listed(np.sort(np.r_[around(t, zero) + lag, copied(train, lag, rng)]), miss, rng))
    return judge(lists, None, rng)


def world_0(one, two, rng):
    return judge((around(one[0], one[1]), around(two[0], two[1]) + rng.uniform(20, 115)), None, rng)


def tell(label, got, rng, truth=True):
    """got: list of (date, answers per made-up case)."""
    dates = sorted({d for d, _ in got})
    n = np.array([[sum(a.count(k) for d, a in got if d == day) for k in ("right", "wrong", "none")] for day in dates])
    total, cases = n.sum(0), len(got)
    named = total[:2].sum()
    pick = n[rng.integers(0, len(dates), (9999, len(dates)))].sum(1)
    print(f"{label}: {cases} cases, {total.sum()} stretches, {named} named ({named / total.sum():.1%})", end="")
    if truth:
        low, high = np.nanpercentile(pick[:, 0] / pick[:, :2].sum(1), [2.5, 97.5])
        print(f"; right {total[0]} of {named} = {total[0] / named:.1%} (95% {low:.1%} to {high:.1%})")
        return total[0] / named, low, named / total.sum(), dict(zip(dates, n.tolist()))
    low, high = np.percentile(pick[:, :2].sum(1) / pick.sum(1), [2.5, 97.5])
    print(f" (95% {low:.1%} to {high:.1%})")
    return named / total.sum(), dict(zip(dates, n.tolist()))


def pair(k, start):
    """Every made-up case of one pair, with its own seed."""
    rng, (a, b, _) = np.random.default_rng([20261222, k]), cm.CLOSE[k]
    day, runs = a[:8], {w: [] for w in ("A", "A5", "Amid", "B", "0")}
    away = [o for t in start if t[:8] != day for o in start[t]]
    for x in start[a]:
        for y in start[b]:
            for _ in range(2):
                for m, l in ((x, y), (y, x)):
                    runs["A"].append((day, world_a(m, l, rng)))
                    runs["A5"].append((day, world_a(m, l, rng, miss=.05)))
                    runs["Amid"].append((day, world_a(m, l, rng, middle=True)))
                runs["B"].append((day, world_b(x, y, away[rng.integers(len(away))], rng)))
                runs["0"].append((day, world_0(x, y, rng)))
    return runs


def main():
    rng = np.random.default_rng(20261222)
    clicks = cm.read(sys.argv[1])
    start = {}
    for a, b, offset in cm.CLOSE:
        ta, tb = clicks[a][0], clicks[b][0]
        both = [x for x in cm.bouts(ta, tb + offset)]
        sa = np.concatenate([x[:, 0] for x in both]) if both else np.array([])
        sb = np.concatenate([x.sum(1) for x in both]) - offset if both else np.array([])
        start[a] = [(ta, *o) for o in onsets(ta, sa)]
        start[b] = [(tb, *o) for o in onsets(tb, sb)]
        print(f"{a} {b[-1]}: clean onsets {len(start[a])} and {len(start[b])}")
    with Pool(len(cm.CLOSE)) as pool:
        parts = pool.starmap(pair, [(k, start) for k in range(len(cm.CLOSE))])
    runs = {k: [x for part in parts for x in part[k]] for k in parts[0]}
    print("\nworld 0, nothing copied: shared stretches found", sum(len(a) for _, a in runs["0"]), "in", len(runs["0"]), "cases")
    share, low, named, each = tell("world A, tagged maker", runs["A"], rng)
    false, each_b = tell("world B, third whale", runs["B"], rng, truth=False)
    print(f"\nright one of two tagged whales: {'YES' if share >= .95 and low >= .9 and named >= .5 else 'NO'}")
    print(f"silent for a third whale: {'YES' if false <= .1 else 'NO'}")
    print("\nno vote")
    tell("  A, 5% of clicks missed", runs["A5"], rng)
    tell("  A, copy starts mid-train", runs["Amid"], rng)
    for d in each:
        r, w, n = each[d]
        r2, w2, n2 = each_b[d]
        print(f"  {d}: A right {r}, wrong {w}, no name {n}; B named {w2}, no name {n2}")


if __name__ == "__main__":
    main()
