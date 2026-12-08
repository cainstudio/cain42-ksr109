#!/usr/bin/env python3
"""KSR-106 independent reproduction kit. Standard library only.

Re-implements the bucket-prior task and the partition-headroom test from scratch.
It imports no CAIN engine code. Run:

    python3 reproduce.py

Expected (24 seeds, deterministic):
  mod4 FIXED bucket prior  ~= 0.9965
  mod4 GLOBAL prior        ~= 0.0000
  mod5 FIXED mod4           ~= 0.2257
  mod5 ORACLE mod5          ~= 0.9549

Differences at the third decimal are acceptable; a different sign or a near-zero
FIXED score means the reproduction failed.
"""
import random

P = 251
DELTAS = [(1, 1), (2, 3), (3, 1), (0, 2), (4, 5)]
SEEDS = list(range(10601, 10625))
DEV = 20
TASKS = 12


def bucket(name, a):
    if name == "mod4": return a % 4
    if name == "mod5": return a % 5
    if name == "mod3": return a % 3
    if name == "highbit": return 1 if a >= 128 else 0
    if name == "popcount4": return bin(a).count("1") % 4
    raise ValueError(name)


def fit_affine(points):
    n = len(points)
    for i in range(min(n, 8)):
        x0, y0 = points[i]
        for j in range(i + 1, min(n, 8)):
            x1, y1 = points[j]
            if x0 % P == x1 % P:
                continue
            a = ((y1 - y0) % P) * pow((x1 - x0) % P, P - 2, P) % P
            b = (y0 - a * x0) % P
            if all((a * x + b) % P == y % P for x, y in points):
                return a, b
    return None


def make_task(rng, name):
    a1 = rng.randrange(1, P); b1 = rng.randrange(P)
    k = bucket(name, a1)
    da, db = DELTAS[k % len(DELTAS)]
    a2 = (a1 + da) % P or 1; b2 = (b1 + db) % P
    t = rng.randrange(80, 200)
    f = lambda x: (a1 * x + b1) % P if x < t else (a2 * x + b2) % P
    tx = rng.sample(range(0, t), 10); vx = rng.sample(range(0, t), 5); qx = rng.sample(range(t, P), 5)
    return {"a1": a1, "b1": b1, "t": t, "train": [(x, f(x)) for x in tx],
            "val": [(x, f(x)) for x in vx], "query": [(x, f(x)) for x in qx]}


def learn(tasks, name):
    per = {}; all_d = []
    for t in tasks:
        left = fit_affine(t["train"] + t["val"]); right = fit_affine(t["query"])
        if left is None or right is None:
            continue
        d = ((right[0] - left[0]) % P, (right[1] - left[1]) % P)
        per.setdefault(bucket(name, t["a1"]), []).append(d); all_d.append(d)
    glob = (round(sum(d[0] for d in all_d) / len(all_d)) % P,
            round(sum(d[1] for d in all_d) / len(all_d)) % P) if all_d else (0, 0)
    return {k: (round(sum(d[0] for d in v) / len(v)) % P,
                round(sum(d[1] for d in v) / len(v)) % P) for k, v in per.items()}, glob


def solve(t, name, prior, use_bucket=True):
    left = fit_affine(t["train"] + t["val"])
    if left is None:
        return False
    da, db = prior[0].get(bucket(name, t["a1"]), prior[1]) if use_bucket else prior[1]
    a2 = (left[0] + da) % P; b2 = (left[1] + db) % P
    tt = min(x for x, _ in t["query"])
    return all(((left[0] * x + left[1]) % P if x < tt else (a2 * x + b2) % P) == y
               for x, y in t["query"])


PARTS = ["mod4", "mod5", "mod3", "highbit", "popcount4"]


def dev_tasks(seed):
    rng = random.Random(seed * 7919 + 11)
    return {p: [make_task(rng, p) for _ in range(DEV)] for p in PARTS}


def held_tasks(seed):
    rng = random.Random(seed * 7919 + 21)
    return {p: [make_task(rng, p) for _ in range(TASKS)] for p in PARTS}


def acc(seed, family, prior_name, solve_partition, use_bucket=True):
    tasks = held_tasks(seed)[family]
    prior = prior_for(seed, prior_name)
    return sum(1 for t in tasks if solve(t, solve_partition, prior, use_bucket)) / TASKS


def prior_for(seed, name):
    return learn(dev_tasks(seed)[name], name)


def mean(xs): return sum(xs) / len(xs)


def main():
    fixed = [acc(s, "mod4", "mod4", "mod4", True) for s in SEEDS]
    glob = [acc(s, "mod4", "mod4", "mod4", False) for s in SEEDS]
    fixed5 = [acc(s, "mod5", "mod4", "mod4", True) for s in SEEDS]
    oracle5 = [acc(s, "mod5", "mod5", "mod5", True) for s in SEEDS]
    print(f"seeds: {len(SEEDS)}")
    print(f"mod4 FIXED bucket prior : {mean(fixed):.4f}")
    print(f"mod4 GLOBAL prior       : {mean(glob):.4f}")
    print(f"mod5 FIXED mod4         : {mean(fixed5):.4f}")
    print(f"mod5 ORACLE mod5        : {mean(oracle5):.4f}")
    ok = mean(fixed) > 0.9 and mean(glob) < 0.1 and mean(oracle5) - mean(fixed5) > 0.5
    print("REPRODUCTION:", "PASS" if ok else "FAIL")


if __name__ == "__main__":
    main()
