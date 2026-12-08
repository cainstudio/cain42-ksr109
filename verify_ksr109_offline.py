#!/usr/bin/env python3
"""KSR-109 standalone verifier. Imports no CAIN engine code."""
from __future__ import annotations
import hashlib, json, math, random, sys
from pathlib import Path

NON = ["mod5", "mod3", "highbit", "popcount4"]
TESTS = {
    "H1_active_vs_fixed": ("ACTIVE_PROBE", "FIXED_MOD4", "POOL", "superiority"),
    "H2_active_vs_random_probe": ("ACTIVE_PROBE", "RANDOM_PROBE", "POOL", "superiority"),
    "H3_active_vs_oracle": ("ACTIVE_PROBE", "ORACLE_P", "POOL", "non_inferiority"),
    "H4_two_vs_one": ("TWO_ACTIVE", "ACTIVE_PROBE", "POOL", "superiority"),
    "H5_two_vs_oracle": ("TWO_ACTIVE", "ORACLE_P", "POOL", "non_inferiority"),
    "H6_no_harm_mod4": ("ACTIVE_PROBE", "FIXED_MOD4", "mod4", "non_inferiority"),
    "H7_two_vs_random": ("TWO_ACTIVE", "RANDOM_PROBE", "POOL", "superiority"),
}


def mean(xs): return sum(xs) / len(xs)
def sd(xs):
    n = len(xs)
    if n < 2: return 0.0
    m = mean(xs); return math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))


def sign_flip_p(d, mc=200000, seed=424242):
    n = len(d); obs = abs(mean(d)); rng = random.Random(seed); hits = 0
    for _ in range(mc):
        s = 0.0
        for x in d:
            s += -x if rng.getrandbits(1) else x
        if abs(s / n) + 1e-15 >= obs: hits += 1
    return (hits + 1) / (mc + 1)


def holm(ps):
    n = len(ps); order = sorted(range(n), key=lambda i: ps[i]); out = [1.0] * n; prev = 0.0
    for rank, i in enumerate(order):
        prev = max(prev, min(1.0, (n - rank) * ps[i])); out[i] = prev
    return out


def decide(effect, p, kind):
    if kind == "non_inferiority":
        if effect >= -0.05:
            return "NON_INFERIOR" if p < 0.05 else "NON_INFERIOR_NS"
        return "INFERIOR"
    if p < 0.05 and effect >= 0.05: return "CONFIRMED"
    if p < 0.05 and effect <= -0.05: return "NEGATIVE"
    return "NOT_SUPPORTED"


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def merkle(hs):
    lv = list(hs)
    if not lv: return hashlib.sha256(b"").hexdigest()
    while len(lv) > 1:
        if len(lv) % 2: lv.append(lv[-1])
        lv = [hashlib.sha256((lv[i] + lv[i + 1]).encode()).hexdigest() for i in range(0, len(lv), 2)]
    return lv[0]


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    res = json.loads((root / "RESULTS.json").read_text()); raw = res["raw_runs"]
    checks, failures = [], []
    def check(n, ok, d=""):
        checks.append(n)
        if not ok: failures.append({"check": n, "detail": d})

    check("preregistration_sha256", sha(root / "PREREGISTRATION.json") == res["preregistration_sha256"])
    check("seed_count", len(raw) == 24, str(len(raw)))

    def vec(arm, fam):
        if fam == "POOL":
            return [sum(r[p][arm] for p in NON) / len(NON) for r in raw]
        return [r[fam][arm] for r in raw]

    for key, val in res["summary"].items():
        fam, arm = key.split(":")
        check(f"summary[{key}]", abs(mean(vec(arm, fam)) - val) < 1e-4, f"{mean(vec(arm, fam))} != {val}")

    rec = {}
    for name, (a, b, fam, kind) in TESTS.items():
        d = [x - y for x, y in zip(vec(a, fam), vec(b, fam))]
        rec[name] = {"diff": mean(d), "p": sign_flip_p(d)}
        rep = res["tests"][name]
        check(f"diff[{name}]", abs(rec[name]["diff"] - rep["mean_diff"]) < 1e-9)
        check(f"decision[{name}]", decide(rec[name]["diff"], rep["p_holm"], kind) == rep["decision"],
              f"{decide(rec[name]['diff'], rep['p_holm'], kind)} != {rep['decision']}")

    if (root / "MANIFEST.sha256").exists():
        bad, entries = [], []
        for line in (root / "MANIFEST.sha256").read_text().splitlines():
            if not line.strip(): continue
            h, n = line.split("  ", 1); entries.append((h, n))
            if not (root / n).exists() or sha(root / n) != h: bad.append(n)
        check("manifest_hashes", not bad, str(bad[:3]))
        ds = [h for h, _ in sorted(entries, key=lambda x: x[1])]
        check("merkle_root", merkle(ds) == (root / "MERKLE_ROOT.txt").read_text().strip())

    out = {"schema": "cain43.ksr109.verification.v1", "checks": len(checks),
           "failures": failures, "verdict": "PASS" if not failures else "FAIL",
           "meaning": "Record integrity and arithmetic recomputation only. Not scientific truth. Not independent reproduction."}
    (root / "VERIFICATION_RESULTS.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
