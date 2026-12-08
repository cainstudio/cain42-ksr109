#!/usr/bin/env python3
"""KSR-109 / CAIN-43 — ACTIVE-PROBE.

Query-by-committee probe design: choose the probe task whose unlabeled query
points maximally disagree across the candidate partition priors, reveal only
that probe's labels, select the best prior, and evaluate on the same 8 tasks.

Outputs: RESULTS.json, REPORT.md, RUN_LOG.json
"""
from __future__ import annotations
import hashlib, importlib.util, json, platform, random, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("ksr106", ROOT / "experiments/ksr106/ksr106.py")
K = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(K)  # type: ignore

SEEDS = list(range(10601, 10625))
SESOI = 0.05
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED"
PARTS = K.PARTS
NON = K.NONMOD4
POOL = 4
EVAL = 8


def predict(q, task, priors):
    left = K.fit_affine(task["train"] + task["val"])
    if left is None:
        return None
    b = K.part(q, task["a1"], task["b1"])
    da, db = priors[q]["bucket"].get(b, priors[q]["global"])
    t = min(x for x, _ in task["query"])
    a1, b1 = left
    a2, b2 = (a1 + da) % K.P, (b1 + db) % K.P
    return [((a1 * x + b1) % K.P if x < t else (a2 * x + b2) % K.P) for x, _ in task["query"]]


def disagreement(task, priors):
    preds = [predict(q, task, priors) for q in PARTS]
    if any(p is None for p in preds):
        return 0
    return sum(1 for i in range(len(task["query"])) if len({p[i] for p in preds}) > 1)


def select(probes, priors):
    scores = {q: sum(1 for pr in probes if K.solve(pr, q, priors[q])) for q in PARTS}
    return max(PARTS, key=lambda q: (scores[q], -PARTS.index(q))), scores


def eval_acc(tasks, q, priors, mode="bucket"):
    return K.accuracy(tasks, q, priors[q], mode)


def main():
    t0 = time.time()
    sha = hashlib.sha256((HERE / "PREREGISTRATION.json").read_bytes()).hexdigest()
    rows = []
    for seed in SEEDS:
        priors, dev_selected, _ = K.build_priors(seed)
        rng = random.Random(seed * 7919 + 21)
        held = {p: [K.make_task(rng, p) for _ in range(12)] for p in PARTS}
        r = {"seed": seed, "dev_selected": dev_selected}
        for fam in PARTS:
            pool, ev = held[fam][:POOL], held[fam][POOL:]
            disag = [disagreement(t, priors) for t in pool]
            order = sorted(range(POOL), key=lambda i: (-disag[i], i))
            rp = random.Random(seed * 31 + 7).randrange(POOL)
            active_sel, active_scores = select([pool[order[0]]], priors)
            two_sel, two_scores = select([pool[i] for i in order[:2]], priors)
            rand_sel, _ = select([pool[rp]], priors)
            r[fam] = {
                "FIXED_MOD4": eval_acc(ev, "mod4", priors),
                "DEV_SELECT": eval_acc(ev, dev_selected, priors),
                "RANDOM_PROBE": eval_acc(ev, rand_sel, priors),
                "ACTIVE_PROBE": eval_acc(ev, active_sel, priors),
                "TWO_ACTIVE": eval_acc(ev, two_sel, priors),
                "ORACLE_P": eval_acc(ev, fam, priors),
                "COLD": eval_acc(ev, fam, priors, "cold"),
                "disagreement": disag,
                "active_selected": active_sel,
                "two_selected": two_sel,
                "random_selected": rand_sel,
            }
        rows.append(r)
        print(f"seed {seed} done", flush=True)

    def pooled(arm):
        return [sum(r[p][arm] for p in NON) / len(NON) for r in rows]

    def famv(fam, arm):
        return [r[fam][arm] for r in rows]

    tests = {
        "H1_active_vs_fixed": K.paired(pooled("ACTIVE_PROBE"), pooled("FIXED_MOD4")),
        "H2_active_vs_random_probe": K.paired(pooled("ACTIVE_PROBE"), pooled("RANDOM_PROBE")),
        "H3_active_vs_oracle": K.paired(pooled("ACTIVE_PROBE"), pooled("ORACLE_P")),
        "H4_two_vs_one": K.paired(pooled("TWO_ACTIVE"), pooled("ACTIVE_PROBE")),
        "H5_two_vs_oracle": K.paired(pooled("TWO_ACTIVE"), pooled("ORACLE_P")),
        "H6_no_harm_mod4": K.paired(famv("mod4", "ACTIVE_PROBE"), famv("mod4", "FIXED_MOD4")),
        "H7_two_vs_random": K.paired(pooled("TWO_ACTIVE"), pooled("RANDOM_PROBE")),
    }
    keys = list(tests)
    adj = K.holm([tests[k]["p_two_sided"] for k in keys])
    for k, p in zip(keys, adj):
        tests[k]["p_holm"] = p
        kind = "non_inferiority" if k in ("H3_active_vs_oracle", "H5_two_vs_oracle", "H6_no_harm_mod4") else "superiority"
        tests[k]["decision"] = K.decide(tests[k]["mean_diff"], p) if kind == "superiority" else (
            ("NON_INFERIOR" if tests[k]["mean_diff"] >= -SESOI and p < 0.05 else
             ("NON_INFERIOR_NS" if tests[k]["mean_diff"] >= -SESOI else "INFERIOR")))

    summary = {f"{fam}:{arm}": round(K.stats.mean(famv(fam, arm)), 4)
               for fam in PARTS
               for arm in ["FIXED_MOD4", "DEV_SELECT", "RANDOM_PROBE", "ACTIVE_PROBE", "TWO_ACTIVE", "ORACLE_P", "COLD"]}
    out = {
        "schema": "cain43.ksr109.results.v1", "campaign_id": "KSR-109",
        "project": "CAIN-43 VISION", "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "status_line": STATUS, "external_reproduction": 0,
        "external_review": "1 VERIFIED SCOPED ATTESTATION (does not cover this campaign)",
        "preregistration_sha256": sha, "seeds": SEEDS,
        "tests": tests, "summary": summary, "raw_runs": rows,
        "limitations": [
            "Constructed microcosm; five candidate partitions.",
            "Probe selection uses unlabeled disagreement; the probe label is revealed after selection.",
            "No external live engine reproduction; count 0.",
            "The same team writes the generator, baselines and engine."
        ],
        "host": platform.platform(), "wall_seconds": round(time.time() - t0, 2),
    }
    (HERE / "RESULTS.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({
        "summary": summary,
        "tests": {k: {"diff": round(v["mean_diff"], 4), "p_holm": round(v["p_holm"], 8), "decision": v["decision"]} for k, v in tests.items()},
        "wall_seconds": out["wall_seconds"],
    }, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
