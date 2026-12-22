"""Post hoc, written after maker_close.py was scored: why world A failed, and whether a small change helps.

posthoc.py clall.txt FOLDER     as maker_close.py

The change: a gap of two or three beats counts as missed clicks and not as a break. So a list "breaks" only
if its gap is far from one, two and three beats, and "keeps" its pace only at one beat, as before.
Prints no click times.
"""
import multiprocessing
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maker_close as mc  # noqa: E402
import click_maker as cm  # noqa: E402  (maker_close.py checks its hash)


def gaps(t, first, last):
    """Gap just outside each edge over the pace just inside it."""
    i, j = np.argmin(np.abs(t - first)), np.argmin(np.abs(t - last))
    return (((t[i] - t[i - 1]) / np.median(np.diff(t[i:i + 4])) if i >= 1 and i + 3 < len(t) else np.nan),
            ((t[j + 1] - t[j]) / np.median(np.diff(t[j - 3:j + 1])) if j >= 3 and j + 1 < len(t) else np.nan))


def tolerant(ta, tb, bout):
    (t0, d0), (t1, d1) = bout[0], bout[-1]
    votes = set()
    for a, b in zip(gaps(ta, t0, t1), gaps(tb, t0 + d0, t1 + d1)):
        for keep, other, name in ((a, b, "a"), (b, a, "b")):
            off = min(abs(np.log(other / k)) for k in (1, 2, 3))
            if abs(np.log(keep)) < cm.KEEPS and off > cm.BREAKS:
                votes.add(name)
    return votes.pop() if len(votes) == 1 else None


RULES = {"as in #1338": cm.maker, "tolerant": tolerant}
MISS = (0, .0025, .005, .0075, .01, .03)


def job(k, name, miss, start):
    """Right, wrong and no name for one pair and rule: world A at one miss rate, or world B."""
    a, b, _ = cm.CLOSE[k]
    cm.maker, got = RULES[name], []
    away = [o for t in start if t[:8] != a[:8] for o in start[t]]
    rng = np.random.default_rng([2 if miss == "B" else 1, k])
    for x in start[a]:
        for y in start[b]:
            if miss == "B":
                for _ in range(2):
                    got += mc.world_b(x, y, away[rng.integers(len(away))], rng)
            else:
                for m, l in ((x, y), (y, x)) * 2:
                    got += mc.world_a(m, l, rng, miss=miss)
    return [got.count(w) for w in ("right", "wrong", "none")]


def missing(clicks):
    """On real close stretches with a name: clicks on the other list that the named whale's own list lacks."""
    lacks = total = 0
    for a, b, offset in cm.CLOSE:
        ta, tb = clicks[a][0], clicks[b][0] + offset
        for x in cm.bouts(ta, tb):
            who = cm.maker(ta, tb, x)
            if who:
                y = x.sum(1)
                own, other, base, shift = (ta, tb, y, -1) if who == "a" else (tb, ta, x[:, 0], 1)
                part = other[(other >= base[0] - .001) & (other <= base[-1] + .001)]
                want = part + shift * np.interp(part, base, x[:, 1])
                lacks += sum(np.abs(own - w).min() > .03 for w in want)
                total += len(x)
    return lacks, total


def main():
    clicks, start = cm.read(sys.argv[1]), {}
    for a, b, offset in cm.CLOSE:
        ta, tb = clicks[a][0], clicks[b][0]
        both = cm.bouts(ta, tb + offset)
        start[a] = [(ta, *o) for o in mc.onsets(ta, np.concatenate([x[:, 0] for x in both]))]
        start[b] = [(tb, *o) for o in mc.onsets(tb, np.concatenate([x.sum(1) for x in both]) - offset)]
    lacks, total = missing(clicks)
    print(f"real close stretches with a name: the named whale's own list lacks {lacks} of {total} clicks ({lacks / total:.2%})")
    size = [len(start[a]) * len(start[b]) for a, b, _ in cm.CLOSE]
    jobs = sorted(((k, name, miss, start) for k in range(len(cm.CLOSE)) for name in RULES for miss in (*MISS, "B")), key=lambda q: -size[q[0]])
    with multiprocessing.get_context("fork").Pool(14) as pool:
        parts = pool.starmap(job, jobs, chunksize=1)
    count = {}
    for q, got in zip(jobs, parts):
        count[q[1:3]] = count.get(q[1:3], 0) + np.array(got)
    for name in RULES:
        print(f"\nrule {name}")
        for miss in (*MISS, "B"):
            r, w, n = count[name, miss]
            if miss == "B":
                print(f"  third whale: {w} of {w + n} named ({w / (w + n):.1%})")
            else:
                print(f"  each list misses {miss:.2%}: {r + w} of {r + w + n} named ({(r + w) / (r + w + n):.0%}), right {r / (r + w):.1%}")
    print()
    for name, rule in RULES.items():
        cm.maker = rule
        label, told, when, delay = cm.usable(clicks)
        share, p, _, _ = cm.score(label[told], when[told], cm.signs(when[told], delay[told]), np.random.default_rng(1))
        print(f"Norway pair, rule {name}: {told.sum()} of {len(told)} named, heard first by the named whale in {share:.1%} (best clock, p {p:.4f})")
        print("  real close stretches: " + "; ".join(f"{a[2:]}/{b[-1]} " + ", ".join(
            {"a": a[-1], "b": b[-1], None: "-"}[x] for x in cm.stretches(clicks, a, b, o)[0]) for a, b, o in cm.CLOSE))


if __name__ == "__main__":
    main()
